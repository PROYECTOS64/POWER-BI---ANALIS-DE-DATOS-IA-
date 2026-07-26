"""
Módulo para el enrutamiento de llamadas a LLMs.
"""
import os
import logging
import json
from google import genai as google_genai
from openai import OpenAI
import anthropic
from config.preferences import load_user_preferences, get_effective_cascade
from config.providers_registry import get_provider_info

logger = logging.getLogger(__name__)

class ProviderNotConfigured(Exception):
    pass

class QuotaExhausted(Exception):
    pass

class AllProvidersExhausted(Exception):
    pass

class LLMRouter:
    """Enrutador en cascada para proveedores LLM (Gemini -> DeepSeek -> Claude)."""
    
    def __init__(self, settings: dict, usage_counter):
        """
        Inicializa el enrutador.
        
        Args:
            settings (dict): Configuración del sistema.
            usage_counter (UsageCounter): Instancia del contador de uso.
        """
        self.settings = settings
        self.usage_counter = usage_counter

        # Cascada efectiva: user_preferences.json > settings.yaml
        # Usando el helper compartido para sincronizarse con usage_counter
        self.cascade_config = get_effective_cascade(settings)
        self.cascade_order = [c['provider'] for c in self.cascade_config if c.get('enabled', True)]
        
    def _get_model_name(self, provider: str, default: str) -> str:
        for c in self.cascade_config:
            if c['provider'] == provider:
                return c.get('model', default)
        return default
        
    def _get_provider_api_base(self, provider: str, default: str = None) -> str:
        for c in self.cascade_config:
            if c['provider'] == provider:
                return c.get('api_base', default)
        return default
        
    def generate(self, prompt: str, system_prompt: str = None, max_tokens: int = None) -> dict:
        """
        Genera una respuesta usando el primer proveedor disponible en la cascada.
        
        Args:
            prompt (str): Prompt del usuario.
            system_prompt (str, optional): Prompt del sistema.
            max_tokens (int, optional): Máximo de tokens.
            
        Returns:
            dict: {text, provider, tokens_in, tokens_out, from_cache}
        """
        for provider in self.cascade_order:
            try:
                if provider == 'gemini':
                    return self._call_gemini(prompt, system_prompt, max_tokens)
                elif provider == 'deepseek':
                    return self._call_deepseek(prompt, system_prompt, max_tokens)
                elif provider == 'claude':
                    return self._call_claude(prompt, system_prompt, max_tokens)
                elif provider == 'openai':
                    return self._call_openai(prompt, system_prompt, max_tokens)
            except ProviderNotConfigured as e:
                logger.info(f"Saltando {provider}: No configurado ({str(e)})")
            except QuotaExhausted as e:
                logger.warning(f"Saltando {provider}: Cuota agotada ({str(e)})")
            except Exception as e:
                logger.warning(f"Saltando {provider} por error: {str(e)}")
                
        raise AllProvidersExhausted("Todos los proveedores LLM fallaron o agotaron su cuota.")
        
    def get_active_provider(self) -> str:
        """Devuelve el nombre del primer proveedor disponible."""
        for provider in self.cascade_order:
            info = get_provider_info(provider)
            env_var = info.get("env_var")
            if env_var and os.getenv(env_var) and self.usage_counter.is_quota_available(provider):
                return provider
        return None
        
    def _call_gemini(self, prompt: str, system_prompt: str, max_tokens: int) -> dict:
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ProviderNotConfigured("GEMINI_API_KEY missing")
        if not self.usage_counter.is_quota_available('gemini'):
            raise QuotaExhausted("Gemini quota exhausted")
            
        client = google_genai.Client(api_key=api_key)
        model_name = self._get_model_name('gemini', 'gemini-flash-latest')
        
        contents = prompt
        config = {}
        if system_prompt:
            config['system_instruction'] = system_prompt
        if max_tokens:
            config['max_output_tokens'] = max_tokens
            
        from google.genai import types as genai_types
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=genai_types.GenerateContentConfig(**config) if config else None
        )
        response_text = response.text
        
        # Estimate tokens
        tokens_in = len(prompt.split()) + (len(system_prompt.split()) if system_prompt else 0)
        tokens_out = len(response_text.split())
        
        self.usage_counter.register_usage('gemini', tokens_in, tokens_out, 0.0)
        
        return {
            "text": response_text,
            "provider": "gemini",
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "from_cache": False
        }
        
    def _call_deepseek(self, prompt: str, system_prompt: str, max_tokens: int) -> dict:
        api_key = os.getenv('DEEPSEEK_API_KEY')
        if not api_key:
            raise ProviderNotConfigured("DEEPSEEK_API_KEY missing")
        if not self.usage_counter.is_quota_available('deepseek'):
            raise QuotaExhausted("Deepseek quota exhausted")
            
        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        model_name = self._get_model_name('deepseek', 'deepseek-chat')
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            max_tokens=max_tokens if max_tokens else 1024
        )
        response_text = response.choices[0].message.content
        
        tokens_in = response.usage.prompt_tokens
        tokens_out = response.usage.completion_tokens
        cost = (tokens_in * 0.0001 / 1000) + (tokens_out * 0.0002 / 1000)
        
        self.usage_counter.register_usage('deepseek', tokens_in, tokens_out, cost)
        
        return {
            "text": response_text,
            "provider": "deepseek",
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "from_cache": False
        }
        
    def _call_claude(self, prompt: str, system_prompt: str, max_tokens: int) -> dict:
        api_key = os.getenv('CLAUDE_API_KEY')
        if not api_key:
            raise ProviderNotConfigured("CLAUDE_API_KEY missing")
        if not self.usage_counter.is_quota_available('claude'):
            raise QuotaExhausted("Claude quota exhausted")
            
        client = anthropic.Anthropic(api_key=api_key)
        
        model_name = self._get_model_name('claude', get_provider_info('claude').get('default_model', 'claude-3-5-haiku-20241022'))
        kwargs = {
            "model": model_name,
            "max_tokens": max_tokens if max_tokens else 1024,
            "messages": [{"role": "user", "content": prompt}]
        }
        if system_prompt:
            kwargs["system"] = system_prompt
            
        response = client.messages.create(**kwargs)
        response_text = response.content[0].text
        
        tokens_in = response.usage.input_tokens
        tokens_out = response.usage.output_tokens
        cost = (tokens_in * 0.003 / 1000) + (tokens_out * 0.015 / 1000)
        
        self.usage_counter.register_usage('claude', tokens_in, tokens_out, cost)
        
        return {
            "text": response_text,
            "provider": "claude",
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "from_cache": False
        }

    def _call_openai(self, prompt: str, system_prompt: str, max_tokens: int) -> dict:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ProviderNotConfigured("OPENAI_API_KEY missing")
        if not self.usage_counter.is_quota_available('openai'):
            raise QuotaExhausted("OpenAI quota exhausted")
            
        api_base = self._get_provider_api_base('openai', get_provider_info('openai').get('api_base_default'))
        client = OpenAI(api_key=api_key, base_url=api_base)
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        model_name = self._get_model_name('openai', 'gpt-4o-mini')
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            max_tokens=max_tokens if max_tokens else 1024
        )
        response_text = response.choices[0].message.content
        
        tokens_in = response.usage.prompt_tokens
        tokens_out = response.usage.completion_tokens
        # Generic cost estimation for openai
        cost = (tokens_in * 0.00015 / 1000) + (tokens_out * 0.0006 / 1000)
        
        self.usage_counter.register_usage('openai', tokens_in, tokens_out, cost)
        
        return {
            "text": response_text,
            "provider": "openai",
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "from_cache": False
        }

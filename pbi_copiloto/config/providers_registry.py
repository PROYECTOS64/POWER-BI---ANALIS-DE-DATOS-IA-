PROVIDERS_REGISTRY = {
    "gemini": {
        "id": "gemini",
        "name": "Google Gemini",
        "env_var": "GEMINI_API_KEY",
        "default_model": "gemini-1.5-flash",
        "is_openai_compatible": False,
        "type": "google"
    },
    "deepseek": {
        "id": "deepseek",
        "name": "DeepSeek",
        "env_var": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
        "is_openai_compatible": True,
        "api_base_default": "https://api.deepseek.com",
        "type": "openai"
    },
    "claude": {
        "id": "claude",
        "name": "Anthropic Claude",
        "env_var": "CLAUDE_API_KEY",
        "default_model": "claude-3-5-haiku-20241022",
        "is_openai_compatible": False,
        "type": "anthropic"
    },
    "openai": {
        "id": "openai",
        "name": "OpenAI (ChatGPT)",
        "env_var": "OPENAI_API_KEY",
        "default_model": "gpt-4o-mini",
        "is_openai_compatible": True,
        "api_base_default": "https://api.openai.com/v1",
        "type": "openai"
    }
}

def get_provider_info(provider_id: str) -> dict:
    return PROVIDERS_REGISTRY.get(provider_id, {})

def get_all_providers() -> dict:
    return PROVIDERS_REGISTRY

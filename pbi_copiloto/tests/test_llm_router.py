import pytest
from unittest.mock import MagicMock
from pbi_copiloto.core.llm_router import LLMRouter

def test_llm_router_cascade():
    settings = {
        'llm': {
            'cascade': [
                {'provider': 'gemini', 'enabled': True},
                {'provider': 'deepseek', 'enabled': True}
            ]
        }
    }
    mock_usage = MagicMock()
    mock_usage.is_quota_available.return_value = True
    
    router = LLMRouter(settings, mock_usage)
    assert router.cascade_order == ['gemini', 'deepseek']
    
def test_llm_router_get_model_name():
    settings = {
        'llm': {
            'cascade': [
                {'provider': 'gemini', 'model': 'gemini-1.5-pro'},
            ]
        }
    }
    router = LLMRouter(settings, MagicMock())
    assert router._get_model_name('gemini', 'gemini-1.5-flash') == 'gemini-1.5-pro'
    assert router._get_model_name('deepseek', 'deepseek-chat') == 'deepseek-chat'

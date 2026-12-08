from types import SimpleNamespace
from unittest.mock import Mock, patch
import pytest
from app.llm.gateway import LLMGateway, LLMGatewayError

@pytest.mark.unit
def test_injected_gateway_forwards_arguments():
    completion = Mock(return_value="plan")
    gateway = LLMGateway(settings=object(), completion=completion)
    assert gateway.generate("system", "query", temperature=0.4) == "plan"
    completion.assert_called_once_with(system="system", prompt="query", temperature=0.4)

@pytest.mark.unit
def test_injected_gateway_stringifies_result():
    gateway = LLMGateway(settings=object(), completion=lambda **_: 42)
    assert gateway.generate("s", "p") == "42"

@pytest.mark.unit
def test_unsupported_provider_raises_gateway_error():
    settings = SimpleNamespace(llm_provider="unknown", llm_model="x", llm_timeout_seconds=1,
                               llm_max_retries=0, llm_fallback_model="")
    gateway = LLMGateway(settings=settings)
    with patch("litellm.completion", create=True):
        with pytest.raises(LLMGatewayError, match="Unsupported"):
            gateway.generate("s", "p")

@pytest.mark.unit
def test_primary_failure_uses_fallback_model():
    settings = SimpleNamespace(llm_provider="groq", llm_model="main", groq_api_key="key",
                               llm_timeout_seconds=3, llm_max_retries=0, llm_fallback_model="openai/fallback",
                               openai_base_url="")
    response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="fallback result"))], usage=None)
    with patch("litellm.completion", side_effect=[RuntimeError("primary down"), response]) as completion:
        result = LLMGateway(settings=settings).generate("s", "p")
    assert result == "fallback result"
    assert completion.call_count == 2
    assert completion.call_args_list[1].kwargs["model"] == "openai/fallback"

@pytest.mark.unit
def test_primary_and_fallback_failure_is_sanitized():
    settings = SimpleNamespace(llm_provider="groq", llm_model="main", groq_api_key="key",
                               llm_timeout_seconds=3, llm_max_retries=0, llm_fallback_model="fallback",
                               openai_base_url="")
    with patch("litellm.completion", side_effect=RuntimeError("provider secret detail")):
        with pytest.raises(LLMGatewayError, match="Primary and fallback"):
            LLMGateway(settings=settings).generate("s", "p")

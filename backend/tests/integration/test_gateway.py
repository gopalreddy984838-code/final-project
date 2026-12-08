from app.llm.gateway import LLMGateway

def test_gateway_can_use_injected_completion():
    gateway = LLMGateway(settings=object(), completion=lambda **kwargs: "mock response")
    assert gateway.generate("system", "prompt") == "mock response"

from app.llm.gateway import get_llm_gateway


def generate(system: str, prompt: str) -> str:
    return get_llm_gateway().generate(system, prompt)
"""Provider-neutral token usage accumulator."""
from dataclasses import dataclass
from app.core.observability import record_event

@dataclass
class UsageTotals:
    requests: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def record(self, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        prompt = max(0, int(prompt_tokens))
        completion = max(0, int(completion_tokens))
        self.requests += 1
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        record_event("llm.usage.recorded", requests=self.requests, prompt_tokens=prompt,
                     completion_tokens=completion, total_tokens=self.total_tokens)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

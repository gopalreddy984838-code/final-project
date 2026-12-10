
"""Direct AI Credits integration using OpenAI-compatible Chat Completions."""

import logging
import time
import httpx

from openai import OpenAI, APIStatusError

from app.core.config import get_settings
from app.core.observability import observe_generation, record_event

logger = logging.getLogger(__name__)


class LLMGatewayError(RuntimeError):
    pass


class VelonaService:

    def __init__(self, settings=None, client=None):

        self.settings = settings or get_settings()

        if not self.settings.velona_api_key and client is None:
            raise ValueError("VELONA_API_KEY is missing")

        self.model = self.settings.velona_model

        self.client = client or OpenAI(
            api_key=self.settings.velona_api_key,
            base_url="https://api.aicredits.in/v1",
            timeout=self.settings.llm_timeout_seconds,
            max_retries=0,
            http_client=httpx.Client(
                follow_redirects=True,
                timeout=self.settings.llm_timeout_seconds,
            ),
        )

    def generate(
        self,
        system: str,
        prompt: str,
        *,
        temperature=0.2,
    ):

        started = time.perf_counter()
        model = self.model

        with observe_generation(
            "velona.generate",
            model=model,
            metadata={
                "llm.provider": "aicredits",
                "llm.model": model,
            },
        ) as generation:

            last_error = None

            for attempt in range(
                self.settings.llm_max_retries + 1
            ):

                try:

                    messages = []

                    if system:
                        messages.append({
                            "role": "system",
                            "content": system,
                        })

                    messages.append({
                        "role": "user",
                        "content": prompt,
                    })

                    # OpenAI-compatible Chat Completions API
                    response = self.client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=2048
                    )

                    output = response.choices[0].message.content

                    if not output or not isinstance(output, str):
                        raise ValueError(
                            "AI Credits returned an empty or invalid response"
                        )

                    if generation is not None:
                        generation.update(output=output)

                    duration_ms = round(
                        (time.perf_counter() - started) * 1000
                    )

                    record_event(
                        "velona.completed",
                        model=model,
                        duration_ms=duration_ms,
                    )

                    logger.info(
                        "AI Credits generation completed in %s ms",
                        duration_ms,
                    )

                    return output

                except APIStatusError as exc:

                    last_error = exc

                    status_code = exc.status_code

                    logger.error(
                        "AI Credits API error: status=%s, attempt=%s/%s",
                        status_code,
                        attempt + 1,
                        self.settings.llm_max_retries + 1,
                    )

                    # Do not retry permanent client errors.
                    if status_code not in (408, 429, 500, 502, 503, 504):
                        break

                except Exception as exc:

                    last_error = exc

                    logger.warning(
                        "AI Credits request failed (attempt %s/%s): %s",
                        attempt + 1,
                        self.settings.llm_max_retries + 1,
                        exc,
                    )

                if attempt < self.settings.llm_max_retries:
                    time.sleep(min(2 ** attempt, 8))

            duration_ms = round(
                (time.perf_counter() - started) * 1000
            )

            record_event(
                "velona.failed",
                model=model,
                duration_ms=duration_ms,
            )

            raise LLMGatewayError(
                "AI Credits request failed after retries"
            ) from last_error

    def close(self):
        """Close the underlying HTTP connection."""
        if self.client is not None:
            self.client.close()


_service = None


def get_llm_gateway():
    """Compatibility function for existing agents."""
    global _service

    if _service is None:
        _service = VelonaService()

    return _service

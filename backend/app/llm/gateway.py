
"""Direct Velona AI integration with retries and observability."""

import logging
import time
import httpx

from openai import OpenAI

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
            base_url="https://velona.in/gateway/v1",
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
                "llm.provider": "velona",
                "llm.model": model,
            },
        ) as generation:

            last_error = None

            for attempt in range(
                self.settings.llm_max_retries + 1
            ):

                try:

                    turns = []

                    if system:
                        turns.append({
                            "role": "system",
                            "content": system,
                        })

                    turns.append({
                        "role": "user",
                        "content": prompt,
                    })

                    response = self.client.post(
                        "/inference/run",
                        cast_to=httpx.Response,
                        body={
                            "model": model,
                            "turns": turns,
                        },
                    )

                    response.raise_for_status()

                    result = response.json()

                    output = result["data"]["output"]

                    if not output:
                        raise ValueError(
                            "Velona returned an empty response"
                        )

                    if not isinstance(output, str):
                        raise ValueError(
                            "Unexpected Velona output format"
                        )

                    if generation is not None:
                        generation.update(output=output)

                    record_event(
                        "velona.completed",
                        model=model,
                        duration_ms=round(
                            (time.perf_counter() - started) * 1000
                        ),
                    )

                    return output

                except Exception as exc:

                    last_error = exc

                    logger.warning(
                        "Velona request failed (attempt %s/%s): %s",
                        attempt + 1,
                        self.settings.llm_max_retries + 1,
                        exc,
                    )

                    if attempt < self.settings.llm_max_retries:
                        time.sleep(min(2 ** attempt, 8))

            record_event(
                "velona.failed",
                model=model,
                duration_ms=round(
                    (time.perf_counter() - started) * 1000
                ),
            )

            raise LLMGatewayError(
                "Velona request failed after retries"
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

"""Optional dual observability: Logfire for app telemetry, Langfuse for LLM traces.

No credentials are required for local execution. Instrumentation failures are deliberately
non-fatal so a telemetry outage never takes down travel planning.
"""
from __future__ import annotations
import logging
from contextlib import contextmanager
from typing import Any
from app.core.config import get_settings

logger = logging.getLogger(__name__)
_logfire = None
_langfuse = None
_initialized = False

def initialize_observability() -> None:
    global _logfire, _langfuse, _initialized
    if _initialized:
        return
    settings = get_settings()
    if settings.logfire_enabled:
        try:
            import logfire
            kwargs: dict[str, Any] = {
                "service_name": settings.logfire_service_name,
                "environment": settings.logfire_environment,
                "send_to_logfire": bool(settings.logfire_token),
            }
            if settings.logfire_token:
                kwargs["token"] = settings.logfire_token
            logfire.configure(**kwargs)
            _logfire = logfire
            logger.info("Logfire initialized", extra={"service": settings.logfire_service_name})
        except Exception:
            logger.exception("Logfire initialization failed; continuing without Logfire")
    if settings.langfuse_enabled and settings.langfuse_public_key and settings.langfuse_secret_key:
        try:
            from langfuse import Langfuse
            _langfuse = Langfuse(
                public_key=settings.langfuse_public_key,
                secret_key=settings.langfuse_secret_key,
                host=settings.langfuse_host,
            )
            logger.info("Langfuse initialized")
        except Exception:
            logger.exception("Langfuse initialization failed; continuing without Langfuse")
    _initialized = True

def shutdown_observability() -> None:
    if _langfuse is not None:
        try:
            _langfuse.flush()
        except Exception:
            logger.exception("Langfuse flush failed")
    if _logfire is not None:
        try:
            _logfire.shutdown()
        except Exception:
            logger.exception("Logfire shutdown failed")

@contextmanager
def observe_span(name: str, *, input_data: Any = None, metadata: dict | None = None):
    """Create matching spans in both backends; omit potentially sensitive input by default."""
    initialize_observability()
    settings = get_settings()
    safe_input = input_data if settings.observability_capture_inputs else None
    lf_cm = None
    lfire_cm = None
    try:
        if _logfire is not None:
            lfire_cm = _logfire.span(name, **(metadata or {}))
            lfire_cm.__enter__()
        if _langfuse is not None:
            lf_cm = _langfuse.start_as_current_observation(
                as_type="span", name=name,
                input=safe_input,
                metadata=metadata or {},
            )
            lf_cm.__enter__()
        logger.info("span started: %s", name, extra={"trace_span": name, **(metadata or {})})
        yield
        logger.info("span completed: %s", name, extra={"trace_span": name})
    except Exception:
        logger.exception("span failed: %s", name, extra={"trace_span": name})
        raise
    finally:
        for cm in (lf_cm, lfire_cm):
            if cm is not None:
                try:
                    cm.__exit__(None, None, None)
                except Exception:
                    logger.exception("Could not close telemetry span: %s", name)

def record_event(name: str, **attributes: Any) -> None:
    initialize_observability()
    logger.info(name, extra={"event_name": name, **attributes})
    if _logfire is not None:
        try:
            _logfire.info(name, **attributes)
        except Exception:
            logger.exception("Logfire event emission failed")


@contextmanager
def observe_generation(name: str, *, model: str, input_data: Any = None, metadata: dict | None = None):
    """Langfuse generation record for each model call, paired with a Logfire span."""
    initialize_observability()
    settings = get_settings()
    safe_input = input_data if settings.observability_capture_inputs else None
    lf_cm = None
    lfire_cm = None
    generation = None
    try:
        if _logfire is not None:
            lfire_cm = _logfire.span(name, **({"llm.model": model} | (metadata or {})))
            lfire_cm.__enter__()
        if _langfuse is not None:
            lf_cm = _langfuse.start_as_current_observation(
                as_type="generation", name=name, model=model,
                input=safe_input, metadata=metadata or {},
            )
            generation = lf_cm.__enter__()
        yield generation
    except Exception:
        logger.exception("LLM generation failed: %s", name)
        raise
    finally:
        for cm in (lf_cm, lfire_cm):
            if cm is not None:
                try:
                    cm.__exit__(None, None, None)
                except Exception:
                    logger.exception("Could not close LLM generation: %s", name)

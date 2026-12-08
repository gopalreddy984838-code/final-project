import pytest
from app.core.config import Settings

@pytest.mark.unit
def test_settings_parse_comma_separated_cors_origins():
    settings = Settings(cors_origins="http://localhost:5173,https://app.example.com")
    assert settings.cors_origin_list == ["http://localhost:5173", "https://app.example.com"]

@pytest.mark.unit
def test_observability_disabled_by_default():
    settings = Settings()
    assert settings.logfire_enabled is False
    assert settings.langfuse_enabled is False
    assert settings.observability_capture_inputs is False

@pytest.mark.unit
def test_settings_accept_observability_configuration():
    settings = Settings(logfire_enabled=True, langfuse_enabled=True,
                       langfuse_public_key="pk-test", langfuse_secret_key="sk-test",
                       observability_capture_inputs=False)
    assert settings.logfire_enabled and settings.langfuse_enabled
    assert settings.observability_capture_inputs is False

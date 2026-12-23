import pytest

from app.core.config import Settings


def test_production_rejects_default_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings(ENV="production", SECRET_KEY="change-me-in-production")


def test_development_allows_local_defaults():
    settings = Settings(ENV="development")

    assert settings.SECRET_KEY == "change-me-in-production"
    assert settings.AGENT_GATEWAY_ENABLED is True


def test_production_allows_strong_secret_and_gateway_token():
    settings = Settings(
        ENV="prod",
        SECRET_KEY="x" * 32,
        AGENT_GATEWAY_ENABLED=True,
        AGENT_GATEWAY_TOKEN="gateway-token",
        AI_SSDLC_WORKSPACE_ROOTS="/srv/docsentinel/workspaces",
    )

    assert settings.ENV == "prod"
    assert settings.SECRET_KEY == "x" * 32


@pytest.mark.parametrize("workspace_roots", ["", ".", "/", "~"])
def test_production_rejects_broad_ai_ssdlc_workspace_roots(workspace_roots):
    with pytest.raises(RuntimeError, match="AI_SSDLC_WORKSPACE_ROOTS"):
        Settings(
            ENV="production",
            SECRET_KEY="x" * 32,
            AGENT_GATEWAY_ENABLED=False,
            AI_SSDLC_WORKSPACE_ROOTS=workspace_roots,
        )


def test_production_can_disable_ai_ssdlc_execution():
    settings = Settings(
        ENV="production",
        SECRET_KEY="x" * 32,
        AGENT_GATEWAY_ENABLED=False,
        AI_SSDLC_EXECUTION_ENABLED=False,
    )

    assert settings.AI_SSDLC_EXECUTION_ENABLED is False

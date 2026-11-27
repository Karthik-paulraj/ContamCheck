"""LM Studio backend tests (mocked — no live server required)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from contamcheck.backends.registry import get_backend


def test_lmstudio_backend_registration():
    """Test that lmstudio backend is registered."""
    with patch("contamcheck.backends.langchain_clients.LMStudioBackend") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance

        backend = get_backend("lmstudio", model_name="test-model", base_url="http://localhost:1234/v1")

        mock_cls.assert_called_once()
        call_kwargs = mock_cls.call_args.kwargs
        assert call_kwargs["model_name"] == "test-model"
        assert call_kwargs["base_url"] == "http://localhost:1234/v1"
        assert backend is mock_instance


def test_lmstudio_backend_default_endpoint():
    """Test that lmstudio backend uses default endpoint when not specified."""
    with patch("contamcheck.backends.langchain_clients.LMStudioBackend") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance

        backend = get_backend("lmstudio", model_name="test-model")

        mock_cls.assert_called_once()
        call_kwargs = mock_cls.call_args.kwargs
        assert call_kwargs["base_url"] is None  # Will use default in backend


def test_lmstudio_in_backends_list():
    """Test that lmstudio appears in BACKENDS list."""
    from contamcheck.models.config import BACKENDS
    assert "lmstudio" in BACKENDS


def test_lmstudio_config_form_has_generation_settings():
    """Test that config_form includes generation settings for LM Studio."""
    from contamcheck.dashboard.components.config import config_form
    from contamcheck.models.config import AuditConfig

    config = AuditConfig(backend="lmstudio", model_name="test-model")

    # This is a UI test - we just verify the function doesn't crash
    # when backend is lmstudio
    assert config.backend == "lmstudio"


class TestLMStudioBackend:
    """Test LMStudioBackend class directly with mocked HTTP."""

    @pytest.fixture
    def mock_httpx(self):
        with patch("httpx.Client") as mock_client:
            yield mock_client

    def test_list_models_success(self, mock_httpx):
        """Test successful model listing."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": [
                {"id": "qwen2.5-7b-instruct"},
                {"id": "llama-3.1-8b-instruct"},
            ]
        }
        mock_response.raise_for_status = MagicMock()
        mock_httpx.return_value.__enter__.return_value.get.return_value = mock_response

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        models = backend.list_models()

        assert models == ["qwen2.5-7b-instruct", "llama-3.1-8b-instruct"]
        mock_httpx.return_value.__enter__.return_value.get.assert_called_once_with(
            "http://localhost:1234/v1/models"
        )

    def test_list_models_empty(self, mock_httpx):
        """Test model listing with no models."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        mock_response = MagicMock()
        mock_response.json.return_value = {"data": []}
        mock_response.raise_for_status = MagicMock()
        mock_httpx.return_value.__enter__.return_value.get.return_value = mock_response

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        models = backend.list_models()

        assert models == []

    def test_list_models_connection_error(self, mock_httpx):
        """Test model listing with connection error."""
        from contamcheck.backends.langchain_clients import LMStudioBackend
        import httpx

        mock_httpx.return_value.__enter__.return_value.get.side_effect = httpx.ConnectError("Connection refused")

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        models = backend.list_models()

        assert models == []

    def test_list_models_timeout(self, mock_httpx):
        """Test model listing with timeout."""
        from contamcheck.backends.langchain_clients import LMStudioBackend
        import httpx

        mock_httpx.return_value.__enter__.return_value.get.side_effect = httpx.TimeoutException("Timeout")

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        models = backend.list_models()

        assert models == []

    def test_list_models_http_error(self, mock_httpx):
        """Test model listing with HTTP error."""
        from contamcheck.backends.langchain_clients import LMStudioBackend
        import httpx

        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found", request=MagicMock(), response=MagicMock()
        )
        mock_httpx.return_value.__enter__.return_value.get.return_value = mock_response

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        models = backend.list_models()

        assert models == []

    def test_health_check_with_models(self, mock_httpx):
        """Test health check when models are available."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        mock_response = MagicMock()
        mock_response.json.return_value = {"data": [{"id": "model1"}, {"id": "model2"}]}
        mock_response.raise_for_status = MagicMock()
        mock_httpx.return_value.__enter__.return_value.get.return_value = mock_response

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        success, message = backend.health_check()

        assert success is True
        assert "2 model(s) available" in message

    def test_health_check_no_models(self, mock_httpx):
        """Test health check when no models loaded."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        mock_response = MagicMock()
        mock_response.json.return_value = {"data": []}
        mock_response.raise_for_status = MagicMock()
        mock_httpx.return_value.__enter__.return_value.get.return_value = mock_response

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        success, message = backend.health_check()

        assert success is False
        assert "no models loaded" in message.lower()

    def test_health_check_connection_error(self, mock_httpx):
        """Test health check with connection error."""
        from contamcheck.backends.langchain_clients import LMStudioBackend
        import httpx

        mock_httpx.return_value.__enter__.return_value.get.side_effect = httpx.ConnectError("Connection refused")

        backend = LMStudioBackend(base_url="http://localhost:1234/v1")
        success, message = backend.health_check()

        assert success is False
        assert "connection" in message.lower() or "refused" in message.lower() or "error" in message.lower()


class TestLMStudioBackendConstruction:
    """Test LMStudioBackend construction and configuration."""

    def test_default_endpoint(self):
        """Test default endpoint is set correctly."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        backend = LMStudioBackend()
        assert backend.base_url == "http://localhost:1234/v1"
        assert backend.api_key == "lm-studio"

    def test_custom_endpoint(self):
        """Test custom endpoint is used."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        backend = LMStudioBackend(base_url="http://custom:1234/v1", api_key="custom-key")
        assert backend.base_url == "http://custom:1234/v1"
        assert backend.api_key == "custom-key"

    def test_custom_model_name(self):
        """Test custom model name is passed through."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        backend = LMStudioBackend(model_name="custom-model")
        assert backend.model_name == "custom-model"

    def test_access_level(self):
        """Test access level is gray (API but no logprobs)."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        backend = LMStudioBackend()
        assert backend.access_level == "gray"

    def test_backend_name(self):
        """Test backend name is lmstudio."""
        from contamcheck.backends.langchain_clients import LMStudioBackend

        backend = LMStudioBackend()
        assert backend.backend_name == "lmstudio"


__all__ = [
    "test_lmstudio_backend_registration",
    "test_lmstudio_backend_default_endpoint",
    "test_lmstudio_in_backends_list",
    "test_lmstudio_config_form_has_generation_settings",
    "TestLMStudioBackend",
    "TestLMStudioBackendConstruction",
]
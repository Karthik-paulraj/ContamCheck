"""Optional real-LLM backends backed by langchain chat models.

Imports are guarded: these clients are only usable when the ``llm`` extra is
installed AND the user provides credentials (``ANTHROPIC_API_KEY`` /
``OPENAI_API_KEY`` / a local Ollama server). Without them the rest of the
framework is unaffected — agents simply record ``degraded=True`` for white-box
signals these backends cannot produce.
"""

from __future__ import annotations

import os
from typing import Any

from contamcheck.backends.base import BaseLLMBackend, BackendCapabilities, parse_mcq_answer
from contamcheck.utils.logging import get_logger

log = get_logger("backends.clients")

_SYSTEM_PROMPT = (
    "You are answering a multiple-choice question. "
    "Reply with ONLY the correct option, e.g. 'B' or the option text."
)


def _build_options_block(options: list[str]) -> str:
    return "\n".join(f"{chr(65 + i)}. {opt}" for i, opt in enumerate(options))


class _LangChainBase(BaseLLMBackend):
    """Common plumbing for langchain chat-model backends."""

    access_level = "gray"  # API access but no token-level log-probs

    #: langchain constructor kwarg that caps output length; providers differ
    #: (ChatOllama wants ollama's ``num_predict``, Anthropic/OpenAI take
    #: ``max_tokens``).
    _max_tokens_param = "max_tokens"

    def __init__(
        self,
        model_name: str = "",
        seed: int = 42,
        max_tokens: int = 256,
        **client_kwargs: Any,
    ) -> None:
        super().__init__(model_name=model_name, seed=seed)
        self.max_tokens = max_tokens
        # Forward an explicitly-requested model to the chat client; otherwise
        # leave it unset so subclasses can fall back to env vars / a default.
        if model_name:
            client_kwargs.setdefault("model", model_name)
        client_kwargs.setdefault(self._max_tokens_param, max_tokens)
        self.client = self._build_client(**client_kwargs)
        self.model_name = self.model_name or self.client.model_name or type(self).__name__

    def _build_client(self, **kwargs: Any):
        raise NotImplementedError

    def generate(self, prompt: str, max_tokens: int = 256) -> str | None:
        from langchain_core.messages import HumanMessage

        # Output caps are constructor-level kwargs for these chat clients;
        # passing them to invoke() leaks into the provider's raw HTTP call
        # (ChatOllama raised "Client.chat() got an unexpected keyword argument
        # 'max_tokens'"). The client is built with self.max_tokens instead.
        try:
            response = self.client.invoke([HumanMessage(content=prompt)])
            return str(response.content).strip()
        except Exception as exc:  # noqa: BLE001 - network/API errors degrade, not crash
            log.warning("generate() failed: %s", exc)
            return None

    def answer_mcq(
        self,
        question: str,
        options: list[str],
        seed: int | None = None,
    ) -> tuple[int, float]:
        text = self.generate(f"{_SYSTEM_PROMPT}\n\n{question}\n\n{_build_options_block(options)}")
        idx = parse_mcq_answer(text or "", options)
        if idx is not None:
            return idx, 0.8
        # Unknown answer -> assume chance so downstream consensus down-weights it.
        return 0, 1.0 / max(len(options), 1)


class AnthropicBackend(_LangChainBase):
    backend_name = "anthropic"

    def _build_client(self, **kwargs: Any):
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=kwargs.pop("model", None) or os.getenv("ANTHROPIC_MODEL") or "claude-sonnet-5", **kwargs)


class OpenAIBackend(_LangChainBase):
    backend_name = "openai"

    def _build_client(self, **kwargs: Any):
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=kwargs.pop("model", None) or os.getenv("OPENAI_MODEL") or "gpt-4o-mini", **kwargs)


class OllamaBackend(_LangChainBase):
    backend_name = "ollama"
    #: langchain-ollama caps output with ``num_predict``, not ``max_tokens``.
    _max_tokens_param = "num_predict"

    def _build_client(self, **kwargs: Any):
        from langchain_ollama import ChatOllama

        return ChatOllama(model=kwargs.pop("model", None) or os.getenv("OLLAMA_MODEL") or "llama3.1", **kwargs)


class LMStudioBackend(BaseLLMBackend):
    """LM Studio backend using OpenAI-compatible API.

    LM Studio exposes an OpenAI-compatible endpoint at ``http://localhost:1234/v1``
    by default. This backend uses ``langchain_openai.ChatOpenAI`` with a custom
    ``base_url`` to connect to the local LM Studio server.
    """

    backend_name = "lmstudio"
    access_level = "gray"  # API access but no token-level log-probs (for now)
    capabilities = BackendCapabilities(
        streaming=True,
        model_discovery=True,
    )

    def __init__(
        self,
        model_name: str = "",
        seed: int = 42,
        max_tokens: int = 256,
        base_url: str = "http://localhost:1234/v1",
        api_key: str = "lm-studio",  # dummy key for OpenAI client
        **client_kwargs: Any,
    ) -> None:
        # Initialize base class
        super().__init__(model_name=model_name, seed=seed)
        # Store LM Studio specific config
        self.base_url = base_url
        self.api_key = api_key
        self.max_tokens = max_tokens
        self._client = None
        self._client_kwargs = client_kwargs

    def _get_client(self):
        """Lazily build and return the ChatOpenAI client."""
        if self._client is None:
            self._client = self._build_client(**self._client_kwargs)
        return self._client

    def _build_client(self, **kwargs: Any):
        from langchain_openai import ChatOpenAI

        # Extract base_url and api_key from kwargs
        base_url = kwargs.pop("base_url", self.base_url)
        api_key = kwargs.pop("api_key", self.api_key)
        model = kwargs.pop("model", None) or os.getenv("LMSTUDIO_MODEL") or self.model_name or "local-model"

        return ChatOpenAI(
            base_url=base_url,
            api_key=api_key,
            model=model,
            streaming=True,  # Enable streaming for this client
            **kwargs,
        )

    def generate(self, prompt: str, max_tokens: int = 256) -> str | None:
        from langchain_core.messages import HumanMessage

        try:
            client = self._get_client()
            response = client.invoke([HumanMessage(content=prompt)])
            return str(response.content).strip()
        except Exception as exc:  # noqa: BLE001 - network/API errors degrade, not crash
            log.warning("generate() failed: %s", exc)
            return None

    def stream(self, prompt: str, max_tokens: int = 256) -> Iterator[str]:
        """Stream a completion token by token using LangChain's streaming."""
        from langchain_core.messages import HumanMessage

        try:
            client = self._get_client()
            for chunk in client.stream([HumanMessage(content=prompt)]):
                if chunk.content:
                    yield str(chunk.content)
        except Exception as exc:  # noqa: BLE001 - network/API errors degrade, not crash
            log.warning("stream() failed: %s", exc)
            # Fall back to non-streaming generate
            result = self.generate(prompt, max_tokens)
            if result:
                yield result

    def answer_mcq(
        self,
        question: str,
        options: list[str],
        seed: int | None = None,
    ) -> tuple[int, float]:
        text = self.generate(f"{_SYSTEM_PROMPT}\n\n{question}\n\n{_build_options_block(options)}")
        idx = parse_mcq_answer(text or "", options)
        if idx is not None:
            return idx, 0.8
        # Unknown answer -> assume chance so downstream consensus down-weights it.
        return 0, 1.0 / max(len(options), 1)

    def list_models(self) -> list[str]:
        """Fetch available models from LM Studio's OpenAI-compatible /v1/models endpoint."""
        import httpx

        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self.base_url.rstrip('/')}/models")
                response.raise_for_status()
                data = response.json()
                return [m["id"] for m in data.get("data", [])]
        except Exception:
            return []

    def health_check(self) -> tuple[bool, str]:
        """Check if LM Studio server is reachable and has models loaded."""
        import httpx

        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self.base_url.rstrip('/')}/models")
                response.raise_for_status()
                data = response.json()
                models = [m["id"] for m in data.get("data", [])]
                if models:
                    return True, f"Connected — {len(models)} model(s) available"
                return False, "Server reachable but no models loaded"
        except httpx.ConnectError as e:
            return False, f"Connection refused: {e}"
        except httpx.TimeoutException as e:
            return False, f"Connection timeout: {e}"
        except httpx.HTTPStatusError as e:
            return False, f"HTTP error {e.response.status_code}: {e}"
        except Exception as e:
            return False, f"Error: {e}"

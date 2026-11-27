"""Backend factory."""

from __future__ import annotations

from typing import Any

from contamcheck.backends.base import BaseLLMBackend

_BACKENDS = ("simulator", "anthropic", "openai", "ollama", "lmstudio")


def get_backend(name: str, **kwargs: Any) -> BaseLLMBackend:
    """Construct a backend by name.

    The simulator is built with its own keyword contract; real clients take
    ``model_name``/``seed`` plus arbitrary langchain kwargs (passed through).
    """
    if name == "simulator":
        from contamcheck.backends.simulator import SimulatorBackend

        return SimulatorBackend(
            memory_docs=kwargs.get("memory_docs", []),
            memorized_qa=kwargs.get("memorized_qa"),
            background_token_counter=kwargs.get("background_token_counter"),
            model_name=kwargs.get("model_name", "contamcheck-simulator"),
            seed=kwargs.get("seed", 42),
        )

    if name in ("anthropic", "openai", "ollama", "lmstudio"):
        from contamcheck.backends import langchain_clients

        cls = {
            "anthropic": langchain_clients.AnthropicBackend,
            "openai": langchain_clients.OpenAIBackend,
            "ollama": langchain_clients.OllamaBackend,
            "lmstudio": langchain_clients.LMStudioBackend,
        }[name]
        return cls(
            model_name=kwargs.get("model_name", ""),
            seed=kwargs.get("seed", 42),
            base_url=kwargs.get("base_url"),
            api_key=kwargs.get("api_key"),
            max_tokens=kwargs.get("max_tokens", 256),
        )

    raise ValueError(f"unknown backend {name!r}; expected one of {sorted(_BACKENDS)}")

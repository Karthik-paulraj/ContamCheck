"""ContamCheck Configuration Store.

Persists audit configuration profiles to JSON file.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from contamcheck.models.config import AuditConfig
from contamcheck.utils.serialization import to_dict

CONFIG_DIR = Path.home() / ".contamcheck"
PROFILES_FILE = CONFIG_DIR / "profiles.json"
MODEL_CONFIGS_FILE = CONFIG_DIR / "model_configs.json"


@dataclass
class Profile:
    """Saved audit configuration profile."""
    name: str
    description: str = ""
    config: dict = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        return cls(**data)


@dataclass
class ModelConfig:
    """Saved model/backend configuration."""
    backend: str
    model_name: str
    base_url: str | None = None
    api_key: str | None = None
    extra_params: dict = field(default_factory=dict)
    is_default: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ModelConfig":
        return cls(**data)


class ConfigStore:
    """Manages persisted configuration profiles and model configs."""

    def __init__(self):
        self._ensure_config_dir()

    def _ensure_config_dir(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # ──────────────────────────────────────────────────────────────
    # Profiles
    # ──────────────────────────────────────────────────────────────

    def _load_profiles(self) -> dict[str, Profile]:
        if not PROFILES_FILE.exists():
            return {}
        try:
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {name: Profile.from_dict(p) for name, p in data.items()}
        except Exception:
            return {}

    def _save_profiles(self, profiles: dict[str, Profile]) -> None:
        data = {name: p.to_dict() for name, p in profiles.items()}
        with open(PROFILES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def list_profiles(self) -> list[Profile]:
        return list(self._load_profiles().values())

    def get_profile(self, name: str) -> Profile | None:
        profiles = self._load_profiles()
        return profiles.get(name)

    def save_profile(self, profile: Profile) -> None:
        profiles = self._load_profiles()
        profiles[profile.name] = profile
        self._save_profiles(profiles)

    def delete_profile(self, name: str) -> bool:
        profiles = self._load_profiles()
        if name in profiles:
            del profiles[name]
            self._save_profiles(profiles)
            return True
        return False

    def load_profile_config(self, name: str) -> AuditConfig | None:
        """Load a profile and return as AuditConfig."""
        profile = self.get_profile(name)
        if not profile:
            return None
        try:
            return AuditConfig(**profile.config)
        except Exception:
            return None

    def save_current_as_profile(
        self,
        name: str,
        config: AuditConfig,
        description: str = "",
    ) -> Profile:
        """Save current configuration as a named profile."""
        from datetime import datetime
        now = datetime.now().isoformat()
        profile = Profile(
            name=name,
            description=description,
            config=to_dict(config),
            created_at=now,
            updated_at=now,
        )
        self.save_profile(profile)
        return profile

    # ──────────────────────────────────────────────────────────────
    # Model Configurations
    # ──────────────────────────────────────────────────────────────

    def _load_model_configs(self) -> dict[str, ModelConfig]:
        if not MODEL_CONFIGS_FILE.exists():
            return {}
        try:
            with open(MODEL_CONFIGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {name: ModelConfig.from_dict(c) for name, c in data.items()}
        except Exception:
            return {}

    def _save_model_configs(self, configs: dict[str, ModelConfig]) -> None:
        data = {name: c.to_dict() for name, c in configs.items()}
        with open(MODEL_CONFIGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def list_model_configs(self) -> list[ModelConfig]:
        return list(self._load_model_configs().values())

    def get_model_config(self, backend: str) -> ModelConfig | None:
        configs = self._load_model_configs()
        return configs.get(backend)

    def save_model_config(self, config: ModelConfig) -> None:
        configs = self._load_model_configs()
        configs[config.backend] = config
        self._save_model_configs(configs)

    def delete_model_config(self, backend: str) -> bool:
        configs = self._load_model_configs()
        if backend in configs:
            del configs[backend]
            self._save_model_configs(configs)
            return True
        return False

    def get_default_model_config(self) -> ModelConfig | None:
        configs = self._load_model_configs()
        for config in configs.values():
            if config.is_default:
                return config
        return list(configs.values())[0] if configs else None

    def set_default_model_config(self, backend: str) -> bool:
        configs = self._load_model_configs()
        if backend not in configs:
            return False
        for name, config in configs.items():
            config.is_default = (name == backend)
        self._save_model_configs(configs)
        return True


# Global instance
_config_store: ConfigStore | None = None


def get_config_store() -> ConfigStore:
    """Get the global config store instance."""
    global _config_store
    if _config_store is None:
        _config_store = ConfigStore()
    return _config_store


__all__ = ["ConfigStore", "Profile", "ModelConfig", "get_config_store"]
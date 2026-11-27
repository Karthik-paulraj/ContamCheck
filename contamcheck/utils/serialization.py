"""Dataclass <-> dict/JSON serialization without pydantic.

``to_dict`` is ``dataclasses.asdict`` with a marker so tuples survive the
``list`` JSON round-trip. ``from_dict`` recursively rebuilds a dataclass from a
plain dict using ``typing.get_type_hints`` to resolve annotations (works with
``from __future__ import annotations``).
"""

from __future__ import annotations

import dataclasses
import json
import typing
from typing import Any, Type, TypeVar

T = TypeVar("T")

_TUPLE_MARKER = "__tuple__"


def to_dict(obj: Any) -> Any:
    """Convert a dataclass (or list/dict of dataclasses) into JSON-safe dicts."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            f.name: to_dict(getattr(obj, f.name)) for f in dataclasses.fields(obj)
        }
    if isinstance(obj, tuple):
        return {_TUPLE_MARKER: [to_dict(v) for v in obj]}
    if isinstance(obj, list):
        return [to_dict(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): to_dict(v) for k, v in obj.items()}
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, (int, float, str)):
        return obj
    if hasattr(obj, "item") and callable(getattr(obj, "item")):
        return obj.item()  # numpy scalar
    return str(obj)


def _element_type(annotation: Any) -> Any:
    """Element dataclass type of a ``list[X]`` / ``tuple[X, ...]`` annotation."""
    origin = typing.get_origin(annotation)
    if origin in (list, tuple):
        args = typing.get_args(annotation)
        if args and dataclasses.is_dataclass(args[0]):
            return args[0]
    return None


def _rebuild(annotation: Any, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, dict) and _TUPLE_MARKER in value:
        return tuple(value[_TUPLE_MARKER])
    if dataclasses.is_dataclass(annotation) and isinstance(value, dict):
        return from_dict(annotation, value)
    elem = _element_type(annotation)
    if elem is not None and isinstance(value, list):
        return [from_dict(elem, v) for v in value]
    return value


def from_dict(cls: Type[T], data: Any) -> T:
    """Rebuild a dataclass instance (or list/tuple) from plain dicts."""
    if data is None:
        return None  # type: ignore[return-value]

    if not dataclasses.is_dataclass(cls):
        return data  # type: ignore[return-value]

    try:
        hints = typing.get_type_hints(cls)
    except Exception:  # noqa: BLE001 - missing globals shouldn't break round-trips
        hints = {f.name: f.type for f in dataclasses.fields(cls)}

    kwargs: dict[str, Any] = {}
    for f in dataclasses.fields(cls):
        if f.name not in data:
            continue
        kwargs[f.name] = _rebuild(hints.get(f.name, f.type), data[f.name])
    return cls(**kwargs)


def to_json(obj: Any, **kwargs: Any) -> str:
    return json.dumps(to_dict(obj), **kwargs)


def from_json(cls: Type[T], text: str) -> T:
    return from_dict(cls, json.loads(text))

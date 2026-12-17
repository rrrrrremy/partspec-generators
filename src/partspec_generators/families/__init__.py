"""Discover public generator registrations and dimension tables."""
from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType

from .pololu_n20 import gen_pololu_n20_gearmotor as gen_pololu_n20_gearmotor
from .shaft_supports import gen_linear_shaft_support as gen_linear_shaft_support


def family_modules(package: str = __name__) -> list[ModuleType]:
    path = importlib.import_module(package).__path__
    mods = []
    for info in sorted(pkgutil.iter_modules(path), key=lambda i: i.name):
        if not info.name.startswith("_"):
            mods.append(importlib.import_module(f"{package}.{info.name}"))
    return mods


def merged(attr: str, kind: type, package: str = __name__) -> dict | list:
    out = kind()
    seen: dict[str, str] = {}
    for mod in family_modules(package):
        value = getattr(mod, attr, kind())
        if isinstance(out, dict):
            for key in value:
                if key in seen:
                    raise RuntimeError(f"{attr} key {key!r} defined by both {seen[key]} and {mod.__name__}")
                seen[key] = mod.__name__
            out.update(value)
        else:
            out.extend(value)
    return out

"""Build local CAD shapes and placement data. Load OpenCASCADE only on demand."""

from __future__ import annotations

from copy import deepcopy
from inspect import Parameter, signature
from os import PathLike
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from build123d import Shape

__all__ = ["list_generators", "generate", "generate_with_manifest", "export_step"]


def _defaults(entry: dict) -> dict:
    # Four drawing-based families require a model. Use the first advertised
    # drawing so every generator can be previewed without supplying parameters.
    defaults = {}
    for key, param in signature(entry["fn"]).parameters.items():
        defaults[key] = entry["params"][key][0] if param.default is Parameter.empty else param.default
    return defaults


def list_generators() -> dict[str, dict[str, Any]]:
    """Return JSON-compatible parameter and source metadata keyed by generator name.

    Each case in `offered` is a product of compatible stock choices. Some
    generators also accept custom values as described in `params`.
    """
    from .domains import GENERATOR_DOMAINS
    from .families import merged
    from .generators import GENERATOR_FIDELITY, GENERATOR_REGISTRY
    from .spec_tables import SPEC_TABLES

    tables = {**merged("SPEC_TABLES", dict), **SPEC_TABLES}
    listing = {}
    for name, entry in GENERATOR_REGISTRY.items():
        defaults = _defaults(entry)
        domain = entry.get("domain") or GENERATOR_DOMAINS[name]
        params = dict(entry["params"])
        if "threaded" in defaults:
            params["threaded"] = [False]
        if "leg_mm" in defaults:
            params["leg_mm"] = "optional, fixed by bracket series"
        citations = []
        if name in tables:
            spec = tables[name](defaults)
            citations = sorted({d.url for d in spec.dimensions})
        listing[name] = {
            "name": name,
            "description": entry["description"],
            "params": params,
            "defaults": defaults,
            "offered": domain.get("cases", [domain]),
            "source": domain.get("source") or GENERATOR_DOMAINS[name]["source"],
            "citations": citations,
            "fidelity": GENERATOR_FIDELITY[name],
        }
    return deepcopy(listing)


def _build(name: str, params: dict):
    from .generators import GENERATOR_REGISTRY, _reject_bad_numbers

    if name not in GENERATOR_REGISTRY:
        raise ValueError(f"Unknown generator {name!r}. See list_generators() for available names.")
    entry = GENERATOR_REGISTRY[name]
    _reject_bad_numbers(name, params)
    return entry["fn"](**{**_defaults(entry), **params})


def generate(name: str, **params: Any) -> Shape:
    """Build a shape in millimetres, including compounds for multi-part models."""
    return _build(name, params)[0]


def generate_with_manifest(name: str, **params: Any) -> tuple[Shape, dict[str, Any]]:
    """Build a shape and return its declared placement and dimensional metadata."""
    from .frames import annotate_datum_transforms, finalize_frame
    from .generators import GENERATOR_FIDELITY

    shape, data = _build(name, params)
    manifest = {key: data[key] for key in (
        "part_id", "name", "standards", "parametric", "frame", "datums",
        "keepout_zones", "manufacturing_clearances",
    ) if key in data}
    provenance = data.get("provenance", {})
    manifest["fidelity"] = provenance.get("geometry_fidelity", GENERATOR_FIDELITY[name])
    manifest["approximated_features"] = provenance.get("approximated_features", [])
    annotate_datum_transforms(manifest)
    finalize_frame(manifest["frame"])
    return shape, manifest


def export_step(shape: Shape, path: str | PathLike[str]) -> bool:
    """Write the shape to a STEP file using build123d."""
    from build123d import export_step as write_step

    return write_step(shape, str(path))

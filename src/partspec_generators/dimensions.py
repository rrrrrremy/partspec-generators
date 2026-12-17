"""Dimension records and declarative measurements for the cited tables."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CitationDerivation:
    """A dimension calculated from printed values and a documented input offset."""

    printed_terms: tuple[tuple[float, float], ...]  # (value in mm, multiplier)
    offset_mm: float = 0.0
    explanation: str = ""


@dataclass(frozen=True)
class Dimension:
    name: str
    value_mm: float
    tolerance_mm: float
    url: str
    page: int
    measurement: tuple
    derivation: CitationDerivation | None = None


@dataclass(frozen=True)
class Invariant:
    measurement: tuple
    expected: float
    tolerance: float = 0


@dataclass(frozen=True)
class PartSpec:
    dimensions: tuple[Dimension, ...]
    invariants: tuple[Invariant, ...]

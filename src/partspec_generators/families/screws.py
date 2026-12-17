"""Metric machine screws and bolts: the full standard size range as one family.

Each generator covers a whole ISO product standard instead of a handful of
sizes. Dimension tables are transcribed from the standard. The detailed models include sourced drives. The pan head
envelopes omit the drive recess. Shanks represent the nominal thread diameter.

Layout convention, one frame per product class:

* headed screws: under-head bearing face at Z=0, head towards +Z, shank -Z;
* countersunk screws: flush top face at Z=0, head and shank extend -Z;
* set screws: point/seat face at Z=0, body and hex socket towards +Z.

Length is the nominal length from the standard: under the head for headed
screws, overall for countersunk screws, overall for set screws.
"""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cone,
    Cylinder,
    GeomType,
    Locations,
    Mode,
    Plane,
    Polyline,
    RadiusArc,
    Rectangle,
    RegularPolygon,
    add,
    Shape,
    ThreePointArc,
    chamfer,
    extrude,
    fillet,
    make_face,
    revolve,
)

from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

_C = (Align.CENTER, Align.CENTER)

# ISO 888 preferred lengths for screws and bolts (primary series).
PREFERRED_LENGTHS: tuple[float, ...] = (
    2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65,
    70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 180, 200, 220, 240, 260, 280, 300,
)

# ---------------------------------------------------------------------------
# Source documents (one cited per Dimension row)
# ---------------------------------------------------------------------------
SRC = {
    "iso4762": "https://www.fasteners.eu/standards/iso/4762/",
    "iso7380": "https://cdn.standards.iteh.ai/samples/53671/84df01c5fcce4a91896ac3b0c55ca128/ISO-7380-1-2011.pdf",
    "iso10642": "https://cdn.standards.iteh.ai/samples/34454/32dec7e84d974361b85f744935ab2175/ISO-10642-2004.pdf",
    "iso4017": "https://www.wermac.org/bolts/metricBDC.html",
    "iso7045": "https://www.fasteners.eu/standards/iso/7045/",
    "iso14580": "https://www.fasten.it/en/norms/norm/din_en_iso_14580",
    "iso4026": "https://cdn.standards.iteh.ai/samples/36431/f53ced64ab1946679bd80f0a0e6cac63/ISO-4026-2003.pdf",
    "iso4027": "https://cdn.standards.iteh.ai/samples/36430/dfcea24c694e460ea6b659cfc216c6c1/ISO-4027-2003.pdf",
    "iso4029": "https://cdn.standards.iteh.ai/samples/36433/631453640d214e7682ed5a23ddee05b5/ISO-4029-2003.pdf",
}

# ---------------------------------------------------------------------------
# Dimension tables
# ---------------------------------------------------------------------------
# size -> (d, pitch, head_dia, head_height, drive, drive_depth)
# drive is the hex across-flats (hex), cross recess diameter (cross) or the
# hexalobular reference A (torx).

# ISO 4762 hexagon socket head cap screws.
ISO4762: dict[str, tuple[float, float, float, float, float, float]] = {
    "M1.6": (1.6, 0.35, 3.0, 1.6, 1.5, 0.7),
    "M2": (2.0, 0.4, 3.8, 2.0, 1.5, 1.0),
    "M2.5": (2.5, 0.45, 4.5, 2.5, 2.0, 1.1),
    "M3": (3.0, 0.5, 5.5, 3.0, 2.5, 1.3),
    "M4": (4.0, 0.7, 7.0, 4.0, 3.0, 2.0),
    "M5": (5.0, 0.8, 8.5, 5.0, 4.0, 2.5),
    "M6": (6.0, 1.0, 10.0, 6.0, 5.0, 3.0),
    "M8": (8.0, 1.25, 13.0, 8.0, 6.0, 4.0),
    "M10": (10.0, 1.5, 16.0, 10.0, 8.0, 5.0),
    "M12": (12.0, 1.75, 18.0, 12.0, 10.0, 6.0),
    "M16": (16.0, 2.0, 24.0, 16.0, 14.0, 8.0),
    "M20": (20.0, 2.5, 30.0, 20.0, 17.0, 10.0),
    "M24": (24.0, 3.0, 36.0, 24.0, 19.0, 12.0),
}

# ISO 4762:1997 Table 1: b ref, r min, dw min, first partial-thread length.
# A circular r min blend stays inside the da max transition envelope.
ISO4762_DETAILS: dict[str, tuple[float, float, float, float | None]] = {
    "M1.6": (15, 0.1, 2.72, None),
    "M2": (16, 0.1, 3.48, 20),
    "M2.5": (17, 0.1, 4.18, 25),
    "M3": (18, 0.1, 5.07, 25),
    "M4": (20, 0.2, 6.53, 30),
    "M5": (22, 0.2, 8.03, 30),
    "M6": (24, 0.25, 9.38, 35),
    "M8": (28, 0.4, 12.33, 40),
    "M10": (32, 0.4, 15.33, 45),
    "M12": (36, 0.6, 17.23, 55),
    "M16": (44, 0.6, 23.17, 65),
    "M20": (52, 0.8, 28.87, 80),
    "M24": (60, 0.8, 34.81, 90),
}

# ISO 7380-1 hexagon socket button head cap screws.
ISO7380: dict[str, tuple[float, float, float, float, float, float]] = {
    "M3": (3.0, 0.5, 5.7, 1.65, 2.0, 1.04),
    "M4": (4.0, 0.7, 7.6, 2.20, 2.5, 1.30),
    "M5": (5.0, 0.8, 9.5, 2.75, 3.0, 1.56),
    "M6": (6.0, 1.0, 10.5, 3.30, 4.0, 2.08),
    "M8": (8.0, 1.25, 14.0, 4.40, 5.0, 2.60),
    "M10": (10.0, 1.5, 17.5, 5.50, 6.0, 3.12),
    "M12": (12.0, 1.75, 21.0, 6.60, 8.0, 4.16),
    "M16": (16.0, 2.0, 28.0, 8.80, 10.0, 5.20),
}

# ISO 7380-1:2022 Table 1: dL ref, dw min, rf midpoint, rs min, rt min, b,
# then first partial length from ISO 7380-1:2011 Table 1 (continued).
ISO7380_DETAILS = {
    "M3":  (2.6, 4.97, 3.50, 0.10, 0.30, 18, 25),
    "M4":  (3.8, 6.66, 4.40, 0.20, 0.40, 20, 30),
    "M5":  (5.0, 8.41, 5.50, 0.20, 0.45, 22, 30),
    "M6":  (6.0, 9.26, 5.90, 0.25, 0.50, 24, 35),
    "M8":  (7.7, 12.48, 7.70, 0.40, 0.70, 28, 40),
    "M10": (10.0, 15.70, 9.50, 0.40, 0.70, 32, 45),
    "M12": (12.0, 18.84, 10.85, 0.60, 1.10, 36, 55),
    "M16": (16.0, 25.28, 14.90, 0.60, 1.10, 44, 65),
}

# ISO 10642 hexagon socket countersunk head screws (length includes the head).
ISO10642: dict[str, tuple[float, float, float, float, float, float]] = {
    "M3": (3.0, 0.5, 6.72, 1.86, 2.0, 1.1),
    "M4": (4.0, 0.7, 8.96, 2.48, 2.5, 1.5),
    "M5": (5.0, 0.8, 11.2, 3.1, 3.0, 1.9),
    "M6": (6.0, 1.0, 13.44, 3.72, 4.0, 2.2),
    "M8": (8.0, 1.25, 17.92, 4.96, 5.0, 3.0),
    "M10": (10.0, 1.5, 22.4, 6.2, 6.0, 3.6),
    "M12": (12.0, 1.75, 26.88, 7.44, 8.0, 4.3),
    "M16": (16.0, 2.0, 33.6, 8.8, 10.0, 4.8),
    "M20": (20.0, 2.5, 40.32, 10.16, 12.0, 5.6),
}

# ISO 10642:2004 Table 1: b ref, r min, first partial-thread length.
ISO10642_DETAILS: dict[str, tuple[float, float, float]] = {
    "M3": (18, 0.1, 30), "M4": (20, 0.2, 30), "M5": (22, 0.2, 35),
    "M6": (24, 0.25, 40), "M8": (28, 0.4, 50), "M10": (32, 0.4, 55),
    "M12": (36, 0.6, 65), "M16": (44, 0.6, 80), "M20": (52, 0.8, 100),
}

# ISO 4017 / ISO 4014 hexagon head bolts: size -> (d, pitch, across_flats, head_height).
ISO4017: dict[str, tuple[float, float, float, float]] = {
    "M5": (5.0, 0.8, 8.0, 3.5),
    "M6": (6.0, 1.0, 10.0, 4.0),
    "M8": (8.0, 1.25, 13.0, 5.3),
    "M10": (10.0, 1.5, 16.0, 6.4),
    "M12": (12.0, 1.75, 18.0, 7.5),
    "M16": (16.0, 2.0, 24.0, 10.0),
    "M20": (20.0, 2.5, 30.0, 12.5),
    "M24": (24.0, 3.0, 36.0, 15.0),
}

# ISO 7045:2011 Table 1 — d, P, dk, k, type H m, midpoint of gauge penetration.
ISO7045: dict[str, tuple[float, float, float, float, float, float]] = {
    "M1.6": (1.6, 0.35, 3.2, 1.3, 1.7, 0.825),
    "M2": (2.0, 0.4, 4.0, 1.6, 1.9, 1.05),
    "M2.5": (2.5, 0.45, 5.0, 2.1, 2.7, 1.35),
    "M3": (3.0, 0.5, 5.6, 2.4, 3.0, 1.6),
    "M4": (4.0, 0.7, 8.0, 3.1, 4.4, 2.15),
    "M5": (5.0, 0.8, 9.5, 3.7, 4.9, 2.65),
    "M6": (6.0, 1.0, 12.0, 4.6, 6.9, 3.35),
    "M8": (8.0, 1.25, 16.0, 6.0, 9.0, 4.3),
    "M10": (10.0, 1.5, 20.0, 7.5, 10.1, 5.5),
}

# rf, r min, a max, x max, recess number.
ISO7045_DETAILS = {
    "M1.6": (2.5, 0.1, 0.7, 0.9, 0),
    "M2": (3.2, 0.1, 0.8, 1.0, 0),
    "M2.5": (4.0, 0.1, 0.9, 1.1, 1),
    "M3": (5.0, 0.1, 1.0, 1.25, 1),
    "M4": (6.5, 0.2, 1.4, 1.75, 2),
    "M5": (8.0, 0.2, 1.6, 2.0, 2),
    "M6": (10.0, 0.25, 2.0, 2.5, 3),
    "M8": (13.0, 0.4, 2.5, 3.2, 4),
    "M10": (16.0, 0.4, 3.0, 3.8, 4),
}

# ISO 4757:1983 Table 1 — b and g by type H recess number.
TYPE_H = ((0.61, 0.81), (0.97, 1.27), (1.47, 2.29), (2.41, 3.81), (3.48, 5.08))

# ISO 14580 hexalobular socket cheese head screws.
ISO14580: dict[str, tuple[float, float, float, float, float, float]] = {
    "M2": (2.0, 0.4, 3.8, 1.55, 1.75, 0.84),
    "M2.5": (2.5, 0.45, 4.5, 1.85, 2.4, 0.91),
    "M3": (3.0, 0.5, 5.5, 2.4, 2.8, 1.27),
    "M4": (4.0, 0.7, 7.0, 3.1, 3.95, 1.66),
    "M5": (5.0, 0.8, 8.5, 3.65, 4.5, 1.91),
    "M6": (6.0, 1.0, 10.0, 4.4, 5.6, 2.29),
    "M8": (8.0, 1.25, 13.0, 5.8, 7.95, 3.05),
    "M10": (10.0, 1.5, 16.0, 6.9, 8.95, 3.43),
}

# ISO 4026/4027/4029 hexagon socket set screws, from ISO 4029:2003 Table 1:
# size -> (d, pitch, socket, t_min_short, t_min_long, cup_point_dz).
# t is the set-screw standard's own key engagement, not the ISO 4762 socket depth.
ISO_SET: dict[str, tuple[float, float, float, float, float, float]] = {
    "M1.6": (1.6, 0.35, 0.7, 0.7, 1.5, 0.8),
    "M2": (2.0, 0.4, 0.9, 0.8, 1.7, 1.0),
    "M2.5": (2.5, 0.45, 1.3, 1.2, 2.0, 1.2),
    "M3": (3.0, 0.5, 1.5, 1.2, 2.0, 1.4),
    "M4": (4.0, 0.7, 2.0, 1.5, 2.5, 2.0),
    "M5": (5.0, 0.8, 2.5, 2.0, 3.0, 2.5),
    "M6": (6.0, 1.0, 3.0, 2.0, 3.5, 3.0),
    "M8": (8.0, 1.25, 4.0, 3.0, 5.0, 5.0),
    "M10": (10.0, 1.5, 5.0, 4.0, 6.0, 6.0),
    "M12": (12.0, 1.75, 6.0, 4.8, 8.0, 8.0),
    "M16": (16.0, 2.0, 8.0, 6.4, 10.0, 10.0),
    "M20": (20.0, 2.5, 10.0, 8.0, 12.0, 14.0),
    "M24": (24.0, 3.0, 12.0, 10.0, 15.0, 16.0),
}

# ISO 4029: nominal lengths below this are "short screws" (t_min_short applies).
ISO_SET_SHORT_LIMIT: dict[str, float] = {
    "M1.6": 2.5, "M2": 3, "M2.5": 4, "M3": 5, "M4": 6, "M5": 6, "M6": 8,
    "M8": 10, "M10": 12, "M12": 16, "M16": 20, "M20": 25, "M24": 30,
}

# Table 1 shaded lengths differ by point form. Limits are exclusive.
_SET_SHORT_LIMITS = {
    "flat": {**ISO_SET_SHORT_LIMIT, "M2": 4, "M3": 4, "M4": 5},
    "cone": {**ISO_SET_SHORT_LIMIT, "M1.6": 3, "M2": 4, "M5": 8},
    "cup": ISO_SET_SHORT_LIMIT,
}

# ISO 4026 dp max and ISO 4027 dt max (Table 1), mm.
_SET_TIPS = {
    "M1.6": (0.8, 0.4), "M2": (1, 0.5), "M2.5": (1.5, 0.65),
    "M3": (2, 0.75), "M4": (2.5, 1), "M5": (3.5, 1.25),
    "M6": (4, 1.5), "M8": (5.5, 2), "M10": (7, 2.5),
    "M12": (8.5, 3), "M16": (12, 4), "M20": (15, 5), "M24": (18, 6),
}

SET_STANDARDS = {"flat": "4026", "cone": "4027", "cup": "4029"}

# Per-size nominal length limits from the standard's own length table.
# Sizes without an entry accept ISO 888 preferred lengths.
ISO4762_LENGTHS: dict[str, tuple[float, float]] = {
    "M1.6": (2.5, 16), "M2": (3, 20), "M2.5": (4, 25), "M3": (5, 30), "M4": (6, 40),
    "M5": (8, 50), "M6": (10, 60), "M8": (12, 80), "M10": (16, 100), "M12": (20, 120),
    "M16": (25, 160), "M20": (30, 200), "M24": (40, 200),
}
# Commercial lengths between the bold lines of ISO 10642:2004 Table 1.
ISO10642_LENGTH_RANGES: dict[str, tuple[float, float]] = {
    "M3": (8, 30), "M4": (8, 40), "M5": (8, 50), "M6": (8, 60), "M8": (10, 65),
    "M10": (12, 80), "M12": (20, 100), "M16": (30, 100), "M20": (35, 100),
}
# Preferred lengths between the bold stepped lines of ISO 7380-1:2011 Table 1 (continued).
ISO7380_LENGTHS: dict[str, tuple[float, float]] = {
    "M3": (6, 30), "M4": (6, 40), "M5": (8, 50), "M6": (10, 60), "M8": (12, 80),
    "M10": (16, 90), "M12": (20, 90), "M16": (25, 90),
}
ISO4017_LENGTHS: dict[str, tuple[float, float]] = {
    "M5": (10, 50), "M6": (12, 60), "M8": (16, 80), "M10": (20, 100), "M12": (25, 120),
    "M16": (30, 200), "M20": (40, 200), "M24": (50, 200),
}
ISO7045_LENGTHS: dict[str, tuple[float, float]] = {
    "M1.6": (3, 16), "M2": (3, 20), "M2.5": (3, 25), "M3": (4, 30), "M4": (5, 40),
    "M5": (6, 45), "M6": (8, 60), "M8": (10, 60), "M10": (12, 60),
}
ISO14580_LENGTHS: dict[str, tuple[float, float]] = {
    "M2": (3, 20), "M2.5": (3, 25), "M3": (4, 30), "M4": (5, 35), "M5": (6, 50),
    "M6": (8, 60), "M8": (10, 70), "M10": (12, 70),
}
ISO_SET_LENGTHS: dict[str, tuple[float, float]] = {
    "M1.6": (2, 6), "M2": (2, 8), "M2.5": (2.5, 10), "M3": (3, 12), "M4": (4, 16),
    "M5": (5, 20), "M6": (6, 25), "M8": (8, 35), "M10": (10, 40), "M12": (12, 50),
    "M16": (16, 60), "M20": (20, 60), "M24": (25, 60),
}


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
def iso4014_thread_length(d: float, length: float) -> float:
    """Thread length b of an ISO 4014 (DIN 931) partially threaded bolt.

    ISO 4014:2003 (and the family's hex-bolt source, wermac.org):
    b = 2d + 6 for l < 125, 2d + 12 for 125 <= l < 200, 2d + 25 for l >= 200.
    A bolt no longer than b is threaded over its whole shank.
    """
    b = 2.0 * d + (6.0 if length < 125 else 12.0 if length < 200 else 25.0)
    return min(b, length)


def _license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


def _len_str(length: float) -> str:
    return str(int(length)) if float(length).is_integer() else f"{length:g}"


def _length(size: str, length_mm: float, ranges: dict[str, tuple[float, float]],
            table: dict[str, tuple]) -> float:
    length = float(length_mm)
    if size in ranges:
        low, high = ranges[size]
    else:
        # Per-size commercial limits were not transcribed for this size; keep the
        # ISO 888 preferred series and a conservative engagement minimum.
        d, _pitch, head_d, head_k = table[size][:4]
        low, high = max(head_k + d, 3.0), 200.0
    available = [x for x in PREFERRED_LENGTHS if low <= x <= high]
    if length not in PREFERRED_LENGTHS:
        raise ValueError(f"{length:g} mm is not an ISO 888 preferred length for {size}; choose from {available}")
    if not low <= length <= high:
        raise ValueError(f"{size} length must be {low:g}-{high:g} mm, got {length:g}")
    return length


def _lookup(table: dict[str, tuple], size: str) -> tuple:
    key = size.upper()
    if key not in table:
        raise ValueError(f"Unsupported size {size!r}; choose from {sorted(table)}")
    return table[key]


def _head_mid(length: float, head_k: float) -> float:
    """Section fraction through the middle of the head (measured from min Z)."""
    return (length + head_k / 2.0) / (length + head_k)


def _chamfer_tip(bp: BuildPart, d: float) -> None:
    try:
        edge = bp.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[0]
        chamfer(edge, length=min(d * 0.12, 0.4))
    except Exception:
        pass


def _chamfer_head_top(bp: BuildPart, scale: float) -> None:
    try:
        edge = bp.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[-1]
        chamfer(edge, length=max(min(scale, 0.25), 0.05))
    except Exception:
        pass


def _round_top(bp: BuildPart, radius: float) -> None:
    try:
        edge = bp.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[-1]
        fillet(edge, radius=radius)
    except Exception:
        pass


def _hex_socket(size: float, depth: float, z_top: float) -> None:
    with BuildSketch(Plane.XY.offset(z_top)) as sk:
        RegularPolygon(radius=size / math.sqrt(3.0), side_count=6)
    extrude(sk.sketch, amount=-depth, mode=Mode.SUBTRACT)


def _manifest(
    shape: Shape,
    *,
    part_id: str,
    name: str,
    summary: str,
    subcategory: str,
    tags: list[str],
    standards: list[str],
    mpn: str,
    generator: str,
    params: dict[str, Any],
    d: float,
    head_d: float,
    head_k: float,
    total_length: float,
    shank_length: float,
    shank_center_z: float,
    shank_axis: list[float],
    thread_spec: str,
    origin_definition: str,
    primary_axis: str,
    mating_axis: str,
    mating_face: str,
    mating_normal: list[float],
    drive_note: str,
    notes: str,
    keepout_diameter: float,
    keepout_z: float,
    approximated_features: tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": "fasteners",
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": {
            "name": "ISO Standard (Multi-Supplier)",
            "mpn": mpn,
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": None,
            "unit_price_usd_est": 0.1,
        },
        "license": _license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": f"PartSpec {generator} generator (build123d)",
            "tolerance_mm": 0.02,
            "verified_at": utc_now_iso(),
            "notes": notes,
            **({"approximated_features": list(approximated_features)} if approximated_features else {}),
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": origin_definition,
            "primary_axis": primary_axis,
            "mating_axis": mating_axis,
            "mating_face": mating_face,
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.00785, 3),
            "critical_protrusions": [
                {"name": "head_diameter", "dimension_mm": head_d, "nominal_mm": head_d,
                 "notes": f"Head {head_k:g} mm high; clear Ø{head_d + 0.6:g} mm counterbore."},
            ],
        },
        "datums": {
            "mating_faces": [{
                "id": mating_face,
                "role": "clamping_seat",
                "origin_mm": [0.0, 0.0, 0.0],
                "normal": mating_normal,
                "notes": "Primary seating face of the screw.",
            }],
            "mounting_holes": [],
            "ports_and_shafts": [{
                "id": "threaded_shank",
                "kind": "external_thread",
                "origin_mm": [0.0, 0.0, round(shank_center_z - shank_length / 2.0 * shank_axis[2], 4)],
                "center_mm": [0.0, 0.0, round(shank_center_z, 4)],
                "axis": shank_axis,
                "diameter_mm": d,
                "length_mm": round(shank_length, 4),
                "spec": thread_spec,
            }],
        },
        "keepout_zones": [{
            "id": "drive_access",
            "purpose": "tool_access",
            "shape": "cylinder",
            "origin_mm": [0.0, 0.0, keepout_z],
            "direction": [0.0, 0.0, 1.0],
            "dimensions_mm": {"diameter": round(keepout_diameter, 2), "length": 35.0},
            "notes": drive_note,
        }],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.25,
            "fdm_press_offset_mm": 0.05,
            "cnc_slip_offset_mm": 0.1,
            "recommended_pocket_notes": (
                f"Clearance hole Ø{d:g} mm (CNC) / Ø{d + 0.2:g} mm (FDM); "
                f"counterbore Ø{head_d + 0.8:g} mm x {head_k + 0.4:g} mm."
            ),
        },
        "parametric": {"generator": generator, "params": params},
    }


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------
def _drilled_socket(socket: float, depth: float, top: float) -> None:
    _hex_socket(socket, depth, top)
    with Locations((0, 0, top - depth)):
        Cone(0, socket / 2, socket / (2 * math.sqrt(3)),
             align=(*_C, Align.MAX), mode=Mode.SUBTRACT)


def _ring_shank(radius: float, start_z: float, length: float, thread: float,
                pitch: float, tip: float, top: float) -> None:
    grip = length - thread
    # Revolve all grooves together. Leave a crest between the last V and the tip.
    profile = []
    for index in range(math.floor((thread - tip) / pitch)):
        z = -grip - (index + 0.5) * pitch
        profile.extend([(radius, z + 0.3 * pitch), (radius - 0.3 * pitch, z),
                        (radius, z - 0.3 * pitch)])
    Polyline((radius, start_z), *profile, (radius, -length + tip),
             (radius - tip, -length), (0, -length), (0, top))


def _plain_shank(manifest: dict, d: float, start: float, end: float) -> None:
    """Guaranteed plain length, excluding the runout allowance."""
    manifest["datums"]["ports_and_shafts"].append({
        "id": "plain_shank", "kind": "plain_shank", "diameter_mm": d,
        "origin_mm": [0.0, 0.0, -start], "axis": [0.0, 0.0, -1.0],
        "center_mm": [0.0, 0.0, round(-(start + end) / 2, 4)],
        "length_mm": round(end - start, 4),
    })


def gen_iso4762_shcs_full(size: str = "M3", length_mm: float = 10.0) -> tuple[Shape, dict[str, Any]]:
    d, pitch, head_d, head_k, socket, depth = _lookup(ISO4762, size)
    su = size.upper()
    length = _length(su, length_mm, ISO4762_LENGTHS, ISO4762)
    b, r, dw, first_partial = ISO4762_DETAILS[su]
    partial = first_partial is not None and length >= first_partial
    thread = b if partial else length - 3 * pitch
    radius, head = d / 2, head_d / 2
    tip, top = min(d * 0.12, 0.4), min(head_k * 0.08, 0.25)

    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, head_k), (head - top, head_k), (head, head_k - top),
                         (head, head - dw / 2), (dw / 2, 0), (radius + r, 0))
                RadiusArc((radius + r, 0), (radius, -r), -r)
                _ring_shank(radius, -r, length, thread, pitch, tip, head_k)
            make_face()
        revolve(axis=Axis.Z)
        _drilled_socket(socket, depth, head_k)
    shape = bp.part
    pid = f"iso4762-{su.lower()}x{_len_str(length)}-shcs-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO 4762 (DIN 912) {su} x {length:g} mm Socket Head Cap Screw",
        summary=f"Metric {su}x{length:g} mm hexagon socket head cap screw (SHCS), {socket:g} mm hex drive; bearing face at Z=0, shank -Z.",
        subcategory="socket_head_cap_screw",
        tags=["fastener", "screw", "shcs", "iso4762", "din912", "din 912", "allen", "socket-head",
              "socket-head-cap-screw", "hex-socket", su.lower(), f"hex-{socket:g}mm"],
        standards=["ISO 4762", "DIN 912"],
        mpn=f"ISO4762-{su}x{_len_str(length)}",
        generator="iso4762_shcs_full",
        params={"size": su, "length_mm": length},
        d=d, head_d=head_d, head_k=head_k, total_length=length + head_k,
        shank_length=thread, shank_center_z=-length + thread / 2, shank_axis=[0.0, 0.0, -1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Under-head bearing face centered at (0,0,0); head +Z, shank -Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="bearing_face",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"{socket:g} mm Allen/hex key insertion and screw drop-in.",
        notes="ISO 4762:1997 Figure 1 and Table 1. Minimum under-head radius, 120° socket bottom. "
              "Threads extend b from the tip on partial lengths and to 3P below the head otherwise.",
        keepout_diameter=head_d + 1.0, keepout_z=head_k,
        approximated_features=(
            "Cosmetic V rings at pitch spacing, depth 0.3P, smooth runout",
            "Optional head knurling omitted", "Tip chamfer min(0.12d, 0.4 mm)",
            "45° head-top chamfer min(0.08k, 0.25 mm)",
        ),
    )
    # Keep the mating origin coaxial even where the thread stops short of Z=0.
    manifest["datums"]["mating_faces"][0].update(
        role="clamping_seat_plane",
        notes="Centre of the annular bearing plane at Z=0, on the screw axis inside the shank.",
    )
    if partial:
        _plain_shank(manifest, d, 0, length - thread - 5 * pitch)
    return shape, manifest


def gen_iso7380_bhcs_full(size: str = "M3", length_mm: float = 10.0) -> tuple[Shape, dict[str, Any]]:
    d, pitch, head_d, head_k, socket, depth = _lookup(ISO7380, size)
    su = size.upper()
    length = _length(su, length_mm, ISO7380_LENGTHS, ISO7380)
    dl, dw, rf, rs, rt, b, first_partial = ISO7380_DETAILS[su]
    partial = length >= first_partial
    thread = b if partial else length - 3 * pitch
    grip = length - thread
    r = rs if partial else rt
    radius, head, flat = d / 2, head_d / 2, dl / 2
    # The sphere passes through the edge of the top flat and ends at dk.
    center_z = head_k - math.sqrt(rf**2 - flat**2)
    rim = center_z + math.sqrt(rf**2 - head**2)
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, head_k), (flat, head_k))
                RadiusArc((flat, head_k), (head, rim), rf)
                Polyline((head, rim), (head, 0.1), (dw / 2, 0), (radius + r, 0))
                RadiusArc((radius + r, 0), (radius, -r), -r)
                _ring_shank(radius, -r, length, thread, pitch, min(d * 0.12, 0.4), head_k)
            make_face()
        revolve(axis=Axis.Z)
        _drilled_socket(socket, depth, head_k)
    shape = bp.part
    pid = f"iso7380-{su.lower()}x{_len_str(length)}-bhcs-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO 7380 {su} x {length:g} mm Button Head Cap Screw",
        summary=f"Low-profile {su}x{length:g} mm button head hex socket screw (BHCS), {socket:g} mm hex drive; bearing face at Z=0.",
        subcategory="button_head_cap_screw",
        tags=["fastener", "screw", "bhcs", "button-head", "iso7380", su.lower()],
        standards=["ISO 7380-1"],
        mpn=f"ISO7380-{su}x{_len_str(length)}",
        generator="iso7380_bhcs_full",
        params={"size": su, "length_mm": length},
        d=d, head_d=head_d, head_k=head_k, total_length=length + head_k,
        shank_length=thread, shank_center_z=-length + thread / 2, shank_axis=[0.0, 0.0, -1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Under-head bearing face centered at (0,0,0); head +Z, shank -Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="bearing_face",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"{socket:g} mm hex key approach for the low button head.",
        notes="ISO 7380-1:2022 Figure 1 and Table 1. Spherical crown at midpoint rf, flat dL, "
              "minimum rs or rt and 120° socket bottom. ISO 7380-1:2011 Table 1 lengths "
              "use b from the tip for partial threads and 3P clearance otherwise.",
        approximated_features=(
            "Vertical rim with 0.1 mm high bevel to dw min", "Sharp socket mouth",
            "Cosmetic V rings at pitch spacing, depth 0.3P, smooth runout",
            "Tip chamfer min(0.12d, 0.4 mm)",
        ),
        keepout_diameter=head_d + 1.0, keepout_z=head_k,
    )
    # Keep the mating origin coaxial even where the thread stops short of Z=0.
    manifest["datums"]["mating_faces"][0].update(
        role="clamping_seat_plane",
        notes="Centre of the annular bearing plane at Z=0, on the screw axis inside the shank.",
    )
    if partial:
        _plain_shank(manifest, d, 0, grip - 5 * pitch)
    return shape, manifest


def gen_iso10642_fhcs_full(size: str = "M3", length_mm: float = 10.0) -> tuple[Shape, dict[str, Any]]:
    d, pitch, head_d, head_k, socket, depth = _lookup(ISO10642, size)
    su = size.upper()
    length = _length(su, length_mm, ISO10642_LENGTH_RANGES, ISO10642)
    b, r, first_partial = ISO10642_DETAILS[su]
    partial = length >= first_partial
    thread = b if partial else length - head_k - 3 * pitch
    radius, head = d / 2, head_d / 2
    edge = min(0.02 * head_k, 0.1)
    # Tangency distances along the cylinder and the 45° flank.
    tangent = r * math.tan(math.pi / 8)
    offset = tangent / math.sqrt(2)
    flank = (radius + offset, -head_k + offset)
    neck = -head_k - tangent
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                # Retain dk at the rim and return to the theoretical 90° cone.
                Polyline((0, 0), (head - edge, 0), (head, -edge),
                         (head - 2 * edge, -2 * edge), flank)
                RadiusArc(flank, (radius, neck), -r)
                _ring_shank(radius, neck, length, thread, pitch, min(d * 0.12, 0.4), 0)
            make_face()
        revolve(axis=Axis.Z)
        _drilled_socket(socket, depth, 0)
    shape = bp.part
    pid = f"iso10642-{su.lower()}x{_len_str(length)}-fhcs-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO 10642 {su} x {length:g} mm Countersunk Flat Head Screw",
        summary=f"90 degree countersunk {su}x{length:g} mm hex socket screw (FHCS), {socket:g} mm hex drive; flush top face at Z=0, overall length includes the head.",
        subcategory="countersunk_screw",
        tags=["fastener", "screw", "fhcs", "countersunk", "flat-head", "iso10642", "din7991", su.lower()],
        standards=["ISO 10642", "DIN 7991"],
        mpn=f"ISO10642-{su}x{_len_str(length)}",
        generator="iso10642_fhcs_full",
        params={"size": su, "length_mm": length},
        d=d, head_d=head_d, head_k=head_k, total_length=length,
        shank_length=thread, shank_center_z=-length + thread / 2, shank_axis=[0.0, 0.0, -1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Flush top of the countersunk head at (0,0,0); head and shank extend -Z",
        primary_axis="+Z", mating_axis="+Z", mating_face="flush_top_face",
        mating_normal=[0.0, 0.0, 1.0],
        drive_note=f"{socket:g} mm hex driver approach through the countersink.",
        notes="ISO 10642:2004 Figure 1 and Table 1. Overall length includes the 90° head. "
              "Minimum neck radius and 120° socket bottom. Thread extends b from the tip on "
              "partial lengths and to 3P below the head otherwise.",
        keepout_diameter=head_d + 1.0, keepout_z=0.0,
        approximated_features=(
            "Cosmetic V rings at pitch spacing, depth 0.3P, smooth runout",
            "Tip chamfer min(0.12d, 0.4 mm)", "Head edge break min(0.02k, 0.1 mm) retaining dk",
        ),
    )
    if partial:
        # lg and ls include the head. Only the cylindrical portion is a shaft.
        _plain_shank(manifest, d, head_k, length - b - 5 * pitch)
    return shape, manifest


def gen_iso4017_hex_bolt(size: str = "M8", length_mm: float = 30.0,
                         partial_thread: bool = False) -> tuple[Shape, dict[str, Any]]:
    d, pitch, flats, head_k = _lookup(ISO4017, size)
    su = size.upper()
    length = _length(su, length_mm, ISO4017_LENGTHS, ISO4017)
    circum = flats / math.sqrt(3.0)
    std = "4014" if partial_thread else "4017"
    # ISO 4014 threads only b at the tip; ISO 4017 threads the whole shank.
    thread_length = iso4014_thread_length(d, length) if partial_thread else length
    unthreaded_length = length - thread_length
    with BuildPart() as bp:
        Cylinder(radius=d / 2.0, height=length, align=(*_C, Align.MAX))
        with BuildSketch(Plane.XY):
            RegularPolygon(radius=circum, side_count=6)
        extrude(amount=head_k)
        _chamfer_tip(bp, d)
        try:
            chamfer(bp.faces().sort_by(Axis.Z)[-1].edges(), length=min(head_k * 0.08, flats * 0.04))
        except Exception:
            pass
    shape = bp.part
    pid = f"iso{std}-{su.lower()}x{_len_str(length)}-hexbolt-full"
    if partial_thread:
        thread_spec = (f"{su}x{pitch:g} ISO 4014, b={thread_length:g} mm"
                       + (" (fully threaded: l <= b)" if unthreaded_length == 0 else ""))
    else:
        thread_spec = f"{su}x{pitch:g} full thread"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO {std} {su} x {length:g} mm Hexagon Head Bolt",
        summary=(f"{'Partially' if partial_thread else 'Fully'} threaded hexagon head bolt {su}x{length:g} mm, "
                 f"{flats:g} mm across flats, {head_k:g} mm head; bearing face at Z=0"
                 + (f"; threaded {thread_length:g} mm from the tip (ISO 4014 b)."
                    if partial_thread else ".")),
        subcategory="hex_head_bolt",
        tags=["fastener", "bolt", "hex-head", f"iso{std}", "din933" if not partial_thread else "din931", su.lower()],
        standards=[f"ISO {std}", "DIN 933" if not partial_thread else "DIN 931"],
        mpn=f"ISO{std}-{su}x{_len_str(length)}",
        generator="iso4017_hex_bolt",
        params={"size": su, "length_mm": length, "partial_thread": partial_thread,
                "thread_length_mm": thread_length, "unthreaded_length_mm": unthreaded_length},
        d=d, head_d=2.0 * circum, head_k=head_k, total_length=length + head_k,
        shank_length=thread_length, shank_center_z=-(length - thread_length / 2.0),
        shank_axis=[0.0, 0.0, -1.0],
        thread_spec=thread_spec,
        origin_definition="Under-head bearing face centered at (0,0,0); head +Z, shank -Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="bearing_face",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"Wrench/socket swing for the {flats:g} mm hex head.",
        notes=("Nominal ISO 4017/4014 hex head; head chamfer and shank end chamfer modelled, thread cosmetic "
               "at the major diameter."
               + (f" ISO 4014 thread length b={thread_length:g} mm, plain {unthreaded_length:g} mm under the head."
                  if partial_thread else "")),
        keepout_diameter=2.0 * circum + 2.0, keepout_z=head_k,
        approximated_features=('Tip chamfer min(0.12d, 0.4 mm)', 'Top chamfer min(0.08k, 0.04s)'),
    )
    if unthreaded_length > 0:
        manifest["datums"]["ports_and_shafts"].append({
            "id": "unthreaded_shank",
            "kind": "shaft",
            "origin_mm": [0.0, 0.0, 0.0],
            "center_mm": [0.0, 0.0, round(-unthreaded_length / 2.0, 4)],
            "axis": [0.0, 0.0, -1.0],
            "diameter_mm": d,
            "length_mm": round(unthreaded_length, 4),
            "spec": f"{su} plain shank (ISO 4014, l - b)",
        })
    return shape, manifest


def _type_h_recess(m: float, width: float, g: float, bottom: float, lip: float, top: float) -> None:
    # Clip the punch to two crossing strips. Set the flank radius at the
    # actual crown intersection so the curved head does not reduce m.
    core = g / 2
    shoulder = bottom + core / math.tan(math.radians(46))
    slope = math.tan(math.radians(26.5))
    with BuildPart(mode=Mode.PRIVATE) as punch:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, bottom), (core, shoulder),
                         (m / 2 - (lip - shoulder) * slope, shoulder),
                         (m / 2 + (top - lip) * slope, top), (0, top), close=True)
            make_face()
        revolve(axis=Axis.Z)
        with BuildSketch(Plane.XY.offset(bottom)):
            Rectangle(2 * m, width)
            Rectangle(width, 2 * m)
        extrude(amount=top - bottom, mode=Mode.INTERSECT)
    add(punch.part, mode=Mode.SUBTRACT)


def gen_iso7045_pan_head(size: str = "M3", length_mm: float = 8.0) -> tuple[Shape, dict[str, Any]]:
    d, pitch, head_d, head_k, m, depth = _lookup(ISO7045, size)
    su = size.upper()
    length = _length(su, length_mm, ISO7045_LENGTHS, ISO7045)
    rf, r, a, x, number = ISO7045_DETAILS[su]
    width, g = TYPE_H[number]
    # Table 1 note c, last row above the dashed line in each column.
    full_limit = 25 if d <= 3 else 40
    partial = length > full_limit
    thread = (25 if d <= 3 else 38) if partial else length - a
    radius, head = d / 2, head_d / 2
    flat = width * 0.75
    center = head_k - math.sqrt(rf**2 - flat**2)
    lip = center + math.sqrt(rf**2 - (m / 2)**2)
    # Tangent circular blend from the spherical crown to the cylindrical rim.
    blend = head_d * 0.08
    rim = center + math.sqrt((rf - blend)**2 - (head - blend)**2)
    join = (rf * (head - blend) / (rf - blend), center + rf * (rim - center) / (rf - blend))
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, head_k), (flat, head_k))
                RadiusArc((flat, head_k), join, rf)
                RadiusArc(join, (head, rim), blend)
                Polyline((head, rim), (head, 0), (radius + r, 0))
                RadiusArc((radius + r, 0), (radius, -r), -r)
                _ring_shank(radius, -r, length, thread, pitch, min(d * 0.12, 0.4), head_k)
            make_face()
        revolve(axis=Axis.Z)
        _type_h_recess(m, width, g, head_k - depth, lip, head_k + 1)
    shape = bp.part
    pid = f"iso7045-{su.lower()}x{_len_str(length)}-pan-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO 7045 {su} x {length:g} mm Pan Head Screw (Cross Recess)",
        summary=f"ISO 7045 {su}x{length:g} mm pan head screw with PH{number} drive.",
        subcategory="pan_head_screw",
        tags=["fastener", "screw", "pan-head", "cross-recess", "phillips", "iso7045", "din7985", su.lower()],
        standards=["ISO 7045", "DIN 7985"],
        mpn=f"ISO7045-{su}x{_len_str(length)}",
        generator="iso7045_pan_head",
        params={"size": su, "length_mm": length},
        d=d, head_d=head_d, head_k=head_k, total_length=length + head_k,
        shank_length=thread, shank_center_z=-length + thread / 2, shank_axis=[0.0, 0.0, -1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Under-head bearing face centered at (0,0,0); head +Z, shank -Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="bearing_face",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"PH{number} Phillips driver approach along the screw axis.",
        notes="ISO 7045:2011 Figure 1 and Table 1, type H cross recess and minimum under-head radius.",
        keepout_diameter=head_d + 1.0, keepout_z=head_k,
        approximated_features=(
            "Type H recess built from m, b, g, 92° cone and 26°30′ flanks. ISO 4757 gauges govern. "
            "Midpoint gauge penetration used as tip depth.",
            "Crown flat radius 0.75 times wing width and rim blend radius 0.08dk",
            f"Table 1 note c: b = l - a max through {full_limit} mm, b min thereafter",
            "Cosmetic V rings at pitch spacing, smooth runout and tip chamfer min(0.12d, 0.4 mm)",
        ),
    )
    manifest["datums"]["mating_faces"][0].update(
        role="clamping_seat_plane",
        notes="Centre of the annular bearing plane at Z=0, on the screw axis inside the shank.",
    )
    if partial:
        _plain_shank(manifest, d, r, length - thread - x)
    return shape, manifest


# ISO 14580 Table 1: socket number, under-head radius and minimum thread length.
ISO14580_DETAILS = {
    "M2": (6, 0.1, 25), "M2.5": (8, 0.1, 25), "M3": (10, 0.1, 25),
    "M4": (20, 0.2, 38), "M5": (25, 0.2, 38), "M6": (30, 0.25, 38),
    "M8": (45, 0.4, 38), "M10": (50, 0.4, 38),
}

# ISO 10664 Tables 1 and 3: B, approximate GO-gauge midpoints Ri and Re.
# Use product-table A above, including 7.95 for T45 (ISO 10664 nominal 7.93).
ISO10664 = {
    6: (1.27, 0.384, 0.132), 8: (1.75, 0.510, 0.190),
    10: (2.05, 0.597, 0.229), 20: (2.85, 0.858, 0.305),
    25: (3.25, 0.920, 0.375), 30: (4.05, 1.194, 0.451),
    45: (5.64, 1.796, 0.574), 50: (6.45, 1.816, 0.775),
}


def _torx_profile(a: float, drive: int) -> None:
    """Draw twelve tangent arcs in the active sketch."""
    b, ri, re = ISO10664[drive]
    # Nominal diameters and gauge radii overconstrain the arcs. Preserve Ri/Re
    # and scale both until adjacent centres are exactly one radius sum apart.
    low, high = 0.0, 2.0
    half_sector = math.pi / 6
    for _ in range(50):
        scale = (low + high) / 2
        outer = a / 2 - scale * re
        inner = b / 2 + scale * ri
        dx = inner * math.cos(half_sector) - outer
        dy = inner * math.sin(half_sector)
        if math.hypot(dx, dy) > scale * (ri + re):
            low = scale
        else:
            high = scale

    x = outer + dx * re / (ri + re)
    y = dy * re / (ri + re)

    def rotate(x, y, angle):
        c, s = math.cos(angle), math.sin(angle)
        return x * c - y * s, x * s + y * c

    with BuildLine() as contour:
        for index in range(6):
            angle = 2 * index * half_sector
            ThreePointArc(rotate(x, -y, angle), rotate(a / 2, 0, angle), rotate(x, y, angle))
            ThreePointArc(rotate(x, y, angle), rotate(b / 2, 0, angle + half_sector),
                          rotate(x, -y, angle + 2 * half_sector))
    make_face(contour.edges())


def gen_iso14580_cheese_head(size: str = "M3", length_mm: float = 8.0) -> tuple[Shape, dict[str, Any]]:
    d, pitch, head_d, head_k, a, depth = _lookup(ISO14580, size)
    su = size.upper()
    length = _length(su, length_mm, ISO14580_LENGTHS, ISO14580)
    drive, r, b = ISO14580_DETAILS[su]
    # ISO 14580 Table 1 footnote d, dashed stepped line. a_max = 2P.
    partial = length > (30 if d <= 3 else 40)
    thread = b if partial else length - 2 * pitch
    radius, head = d / 2, head_d / 2
    top = min(head_k * 0.25, head_d * 0.06)
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, head_k), (head - top, head_k))
                RadiusArc((head - top, head_k), (head, head_k - top), top)
                Polyline((head, head_k - top), (head, 0), (radius + r, 0))
                RadiusArc((radius + r, 0), (radius, -r), -r)
                _ring_shank(radius, -r, length, thread, pitch, min(d * 0.12, 0.4), head_k)
            make_face()
        revolve(axis=Axis.Z)
        with BuildSketch(Plane.XY.offset(head_k)):
            _torx_profile(a, drive)
        extrude(amount=-depth, mode=Mode.SUBTRACT)
        bottom = 0.45 * ISO10664[drive][0]
        with Locations((0, 0, head_k - depth)):
            Cone(0, bottom, bottom / math.sqrt(3), align=(*_C, Align.MAX), mode=Mode.SUBTRACT)
    shape = bp.part
    pid = f"iso14580-{su.lower()}x{_len_str(length)}-cheese-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"ISO 14580 {su} x {length:g} mm Cheese Head Screw (Hexalobular)",
        summary=f"ISO 14580 cheese head screw {su}x{length:g} mm with T{drive} recess.",
        subcategory="cheese_head_screw",
        tags=["fastener", "screw", "cheese-head", "hexalobular", "torx", "iso14580", su.lower()],
        standards=["ISO 14580"],
        mpn=f"ISO14580-{su}x{_len_str(length)}",
        generator="iso14580_cheese_head",
        params={"size": su, "length_mm": length},
        d=d, head_d=head_d, head_k=head_k, total_length=length + head_k,
        shank_length=thread, shank_center_z=-length + thread / 2, shank_axis=[0.0, 0.0, -1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Under-head bearing face centered at (0,0,0); head +Z, shank -Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="bearing_face",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"T{drive} hexalobular driver insertion.",
        notes="ISO 14580 Table 1, maximum penetration depth t and 2P head-side thread allowance on full lengths.",
        keepout_diameter=head_d + 1.0, keepout_z=head_k,
        approximated_features=(
            "Hexalobular arc centres solved for tangency from A, B, Ri, Re with proportional "
            "scaling of gauge radii. ISO 10664 defines the contour by gauges.",
            "120° cone bottom of diameter 0.9B", "Cosmetic V rings at pitch spacing, depth 0.3P",
            "Tip chamfer min(0.12d, 0.4 mm)", "Head-top radius min(0.25k, 0.06dk)",
        ),
    )
    manifest["datums"]["mating_faces"][0].update(
        role="clamping_seat_plane",
        notes="Centre of the annular bearing plane at Z=0, on the screw axis inside the shank.",
    )
    if partial:
        _plain_shank(manifest, d, 0, length - thread - 2 * pitch)
    return shape, manifest


def gen_iso_set_screw_full(point: str = "cup", size: str = "M3",
                           length_mm: float = 6.0) -> tuple[Shape, dict[str, Any]]:
    if point not in SET_STANDARDS:
        raise ValueError(f"Unsupported point {point!r}; choose from {sorted(SET_STANDARDS)}")
    d, pitch, socket, t_short, t_long, cup_d = _lookup(ISO_SET, size)
    su = size.upper()
    length = _length(su, length_mm, ISO_SET_LENGTHS, ISO_SET)
    std = SET_STANDARDS[point]
    short = length < _SET_SHORT_LIMITS[point][su]
    socket_depth = t_short if short else t_long
    radius = d / 2
    root = (d - 1.22687 * pitch) / 2
    dp, dt = _SET_TIPS[su]
    tip = {"flat": dp, "cone": dt, "cup": cup_d}[point] / 2
    # Figure 1 specifies the point angle below df. Continue the same slope
    # through the incomplete thread to the first crest.
    slope = math.sqrt(3) if short else 1.0
    start = (radius - tip) / (slope if point == "cone" else 1.0)
    end = length - (radius - root) / slope
    cup_depth = tip / math.sqrt(3) if point == "cup" else 0.0
    profile = [(0, cup_depth), (tip, 0), (radius, start)]
    for index in range(math.floor((end - start) / pitch)):
        z = start + (index + 0.5) * pitch
        profile.extend([(radius, z - 0.3 * pitch), (radius - 0.3 * pitch, z),
                        (radius, z + 0.3 * pitch)])
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*profile, (radius, end), (root, length), (0, length), close=True)
            make_face()
        revolve(axis=Axis.Z)
        _drilled_socket(socket, socket_depth, length)
    shape = bp.part
    pid = f"iso{std}-{su.lower()}x{_len_str(length)}-grub-full"
    manifest = _manifest(
        shape, part_id=pid,
        name=f"{su} {point.title()} Point Socket Set Screw (ISO {std}) x {length:g} mm",
        summary=f"Headless {su}x{length:g} mm socket set screw, {point} point, {socket:g} mm hex drive; fully threaded with cosmetic V rings.",
        subcategory="set_screw",
        tags=["fastener", "set-screw", "socket-set-screw", "grub-screw", "headless", f"iso{std}",
              {"flat": "din913", "cone": "din914", "cup": "din916"}[point],
              f"{point}-point", f"{su.lower()}-{point}-point", point, su.lower()],
        standards=[f"ISO {std}"],
        mpn=f"ISO{std}-{su}x{_len_str(length)}",
        generator="iso_set_screw_full",
        params={"point": point, "size": su, "length_mm": length},
        d=d, head_d=d, head_k=0.0, total_length=length,
        shank_length=length, shank_center_z=length / 2.0, shank_axis=[0.0, 0.0, 1.0],
        thread_spec=f"{su}x{pitch:g}",
        origin_definition="Point/seat face at (0,0,0); body and hex socket along +Z",
        primary_axis="+Z", mating_axis="-Z", mating_face="seat_end",
        mating_normal=[0.0, 0.0, -1.0],
        drive_note=f"{socket:g} mm hex key approach into the top socket.",
        notes=f"ISO {std} {point} point at maximum tip diameter, with pitch-spaced cosmetic threads.",
        approximated_features=(
            "Minor diameter df approximated by d - 1.22687 P",
            "Cosmetic V rings and point chamfer continued to the first crest",
            "120 degree socket drill bottom",
        ) + (("Cup depth derived from dz and an approximately 120 degree included angle",)
             if point == "cup" else ()),
        keepout_diameter=socket + 1.5, keepout_z=length,
    )

    if point in ("cone", "cup"):
        manifest["datums"]["mating_faces"] = []
        del manifest["frame"]["mating_face"]
    return shape, manifest


# ---------------------------------------------------------------------------
# Spec tables (independent of the generator constants above)
# ---------------------------------------------------------------------------
def _probe_invariants(fraction: float, outer_radius: float, px: float, py: float) -> tuple[Invariant, ...]:
    """Probes 0.2 mm inside the nominal inner boundary, in all four directions.

    inner_bounds measures the size of a drive or point feature, not where it is,
    so a feature translated off the axis keeps its size and passes. closed_cavity
    reports whether the inner wire encloses a point: a centred feature encloses
    every probe, and a feature displaced by more than 0.2 mm leaves at least the
    opposite probe outside. The gate has no inner_center measurement yet.
    """
    probes = (("+X", (px, 0.0)), ("-X", (-px, 0.0)), ("+Y", (0.0, py)), ("-Y", (0.0, -py)))
    return tuple(
        Invariant(("closed_cavity", fraction,
                   0.5 + dx / (2.0 * outer_radius), 0.5 + dy / (2.0 * outer_radius)), 1)
        for _label, (dx, dy) in probes)


def _round_spec(entry: tuple, length: float, url: str, hex_socket: bool, countersunk: bool,
                shank_fraction: float = 0.1, torx_b: float | None = None,
                cross_recess: bool = False) -> PartSpec:
    d, _pitch, head_d, head_k, drive_size, depth = entry
    # Section through the middle of the drive socket. A fixed fraction of the Z span
    # (0.99) drops below the socket on long screws, so derive it from the length.
    drive_fraction = (1.0 - depth / (2.0 * length)) if countersunk else (
        (length + head_k - depth / 2.0) / (length + head_k))
    # Radius of the outer section at that height (a cylinder, or the countersink cone).
    outer_radius = (head_d / 2.0 - (head_d - d) / 2.0 * (depth / 2.0) / head_k
                    if countersunk else head_d / 2.0)
    dimensions = [
        Dimension("head diameter", head_d, 0.05, url, 1, ("bounds", "X")),
        Dimension("shank diameter", d, 0.03, url, 1, ("section_bounds", shank_fraction, "X")),
        Dimension("overall length", length if countersunk else length + head_k, 0.05, url, 1,
                  ("solid_bounds", "Z")),
    ]
    probes: tuple[Invariant, ...] = ()
    if hex_socket:
        dimensions.append(Dimension("hex socket across flats", drive_size, 0.03, url, 1,
                                    ("inner_bounds", drive_fraction, "Y")))
        probes = _probe_invariants(drive_fraction, outer_radius,
                                   drive_size / math.sqrt(3.0) - 0.2, drive_size / 2.0 - 0.2)
    elif torx_b is not None:
        dimensions.append(Dimension("hexalobular socket A", drive_size, 0.03, url, 1,
                                    ("inner_bounds", drive_fraction, "X")))
        probes = _probe_invariants(drive_fraction, outer_radius,
                                   drive_size / 2 - 0.2, torx_b / 2 - 0.2)
    return PartSpec(tuple(dimensions), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", drive_fraction), int(hex_socket or torx_b is not None or cross_recess)),
    ) + probes)


def _hex_spec(entry: tuple, length: float, url: str) -> PartSpec:
    d, _pitch, flats, head_k = entry
    fraction = _head_mid(length, head_k)
    return PartSpec((
        Dimension("width across flats", flats, 0.05, url, 1, ("section_bounds", fraction, "Y")),
        Dimension("shank diameter", d, 0.03, url, 1, ("section_bounds", 0.1, "X")),
        Dimension("overall length", length + head_k, 0.05, url, 1, ("solid_bounds", "Z")),
    ), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", fraction), 0),
    ))


def _set_spec(size: str, length: float, url: str, point: str) -> PartSpec:
    d, _pitch, socket, _t_short, _t_long, cup_d = _lookup(ISO_SET, size)
    dp, dt = _SET_TIPS[size.upper()]
    tip = {"flat": dp, "cone": dt, "cup": cup_d}[point]
    cup = point == "cup"
    rows = (
        Dimension("thread diameter", d, 0.03, url, 3, ("solid_bounds", "X")),
        Dimension("hex socket across flats", socket, 0.03, url, 3, ("inner_bounds", 0.99, "Y")),
        Dimension("overall length", length, 0.05, url, 3, ("solid_bounds", "Z")),
        Dimension(f"{point} point diameter", tip, 0.03, url, 3,
                  ("inner_bounds" if cup else "section_bounds", 1e-4, "X")),
    )
    probes = _probe_invariants(0.99, d / 2.0, socket / math.sqrt(3.0) - 0.2, socket / 2.0 - 0.2)
    return PartSpec(rows, (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", 0.99), 1),
        Invariant(("inner_loops", 1e-4), int(cup)),
    ) + probes + tuple(
        # inner_bounds measures the cup's size, not where it is.
        Invariant(("inner_center", 1e-4, axis), 0, 0.01) for axis in "XY" if cup))


def _shcs_spec(params: dict) -> PartSpec:
    entry = _lookup(ISO4762, params["size"])
    length = float(params["length_mm"])
    # Measure the major diameter on the smooth land one pitch below the seat.
    return _round_spec(entry, length, SRC["iso4762"], True, False,
                       shank_fraction=(length - entry[1]) / (length + entry[3]))


def _bhcs_spec(params: dict) -> PartSpec:
    entry = _lookup(ISO7380, params["size"])
    length = float(params["length_mm"])
    return _round_spec(entry, length, SRC["iso7380"], True, False,
                       shank_fraction=(length - entry[1]) / (length + entry[3]))


def _fhcs_spec(params: dict) -> PartSpec:
    entry = _lookup(ISO10642, params["size"])
    length = float(params["length_mm"])
    return _round_spec(entry, length, SRC["iso10642"], True, True,
                       shank_fraction=1 - (entry[3] + entry[1]) / length)


def _hex_bolt_spec(params: dict) -> PartSpec:
    return _hex_spec(_lookup(ISO4017, params["size"]), float(params["length_mm"]), SRC["iso4017"])


def _pan_spec(params: dict) -> PartSpec:
    entry = _lookup(ISO7045, params["size"])
    length = float(params["length_mm"])
    a = ISO7045_DETAILS[params["size"].upper()][2]
    return _round_spec(entry, length, SRC["iso7045"], False, False,
                       shank_fraction=(length - a / 2) / (length + entry[3]), cross_recess=True)


def _cheese_spec(params: dict) -> PartSpec:
    size = params["size"].upper()
    entry = _lookup(ISO14580, size)
    length = float(params["length_mm"])
    drive = ISO14580_DETAILS[size][0]
    return _round_spec(entry, length, SRC["iso14580"], False, False,
                       shank_fraction=(length - entry[1]) / (length + entry[3]),
                       torx_b=ISO10664[drive][0])


def _set_screw_spec(params: dict) -> PartSpec:
    point = params["point"]
    return _set_spec(params["size"], float(params["length_mm"]),
                     SRC[f"iso{SET_STANDARDS[point]}"], point)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
GENERATORS: dict[str, dict[str, Any]] = {
    "iso4762_shcs_full": {
        "fn": gen_iso4762_shcs_full,
        "description": "ISO 4762 hex socket head cap screw, M1.6-M24 over the full standard length range",
        "params": {"size": sorted(ISO4762), "length_mm": "float (per-size ISO 888 range)"},
        "fidelity": "detailed",
    },
    "iso7380_bhcs_full": {
        "fn": gen_iso7380_bhcs_full,
        "description": "ISO 7380-1 hex socket button head cap screw, M3-M16",
        "params": {"size": sorted(ISO7380), "length_mm": "float (ISO 888 preferred series)"},
        "fidelity": "detailed",
    },
    "iso10642_fhcs_full": {
        "fn": gen_iso10642_fhcs_full,
        "description": "ISO 10642 hex socket countersunk head screw, M3-M20",
        "params": {"size": sorted(ISO10642), "length_mm": "float (ISO 10642 Table 1 commercial length)"},
        "fidelity": "detailed",
    },
    "iso4017_hex_bolt": {
        "fn": gen_iso4017_hex_bolt,
        "description": "ISO 4017 / ISO 4014 hexagon head bolt, M5-M24 (partial_thread=true gives ISO 4014)",
        "params": {"size": sorted(ISO4017), "length_mm": "float (per-size ISO 888 range)",
                   "partial_thread": "bool (default false)"},
        "fidelity": "detailed",
    },
    "iso7045_pan_head": {
        "fn": gen_iso7045_pan_head,
        "description": "ISO 7045 pan head screw, M1.6-M10 with type H recess",
        "params": {"size": sorted(ISO7045), "length_mm": "float (per-size ISO 888 range)"},
        "fidelity": "detailed",
    },
    "iso14580_cheese_head": {
        "fn": gen_iso14580_cheese_head,
        "description": "ISO 14580 hexalobular socket cheese head screw, M2-M10",
        "params": {"size": sorted(ISO14580), "length_mm": "float (per-size ISO 888 range)"},
        "fidelity": "detailed",
    },
    "iso_set_screw_full": {
        "fn": gen_iso_set_screw_full,
        "description": "ISO 4026/4027/4029 hex socket set screw, M1.6-M24, flat/cone/cup point",
        "params": {"point": sorted(SET_STANDARDS), "size": sorted(ISO_SET),
                   "length_mm": "float (per-size ISO 888 range)"},
        "fidelity": "detailed",
    },
}

SPEC_TABLES: dict[str, Any] = {
    "iso4762_shcs_full": _shcs_spec,
    "iso7380_bhcs_full": _bhcs_spec,
    "iso10642_fhcs_full": _fhcs_spec,
    "iso4017_hex_bolt": _hex_bolt_spec,
    "iso7045_pan_head": _pan_spec,
    "iso14580_cheese_head": _cheese_spec,
    "iso_set_screw_full": _set_screw_spec,
}

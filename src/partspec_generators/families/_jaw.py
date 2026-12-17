"""Lovejoy Style 1 L hubs and solid-center NBR spider clearance envelopes."""
import math
from typing import NamedTuple

from build123d import Compound, Face, Pos, Solid, Wire

from ..dimensions import CitationDerivation, Dimension, Invariant, PartSpec
from ..generators_extended import _cc0_license
from ..metadata import utc_now_iso

CATALOG = "https://www.lovejoy-inc.com/wp-content/uploads/2025/12/jaw-couplings.pdf"


class Row(NamedTuple):
    # JW-25 L Type, C Type Dimensional Data (inches except metric bore columns)
    od: float
    oal: float
    ltb: float
    gap: float
    sl: float
    minimum: int
    maximum: int
    # JW-24 Elastomers In Compression (Spiders), A and W in inches
    spider_od: float
    width: float


ROWS = {
    "L035": Row(.63, .81, .27, .28, .13, 3, 9, .62, .28),
    "L050": Row(1.08, 1.71, .62, .48, .31, 6, 16, 1.07, .42),
    "L070": Row(1.36, 1.98, .75, .48, .38, 6, 19, 1.38, .42),
    "L075": Row(1.75, 2.13, .82, .50, .31, 6, 22, 1.75, .44),
    "L090": Row(2.11, 2.15, .82, .52, .44, 6, 25, 2.12, .44),
    "L095": Row(2.11, 2.51, 1.00, .52, .44, 12, 29, 2.12, .44),
    "L099": Row(2.54, 2.84, 1.06, .71, .44, 12, 30, 2.54, .61),
    "L100": Row(2.54, 3.48, 1.38, .71, .44, 12, 35, 2.54, .61),
    "L110": Row(3.32, 4.22, 1.68, .88, .75, 16, 42, 3.31, .75),
    "L150": Row(3.75, 4.50, 1.75, 1.00, .75, 16, 48, 3.75, .88),
}


def bores(row, a, b):
    values = tuple(row.minimum if x is None else x for x in (a, b))
    for x in values:
        if type(x) not in (float, int) or not math.isfinite(x) or not row.minimum <= x <= row.maximum:
            raise ValueError(f"Each bore must be within {row.minimum}–{row.maximum} mm")
    return values


def gen_jaw_coupling(size="L070", bore_a_mm=None, bore_b_mm=None):
    if not isinstance(size, str) or size not in ROWS:
        raise ValueError(f"Unknown Lovejoy size {size!r}")
    row = ROWS[size]
    a, b = bores(row, bore_a_mm, bore_b_mm)
    od, length, hub, gap, sl = [x * 25.4 for x in row[:5]]
    diameter, width = row.spider_od * 25.4, row.width * 25.4
    # L035 nominal W exceeds the assembled space by .01 inch.
    width = min(width, length - 2 * hub)
    spider = Pos(Z=(length - width) / 2) * Solid.make_cylinder(diameter / 2, width)
    parts = [spider]
    faces, ports = [], []
    for side, bore, z, sign in (("a", a, 0, 1), ("b", b, length, -1)):
        section = Face(Wire.make_circle(od / 2), [Wire.make_circle(bore / 2)])
        parts.append(Pos(Z=z) * Solid.extrude(section, (0, 0, sign * hub)))
        faces.append({"id": f"end_{side}", "role": "end_face", "origin_mm": [0, 0, z],
                      "normal": [0, 0, -sign], "notes": f"Hub {side} outer face, JW-25 set-screw station SL={sl:g} mm inward"})
        faces.append({"id": f"bore_{side}_wall", "role": "shaft_bore",
                      "origin_mm": [bore / 2, 0, z + sign * hub / 2], "normal": [-1, 0, 0],
                      "notes": f"Tangent datum on bore {side}. Use the shaft port for concentric mating."})
        ports.append({"id": f"bore_{side}", "kind": "shaft_bore", "axis": [0, 0, sign],
                      "center_mm": [0, 0, z + sign * hub / 2], "diameter_mm": bore,
                      "length_mm": hub, "spec": "Plain hub bore", "end": "through"})
    return Compound(parts), {
        "part_id": f"jaw-coupling-{size.lower()}-{a:g}x{b:g}".replace(".", "p"),
        "name": f"Lovejoy {size} jaw coupling, {a:g} × {b:g} mm",
        "summary": "Two plain-bore hubs and solid-center NBR spider, clearance envelopes only.",
        "category": "motion", "subcategory": "shaft_coupler",
        "tags": ["jaw-coupling", "spider-coupling", "lovejoy", size.lower()],
        "standards": ["Lovejoy L Type dimensional data"],
        "supplier": {"name": "Lovejoy", "mpn": size, "sku": None, "tier": "open_standard",
                     "product_url": None, "datasheet_url": CATALOG, "unit_price_usd_est": None},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": "Lovejoy JW-24 and JW-25 (build123d)",
                       "geometry_fidelity": "envelope", "tolerance_mm": .01,
                       "notes": f"JW-25 G={gap:g} mm, OAL−2 LTB={length-2*hub:g} mm. "
                                f"SL={sl:g} mm from each outer face. Metric bores {row.minimum}–{row.maximum} mm.",
                       "approximated_features": ["Cylindrical envelopes omit jaws, spider lobes and recesses",
                                                 "No keyways, set screws or tapped holes"]
                       + (["L035 spider W clipped from 0.28 in to assembled gap 0.27 in"] if size == "L035" else [])},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Hub A outer face on shaft axis",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": None, "critical_protrusions": [
            {"name": "rotating_od", "dimension_mm": max(od, diameter),
             "nominal_mm": max(od, diameter), "notes": "Maximum hub or spider OD"}]},
        "datums": {"mating_faces": faces, "mounting_holes": [], "ports_and_shafts": ports},
        "keepout_zones": [],
        "parametric": {"generator": "jaw_coupling", "params": {"size": size, "bore_a_mm": a, "bore_b_mm": b}},
    }


def jaw_spec(params):
    row = ROWS[params["size"]]
    a, b = bores(row, params.get("bore_a_mm"), params.get("bore_b_mm"))
    length, hub = row.oal * 25.4, row.ltb * 25.4
    gap = length - 2 * hub
    derived = CitationDerivation(((length, 1), (hub, -2)), explanation="OAL minus two LTB lengths")
    dims = [
        Dimension("overall length", length, .001, CATALOG, 25, ("bounds", "Z")),
        Dimension("hub OD", row.od * 25.4, .001, CATALOG, 25, ("jaw_stack", "od")),
        Dimension("hub length", hub, .001, CATALOG, 25, ("jaw_stack", "length")),
        Dimension("assembled gap", gap, .001, CATALOG, 25, ("jaw_stack", "gap"), derived),
        Dimension("spider OD", row.spider_od * 25.4, .001, CATALOG, 24, ("jaw_stack", "diameter")),
    ]
    if row.width * 25.4 > gap:
        dims.append(Dimension("installed spider width", gap, .001, CATALOG, 25, ("jaw_stack", "width"), derived))
    else:
        dims.append(Dimension("spider width", row.width * 25.4, .001, CATALOG, 24, ("jaw_stack", "width")))
    return PartSpec(tuple(dims), (
        Invariant(("closed_solids",), 1), Invariant(("solid_count",), 3),
        Invariant(("jaw_stack", "a"), a, .001), Invariant(("jaw_stack", "b"), b, .001),
        Invariant(("jaw_stack", "alignment"), 0, .001),
    ))

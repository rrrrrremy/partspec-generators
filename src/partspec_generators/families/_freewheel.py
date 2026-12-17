"""Nominal installed one-way bearing envelopes, dimensions in mm."""
from build123d import Solid

from ..dimensions import Dimension, Invariant, PartSpec
from ..generators_extended import _cc0_license
from ..metadata import utc_now_iso

MIDLAND = "https://www.midlandbearings.com/wp-content/uploads/2024/10/HF-HFL-METRIC-CLUTCH-NEEDLE-BEARINGS.pdf"
STIEBER = "https://www.stieberclutch.com/-/media/Project/Altramotion/shared/files/Literature/brand/stieber-clutch/catalogs/mcc-p-7426-sc-en-a4-web.pdf?rev=5450ae9cefc648aabb2a5a9e79c2be7a"

# Midland HF/HFL Boundary Dimensions Fw, D, C (PDF p. 1)
# Stieber CSK (KK) d, D, L (printed p. 15, PDF p. 17)
ROWS = {
    "HF0406": (4, 8, 6),
    "HF0612": (6, 10, 12),
    "HF0812": (8, 12, 12),
    "HF1012": (10, 14, 12),
    "HF1216": (12, 18, 16),
    "HF1416": (14, 20, 16),
    "HF1616": (16, 22, 16),
    "HF1816": (18, 24, 16),
    "HF2016": (20, 26, 16),
    "HF2520": (25, 32, 20),
    "HF3020": (30, 37, 20),
    "HF3520": (35, 42, 20),
    "HFL0408": (4, 8, 8),
    "HFL0615": (6, 10, 15),
    "HFL0822": (8, 12, 22),
    "HFL1022": (10, 14, 22),
    "HFL1226": (12, 18, 26),
    "HFL1426": (14, 20, 26),
    "HFL1626": (16, 22, 26),
    "HFL1826": (18, 24, 26),
    "HFL2026": (20, 26, 26),
    "HFL2530": (25, 32, 30),
    "HFL3030": (30, 37, 30),
    "HFL3530": (35, 42, 30),
    "CSK8": (8, 22, 9),
    "CSK12": (12, 32, 10),
    "CSK15": (15, 35, 11),
    "CSK17": (17, 40, 12),
    "CSK20": (20, 47, 14),
    "CSK25": (25, 52, 15),
    "CSK30": (30, 62, 16),
    "CSK35": (35, 72, 17),
    "CSK40": (40, 80, 22),
}


def _catalog(size):
    if size.startswith("CSK"):
        return "Stieber", STIEBER, 15, "CSK (KK), d/D/L"
    return "Midland Bearings", MIDLAND, 1, "HF/HFL Boundary Dimensions, Fw/D/C"


def gen_one_way_bearing(size="HF0612"):
    if not isinstance(size, str) or size not in ROWS:
        raise ValueError("Expected a listed HF, HFL or plain CSK designation")
    d, od, width = ROWS[size]
    vendor, url, page, table = _catalog(size)
    body = Solid.make_cylinder(od / 2, width).cut(Solid.make_cylinder(d / 2, width))
    notes = ("Mounting convention: viewed from +Z toward the origin, the outer race turns "
             "freely ↺ (CCW) about +Z with the shaft fixed. Verify orientation before assembly. ")
    if size.startswith("CSK"):
        notes += "Stieber p. 14 specifies shaft n6 and rigid steel housing N6. "
        if size == "CSK8":
            notes += "The +Z face is the Z seal side (p. 15 footnote *)."
        omitted = "Balls, sprags, cage, springs and seals omitted"
    else:
        notes += "Fw is the shaft raceway diameter. Midland gives no fit tolerances."
        omitted = "Rollers, clamping ramps, springs and cage omitted"
    faces = [{"id": name, "role": "end_face", "origin_mm": [0, 0, z],
              "contact_mm": [(od + d) / 4, 0, z], "normal": [0, 0, sign]}
             for name, z, sign in (("bottom", 0, -1), ("top", width, 1))]
    ports = [{"id": name, "kind": kind, "axis": [0, 0, 1],
              "center_mm": [0, 0, width / 2], "diameter_mm": diameter, "length_mm": width}
             for name, kind, diameter in (("bore", "shaft_bore", d), ("housing_seat", "shaft", od))]
    return body, {
        "part_id": "one-way-bearing-" + size.lower(), "name": size + " one-way bearing",
        "summary": "Installed freewheel clearance envelope with nominal shaft and housing seats.",
        "category": "motion", "subcategory": "bearing",
        "tags": ["one-way-bearing", "freewheel", size.lower()], "standards": [],
        "supplier": {"name": vendor, "mpn": size, "sku": None, "tier": "open_standard",
                     "product_url": None, "datasheet_url": url, "unit_price_usd_est": None},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": f"{vendor} p. {page}, {table} (build123d)",
                       "geometry_fidelity": "envelope", "tolerance_mm": .01, "notes": notes,
                       "approximated_features": [omitted, "Single annulus without race detail or chamfers"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom face on shaft axis",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": None, "critical_protrusions": [
            {"name": "housing_seat", "dimension_mm": od, "nominal_mm": od, "notes": "D"}]},
        "datums": {"mating_faces": faces, "mounting_holes": [], "ports_and_shafts": ports,
                   "shaft_axis": {"origin_mm": [0, 0, 0], "axis": [0, 0, 1]},
                   "free_rotation": {"axis": [0, 0, 1], "direction": "CCW viewed from +Z",
                                     "moving": "outer race", "fixed": "shaft", "notes": notes},
                   "catalog": {"url": url, "page": page, "table": table}},
        "keepout_zones": [],
        "parametric": {"generator": "one_way_bearing", "params": {"size": size}},
    }


def freewheel_spec(params):
    size = params["size"]
    d, od, width = ROWS[size]
    _, url, page, _ = _catalog(size)
    return PartSpec((
        Dimension("housing OD", od, .001, url, page, ("freewheel_walls", "od")),
        Dimension("shaft diameter", d, .001, url, page, ("freewheel_walls", "bore")),
        Dimension("width", width, .001, url, page, ("bounds", "Z")),
    ), (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
        Invariant(("freewheel_walls", "alignment"), 0, .001)))

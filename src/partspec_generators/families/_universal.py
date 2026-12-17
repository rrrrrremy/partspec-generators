"""DIN 808 steel friction-bearing universal joints, plain H7 bores."""
from typing import NamedTuple

from build123d import Pos, Solid

from ..dimensions import Dimension, Invariant, PartSpec
from ..generators_extended import _cc0_license
from ..metadata import utc_now_iso

CATALOG = "https://www.elesa-ganter.com/siteassets/PDF/EN/DIN%20808.pdf"


class Row(NamedTuple):
    # PDF p. 2, DIN 808-ST-Friction Bearing, paired B rows EG and DG (mm).
    od: int       # d1
    bore: int     # d2 H7
    single: int   # l1
    double: int   # l2
    center: float  # l3
    spacing: int  # l4
    depth: int    # t, nominal shaft insertion


ROWS = {
    "16-B6": Row(16, 6, 34, 56, 17, 22, 8),
    "16-B8": Row(16, 8, 40, 62, 20, 22, 11),
    "16-B10": Row(16, 10, 52, 74, 26, 22, 14),
    "22-B10": Row(22, 10, 48, 74, 24, 26, 12),
    "22-B12": Row(22, 12, 62, 88, 31, 26, 18),
    "25-B12": Row(25, 12, 56, 86, 28, 30, 13),
    "25-B16": Row(25, 16, 74, 104, 37, 30, 21),
    "28-B14": Row(28, 14, 60, 96, 30, 36, 13),
    "32-B16": Row(32, 16, 68, 105, 34, 37, 16),
    "32-B20": Row(32, 20, 86, 124, 43, 38, 24),
    "36-B18": Row(36, 18, 74, 114, 37, 40, 17),
    "42-B20": Row(42, 20, 82, 128, 41, 46, 18),
    "42-B25": Row(42, 25, 108, 156, 54, 48, 31),
    "45-B22": Row(45, 22, 95, 145, 47.5, 50, 22),
    "50-B25": Row(50, 25, 108, 163, 54, 55, 26),
    "50-B30": Row(50, 30, 132, 188, 66, 56, 38),
    "58-B30": Row(58, 30, 122, 190, 61, 68, 29),
    "58-B32": Row(58, 32, 130, 198, 65, 68, 33),
    "70-B35": Row(70, 35, 140, 212, 70, 72, 35),
}


def gen_universal_joint(size="22-B10", form="E", bore_mm=None):
    if not isinstance(size, str) or size not in ROWS or form not in ("E", "D"):
        raise ValueError("Expected a DIN 808 B size and form E or D")
    row = ROWS[size]
    if bore_mm is not None and (type(bore_mm) not in (int, float) or bore_mm != row.bore):
        raise ValueError(f"{size} requires a {row.bore} mm H7 bore")
    length = row.single if form == "E" else row.double
    mpn = f"DIN 808-{size}-{length}-{form}G"
    body = Solid.make_cylinder(row.od / 2, length)
    tool = Solid.make_cylinder(row.bore / 2, row.depth)
    body = body.cut(tool, Pos(Z=length - row.depth) * tool)
    centers = [row.center]
    if form == "D":
        centers.append(row.center + row.spacing)
    faces, ports = [], []
    for side, z, sign in (("a", 0, 1), ("b", length, -1)):
        faces.append({"id": f"end_{side}", "role": "end_face", "origin_mm": [0, 0, z],
                      "contact_mm": [(row.od + row.bore) / 4, 0, z],
                      "normal": [0, 0, -sign]})
        ports.append({"id": f"bore_{side}", "kind": "shaft_bore", "axis": [0, 0, sign],
                      "center_mm": [0, 0, z + sign * row.depth / 2], "diameter_mm": row.bore,
                      "length_mm": row.depth, "spec": "H7 without keyway", "end": "blind"})
    return body, {
        "part_id": mpn.lower().replace(" ", "-"), "name": mpn + " universal joint",
        "summary": "Straight Cardan joint clearance envelope with plain H7 shaft seats.",
        "category": "motion", "subcategory": "shaft_coupler",
        "tags": ["universal-joint", "u-joint", "cardan", "din-808"],
        "standards": ["DIN 808"],
        "supplier": {"name": "Elesa+Ganter", "mpn": mpn, "sku": None, "tier": "open_standard",
                     "product_url": None, "datasheet_url": CATALOG, "unit_price_usd_est": None},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": "Elesa+Ganter DIN 808 p. 2, ST friction bearing (build123d)",
                       "geometry_fidelity": "envelope", "tolerance_mm": .01,
                       "notes": f"End to pivot l3 = {row.center:g} mm. Straight only. "
                                "Drawing p. 1 shows ±45° per end on the double joint.",
                       "approximated_features": ["Cylinder replaces yokes, cross, bearings and pins",
                                                 "Flat bore bottoms at nominal shaft insertion t (+1 mm)"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "End A on shaft axis",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": None, "critical_protrusions": [
            {"name": "rotating_od", "dimension_mm": row.od, "nominal_mm": row.od, "notes": "d1"}]},
        "datums": {"mating_faces": faces, "mounting_holes": [], "ports_and_shafts": ports,
                   "shaft_axis": {"origin_mm": [0, 0, 0], "axis": [0, 0, 1]},
                   "joint_centers_mm": [[0, 0, z] for z in centers]},
        "keepout_zones": [],
        "parametric": {"generator": "universal_joint",
                       "params": {"size": size, "form": form, "bore_mm": row.bore}},
    }


def joint_spec(params):
    row = ROWS[params["size"]]
    length = row.single if params["form"] == "E" else row.double
    return PartSpec((
        Dimension("hub OD", row.od, .001, CATALOG, 2, ("joint_cylinders", "od")),
        Dimension("overall length", length, .001, CATALOG, 2, ("bounds", "Z")),
        Dimension("H7 bores", row.bore, .001, CATALOG, 2, ("joint_cylinders", "bore")),
        Dimension("shaft insertion", row.depth, .001, CATALOG, 2, ("joint_cylinders", "depth")),
    ), (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
        Invariant(("joint_cylinders", "alignment"), 0, .001)))

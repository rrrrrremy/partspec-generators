"""ISO 14:1982 straight-sided splines with internal centering."""
import math

from build123d import Edge, Face, Solid, Wire

from ..dimensions import Dimension, Invariant, PartSpec
from ..generators_extended import _cc0_license
from ..metadata import utc_now_iso

URL = "https://cdn.standards.iteh.ai/samples/3596/397d603fe17540ec8f9ee476e7ddb30c/ISO-14-1982.pdf"
# Table 1, printed p. 1 (PDF p. 3): N, d, D light, D medium, B in mm.
ROWS = {}
for n, d, light, medium, b in (
    (6, 11, None, 14, 3), (6, 13, None, 16, 3.5), (6, 16, None, 20, 4),
    (6, 18, None, 22, 5), (6, 21, None, 25, 5), (6, 23, 26, 28, 6),
    (6, 26, 30, 32, 6), (6, 28, 32, 34, 7), (8, 32, 36, 38, 6),
    (8, 36, 40, 42, 7), (8, 42, 46, 48, 8), (8, 46, 50, 54, 9),
    (8, 52, 58, 60, 10), (8, 56, 62, 65, 10), (8, 62, 68, 72, 12),
    (10, 72, 78, 82, 12), (10, 82, 88, 92, 12), (10, 92, 98, 102, 14),
    (10, 102, 108, 112, 16), (10, 112, 120, 125, 18),
):
    for series, od in (("light", light), ("medium", medium)):
        if od:
            ROWS[f"{n}x{d}x{od}"] = (n, d, od, b, series)

MAX_LENGTH = 6000  # PartSpec modeling limit, not an ISO stock length.


def gen_spline_shaft(size="6x23x26", length_mm=100):
    if not isinstance(size, str) or size not in ROWS:
        raise ValueError("Expected an ISO 14 NxdxD designation such as 6x23x26")
    if isinstance(length_mm, bool) or not isinstance(length_mm, (float, int)) or not 0 < length_mm <= MAX_LENGTH:
        raise ValueError(f"Expected 0 < length_mm <= {MAX_LENGTH}")
    n, d, od, b, series = ROWS[size]
    pitch = math.tau / n
    root, tip = math.asin(b / d), math.asin(b / od)

    def point(diameter, angle):
        return (diameter / 2 * math.cos(angle), diameter / 2 * math.sin(angle), 0)

    edges, faces = [], []
    for name, z, sign in (("bottom", 0, -1), ("top", length_mm, 1)):
        faces.append({"id": name, "role": "end_face", "origin_mm": [0, 0, z],
                      "contact_mm": [0, 0, z], "normal": [0, 0, sign]})
    for i in range(n):
        a = i * pitch
        # Parallel sides at ±B/2 intersect the two circles at different angles.
        edges.extend([
            Edge.make_line(point(d, a - root), point(od, a - tip)),
            Edge.make_three_point_arc(point(od, a - tip), point(od, a), point(od, a + tip)),
            Edge.make_line(point(od, a + tip), point(d, a + root)),
            Edge.make_three_point_arc(point(d, a + root), point(d, a + pitch / 2),
                                      point(d, a + pitch - root)),
        ])
        for side, sign in (("left", 1), ("right", -1)):
            p, q = point(d, a + sign * root), point(od, a + sign * tip)
            center = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, length_mm / 2]
            faces.append({"id": f"tooth_{i}_{side}", "role": "spline_flank",
                          "origin_mm": center, "contact_mm": center,
                          "normal": [-sign * math.sin(a), sign * math.cos(a), 0]})
    body = Solid.extrude(Face(Wire(edges)), (0, 0, length_mm))
    notes = ("ISO 14:1982 Table 2 p. 2 (PDF p. 4) shaft fits (B/D/d): sliding d10/a11/f7, "
             "close sliding f9/a11/g7, fixed h10/a11/h7. Nominal geometry only. "
             "Custom cut length, not a catalog dimension.")
    return body, {
        "part_id": f"iso14-{size}-{length_mm}mm", "name": f"ISO 14 {size} {series} spline shaft",
        "summary": "Straight-sided splined shaft with internal centering, cut to length.",
        "category": "motion", "subcategory": "shaft",
        "tags": ["spline-shaft", "splined-shaft", series], "standards": ["ISO 14:1982"],
        "supplier": {"name": "ISO", "mpn": None, "sku": None, "tier": "open_standard",
                     "product_url": None, "datasheet_url": URL, "unit_price_usd_est": None},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": "ISO 14:1982 Table 1 p. 1 (build123d)",
                       "geometry_fidelity": "detailed", "tolerance_mm": .001, "notes": notes,
                       "approximated_features": ["Sharp roots without fillets or tool relief",
                                                 "Tooth edges and cut ends without chamfers"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom face on shaft axis",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": None, "critical_protrusions": [
            {"name": "major_diameter", "dimension_mm": od, "nominal_mm": od, "notes": "D"}]},
        "datums": {"mating_faces": faces, "mounting_holes": [],
                   "shaft_axis": {"origin_mm": [0, 0, 0], "axis": [0, 0, 1]},
                   "ports_and_shafts": [{"id": "major_diameter", "kind": "shaft", "axis": [0, 0, 1],
                                         "center_mm": [0, 0, length_mm / 2], "diameter_mm": od,
                                         "length_mm": length_mm}],
                   "catalog": {"url": URL, "page": 3, "printed_page": 1, "table": "Table 1", "series": series,
                               "N": n, "d": d, "D": od, "B": b, "notes": notes}},
        "keepout_zones": [],
        "parametric": {"generator": "spline_shaft", "params": {"size": size, "length_mm": length_mm}},
    }


def spline_spec(params):
    n, d, od, b, _ = ROWS[params["size"]]
    return PartSpec((
        Dimension("minor diameter", d, .001, URL, 3, ("spline", "minor")),
        Dimension("major diameter", od, .001, URL, 3, ("spline", "major")),
        Dimension("spline width", b, .001, URL, 3, ("spline", "width")),
    ), (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
        Invariant(("spline", "count"), n), Invariant(("bounds", "Z"), params["length_mm"], .001)))

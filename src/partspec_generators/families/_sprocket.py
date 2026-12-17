"""ISO 606:2004 simplex plate wheels, minimum gap form and minimum tip."""
import cmath
import math
from dataclasses import dataclass

from build123d import Edge, Face, Solid, Wire

from ..dimensions import Dimension, Invariant, PartSpec
from ..generators_extended import _cc0_license
from ..metadata import utc_now_iso

ISO = ("https://files.infocentre.io/files/docs_clients/"
       "126_2007356726_736622_606%20ISO%20Short-pitch%20transmission%20precision%20roller....pdf")
IWIS = "https://www.iwis.com/en-en/products-services/plate-wheel-08b-1-15-teeth~p6242"

# Table 1: p, d1 max, b1 min (mm). Annex C maps ANSI aliases to
# 04C, 06C (bush diameters), 08A, 10A and 12A.
CHAINS = {
    "05B": (8, 5, 3), "06B": (9.525, 6.35, 5.72), "08B": (12.7, 8.51, 7.75),
    "10B": (15.875, 10.16, 9.65), "12B": (19.05, 12.07, 11.68),
    "#25": (6.35, 3.30, 3.10), "#35": (9.525, 5.08, 4.68), "#40": (12.7, 7.92, 7.85),
    "#50": (15.875, 10.16, 9.40), "#60": (19.05, 11.91, 12.57),
}


@dataclass(frozen=True)
class Profile:
    pitch_d: float
    root: float
    tip: float
    width: float
    seat: float
    flank: float
    half_angle: float


def profile(chain, teeth):
    if not isinstance(chain, str) or chain not in CHAINS:
        raise ValueError(f"Unknown chain {chain!r}")
    if type(teeth) is not int or not 9 <= teeth <= 60:
        raise ValueError("teeth must be an integer from 9 to 60")
    p, roller, inner = CHAINS[chain]
    d = p / math.sin(math.pi / teeth)  # 5.3.2.1
    root = (d - roller) / 2  # 5.3.2.3
    return Profile(d, root, root + p * (1 - 1.6 / teeth) / 2,  # 5.5.2
                   inner * (0.93 if p <= 12.7 else 0.95),  # 5.6.2.1
                   0.505 * roller, 0.12 * roller * (teeth + 2),  # 5.4.2.2
                   math.radians(140 - 90 / teeth) / 2)


def outline(g, teeth):
    # Gap centred on +X. Seat and flank centres lie on the common normal.
    center = g.root + g.seat
    normal = cmath.rect(1, math.pi - g.half_angle)
    join = center + g.seat * normal
    flank = join + g.flank * normal
    # Intersect the flank circle with the outside circle.
    cosine = (abs(flank)**2 + g.tip**2 - g.flank**2) / (2 * abs(flank) * g.tip)
    end = cmath.rect(g.tip, cmath.phase(flank) - math.acos(cosine))
    bisector = join + end - 2 * flank
    mid = flank + g.flank * bisector / abs(bisector)
    step = 2 * math.pi / teeth
    arcs = [(end.conjugate(), mid.conjugate(), join.conjugate()),
            (join.conjugate(), g.root, join), (join, mid, end),
            (end, cmath.rect(g.tip, step / 2), end.conjugate() * cmath.rect(1, step))]
    edges = []
    for i in range(teeth):
        rotation = cmath.rect(1, i * step)
        for arc in arcs:
            points = [point * rotation for point in arc]
            edges.append(Edge.make_three_point_arc(*[(p.real, p.imag) for p in points]))
    return Wire(edges)


def gen_sprocket(chain: str = "08B", teeth: int = 15, bore_mm: float = 10.0):
    g = profile(chain, teeth)
    if (type(bore_mm) not in (int, float) or not math.isfinite(bore_mm)
            or not 0 < bore_mm <= 2 * (g.root - 1)):
        raise ValueError("bore_mm must be positive and leave at least 1 mm radial web")
    face = Face(outline(g, teeth), [Wire.make_circle(bore_mm / 2)])
    shape = Solid.extrude(face, (0, 0, g.width))
    code = chain.replace("#", "ansi")
    return shape, {
        "part_id": f"sprocket-iso606-{code.lower()}-{teeth}t-b{bore_mm:g}".replace(".", "p"),
        "name": f"ISO 606 {chain} {teeth}T plate sprocket (Ø{bore_mm:g} mm bore)",
        "summary": f"Simplex roller-chain sprocket, pitch Ø{g.pitch_d:.3f}, root Ø{2*g.root:.3f}, tip Ø{2*g.tip:.3f} mm.",
        "category": "motion", "subcategory": "chain_sprocket",
        "tags": ["sprocket", "chainring", "roller-chain", code.lower(), f"{teeth}t"],
        "standards": ["ISO 606:2004"],
        "supplier": {"name": "Generic plate sprocket", "mpn": f"ISO606-{code}-{teeth}T-B{bore_mm:g}",
                     "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": ISO,
                     "unit_price_usd_est": None},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": "PartSpec ISO 606 plate sprocket (build123d)",
                       "tolerance_mm": 0.01,
                       "notes": "ISO 606:2004 Table 1, §§5.3–5.6, minimum gap and tip. "
                                f"Custom bore (10 mm default from iwis 81005361, {IWIS}). "
                                "1 mm radial web is a modeling limit, not a load rating.",
                       "approximated_features": ["Square tooth sides omit ISO 606 §5.6.2.2 side radius rx=p and ba=0.13p relief"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bore centre on bottom face",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(shape.volume * 0.00785, 1),
                     "critical_protrusions": [{"name": "tip_diameter", "dimension_mm": 2*g.tip,
                                               "nominal_mm": 2*g.tip, "notes": "Tooth tip circle"}]},
        "datums": {"mating_faces": [{"id": "bottom_face", "role": "thrust_seat",
                                     "origin_mm": [0, 0, 0], "normal": [0, 0, -1], "notes": "Plate face"}],
                   "mounting_holes": [],
                   "ports_and_shafts": [{"id": "shaft_bore", "kind": "shaft_bore", "axis": [0, 0, 1],
                                         "center_mm": [0, 0, g.width/2], "diameter_mm": bore_mm,
                                         "length_mm": g.width, "spec": "Plain bore", "end": "through"}]},
        "keepout_zones": [],
        "parametric": {"generator": "sprocket_iso606",
                       "params": {"chain": chain, "teeth": teeth, "bore_mm": bore_mm}},
    }


def sprocket_spec(params):
    z = params["teeth"]
    g = profile(params["chain"], z)
    dims = [
        Dimension("root diameter", 2*g.root, 0.001, ISO, 23, ("root_diameter", 0.5)),
        Dimension("tip diameter", 2*g.tip, 0.001, ISO, 25, ("sprocket_arcs", 0.5, z, "tip")),
        Dimension("tooth width", g.width, 0.001, ISO, 25, ("bounds", "Z")),
        Dimension("roller seat radius", g.seat, 0.001, ISO, 24, ("sprocket_arcs", 0.5, z, "seat")),
        Dimension("roller seat arc", 2*g.half_angle*g.seat, 0.001, ISO, 24,
                  ("sprocket_arcs", 0.5, z, "seat_length")),
        Dimension("flank radius", g.flank, 0.001, ISO, 24, ("sprocket_arcs", 0.5, z, "flank")),
        Dimension("pitch diameter", g.pitch_d, 0.001, ISO, 23,
                  ("sprocket_arcs", 0.5, z, "pitch_diameter")),
        Dimension("chordal pitch", CHAINS[params["chain"]][0], 0.001, ISO, 23,
                  ("sprocket_arcs", 0.5, z, "pitch")),
    ]
    checks = [Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
              Invariant(("inner_loops", 0.5), 1), Invariant(("tooth_count", 0.5), z)]
    bore = params["bore_mm"]
    if bore == 10:
        dims.append(Dimension("pilot bore", bore, 0.001, IWIS, 1, ("inner_diameter", 0.5)))
    else:
        checks.append(Invariant(("inner_diameter", 0.5), bore, 0.001))
    return PartSpec(tuple(dims), tuple(checks))

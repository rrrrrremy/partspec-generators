# SPDX-License-Identifier: CC0-1.0
"""Pololu no-encoder Micro Metal Gearmotors, Rev 6.2, drawings 7 and 8."""

from typing import Any

from build123d import Box, Circle, Cylinder, Pos, Rectangle, Shape, extrude

from ..domains import GENERATOR_DOMAINS
from ..dimensions import CitationDerivation, Dimension, Invariant, PartSpec
from .motors import _closed, _frame, _manifest

_GEN = "pololu_n20_gearmotor"
_URL = "https://www.pololu.com/file/0J1487/pololu-micro-metal-gearmotors-rev-6-2.pdf"
_PARAMS = GENERATOR_DOMAINS[_GEN]["cases"][0]


def gen_pololu_n20_gearmotor(
    brush_type: str = "hpcb", gearbox_length_mm: float = 9.0, extended_shaft: bool = False,
) -> tuple[Shape, dict[str, Any]]:
    params = dict(brush_type=brush_type, gearbox_length_mm=gearbox_length_mm, extended_shaft=extended_shaft)
    if not isinstance(extended_shaft, bool) or any(v not in _PARAMS[k] for k, v in params.items()):
        raise ValueError(f"Unsupported Pololu N20 configuration: {params}")

    carbon = brush_type == "hpcb"
    gear = float(gearbox_length_mm)
    can, cap = (15.4, 0.8) if carbon else (15.0, 1.2)
    end = gear + can
    rear = end + cap
    body = extrude(Rectangle(12, 10), amount=-gear)
    body += Pos(Z=-gear) * extrude(Circle(6) & Rectangle(12, 10), amount=-can)
    body += Pos(Z=-end-cap/2) * Cylinder(2.5, cap)
    if extended_shaft:
        body += Pos(Z=-rear-2.5) * Cylinder(0.5, 5)

    # Detail C/D. Stock thickness and front plate depth are schematic only.
    thickness, height = (0.1, 2) if carbon else (0.3, 1.5)
    tab_x = 3.1 if carbon else 3.45 + thickness/2
    holes = []
    for sign in (-1, 1):
        body += Pos(sign*tab_x, 0, -end-0.9) * Box(thickness, height, 1.8)
        x = sign * 4.5
        body -= Pos(x, 0, -0.4) * Cylinder(0.8, 0.8)
        holes.append(dict(id=f"mount_{len(holes)+1}", center_mm=[x, 0, -0.4], axis=[0, 0, -1],
                          diameter_mm=1.6, hole_type="threaded", thread_spec="M1.6",
                          recommended_fastener="M1.6"))

    body += Pos(Z=0.35) * Cylinder(2, 0.7)
    shaft = Circle(1.5) & (Pos(Y=-0.25) * Rectangle(3, 2.5))
    body += Pos(Z=0.7) * extrude(shaft, amount=9.3)
    shafts = [
        dict(id="output_shaft", kind="rotary_shaft", origin_mm=[0, 0, 0], axis=[0, 0, 1],
             center_mm=[0, 0, 5], diameter_mm=3, length_mm=10, spec="Ø3 D-shaft, projection includes pilot",
             flat=dict(across_mm=2.5, normal=[0, 1, 0])),
        dict(id="pilot_boss", kind="pilot_boss", origin_mm=[0, 0, 0], axis=[0, 0, 1],
             center_mm=[0, 0, 0.35], diameter_mm=4, length_mm=0.7, spec="Ø4 pilot"),
    ]
    # The motor rotor and gearbox output are independent coaxial members.
    if extended_shaft:
        shafts.append(dict(id="rear_shaft", kind="motor_shaft", origin_mm=[0, 0, -rear], axis=[0, 0, -1],
                           center_mm=[0, 0, -rear-2.5], diameter_mm=1, length_mm=5, spec="Ø1 motor shaft"))

    variant = "extended" if extended_shaft else "plain"
    ratio = "1000:1" if gear == 12.5 else "5:1 to 380:1"
    label = "HPCB" if carbon else "LP/MP/HP"
    manifest = _manifest(
        part_id=f"pololu-n20-{brush_type}-{str(gear).replace('.', 'p')}-{variant}",
        name=f"Pololu N20 Gearmotor ({label}, {gear:g} mm gearbox, {variant} rear)",
        summary=f"Pololu Micro Metal Gearmotor, {label}, {ratio}, 10×12 mm body, Ø3 mm D-shaft, "
                f"{'extended rear shaft' if extended_shaft else 'no rear extension'}, no encoder.",
        category="motors", subcategory="gearmotor", standards=[],
        tags=["pololu", "motor", "n20", "n20 motor", "n20 gearmotor", "pololu micro metal gearmotor",
              "10x12mm gearmotor", "gear-motor", "d-shaft", brush_type],
        supplier=dict(name="Pololu", mpn=None, sku=None, tier="clean_room_envelope",
                      product_url="https://www.pololu.com/category/60/micro-metal-gearmotors", datasheet_url=_URL),
        provenance_notes=f"Rev 6.2 p. {7 if carbon else 8}. Nominal dimensions. OL ends at the Ø5 rear boss. "
                         "Mounting depth unspecified. Do not derive screw engagement from the model.",
        frame=_frame("Gearbox mounting face at output shaft axis", "+Z", "+Z"),
        mating_faces=[dict(id="mounting_face", role="primary_mount", origin_mm=[0, 0, 0], normal=[0, 0, 1])],
        holes=holes, shafts=shafts, generator=_GEN, params=params,
    )
    manifest["provenance"].update(geometry_fidelity="detailed", approximated_features=[
        "Solid gearbox block and clipped circular can including endbell, no gears or fasteners",
        "Nominal M1.6 bores with schematic 0.8 mm depth, no thread helices",
        "Flat extends to pilot, terminal blanks have estimated thickness and omit eyelets and tip treatments",
    ])
    return body, manifest


def _spec(params: dict) -> PartSpec:
    carbon = params.get("brush_type", "hpcb") == "hpcb"
    page = 7 if carbon else 8
    gear = params.get("gearbox_length_mm", 9)
    extended = params.get("extended_shaft", False)
    can = 15.4 if carbon else 15
    terms = (10, gear, can, 0.8 if carbon else 1.2, 5) if extended else (10, gear, can, 1.8)
    total = round(sum(terms), 2)

    def at(z):
        return 1 - (10 - z) / total

    tap = at(-0.2)
    dims = [
        Dimension("width", 12, 0.01, _URL, page, ("bounds", "X")),
        Dimension("height", 10, 0.01, _URL, page, ("bounds", "Y")),
        Dimension("tip to rear extremity", total, 0.01, _URL, page, ("bounds", "Z"),
                  CitationDerivation(tuple((v, 1) for v in terms),
                                     explanation="Output + gearbox + can + terminal or boss and extension")),
        Dimension("mount radius", 4.5, 0.01, _URL, page, ("bore_eccentricity", tap)),
        Dimension("pilot diameter", 4, 0.01, _URL, page, ("section_bounds", at(0.69), "X")),
        Dimension("output diameter", 3, 0.01, _URL, page, ("section_bounds", at(0.71), "X")),
        Dimension("across flat", 2.5, 0.01, _URL, page, ("section_bounds", at(9.9), "Y")),
    ]
    checks = [
        Invariant(("inner_loops", tap), 2),
        Invariant(("inner_diameter", tap), 1.6, 0.01),
        Invariant(("inner_center", tap, "Y"), 0, 0.01),
        Invariant(("section_center", at(9.9), "Y"), -0.25, 0.01),
        Invariant(("outside_profile", at(-gear+0.01), 0.95, 0.95), 0),
        Invariant(("outside_profile", at(-gear-0.01), 0.95, 0.95), 1),
    ]
    for axis in "XY":
        checks.append(Invariant(("section_center", at(0.35), axis), 0, 0.01))
        if extended:
            checks.append(Invariant(("section_center", 0.05, axis), 0, 0.01))
    if extended:
        dims.append(Dimension("motor shaft diameter", 1, 0.01, _URL, page, ("section_bounds", 0.05, "X")))
    return PartSpec(tuple(dims), _closed() + tuple(checks))


GENERATORS = {_GEN: {"fn": gen_pololu_n20_gearmotor, "fidelity": "detailed",
                     "description": "Pololu N20 Micro Metal Gearmotor without encoder", "params": _PARAMS}}
SPEC_TABLES = {_GEN: _spec}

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
    # Include the terminals in the rear clearance envelope. Neither the tab
    # thickness nor the depth of the front taps is dimensioned.
    body += Pos(Z=-gear) * extrude(Circle(6) & Rectangle(12, 10), amount=-(can + 1.8))
    if extended_shaft:
        body += Pos(Z=-rear-2.5) * Cylinder(0.5, 5)

    body += Pos(Z=0.35) * Cylinder(2, 0.7)
    body += Pos(Z=5.35) * Cylinder(1.5, 9.3)
    shafts = [
        dict(id="output_shaft", kind="rotary_shaft", origin_mm=[0, 0, 0], axis=[0, 0, 1],
             center_mm=[0, 0, 5], diameter_mm=3, length_mm=10, spec="Ø3 shaft envelope, projection includes pilot"),
        dict(id="pilot_boss", kind="pilot_boss", origin_mm=[0, 0, 0], axis=[0, 0, 1],
             center_mm=[0, 0, 0.35], diameter_mm=4, length_mm=0.7, spec="Ø4 pilot"),
    ]
    # The motor rotor and gearbox output are independent coaxial members.
    if extended_shaft:
        free = cap + 5 - 1.8
        shafts.append(dict(id="rear_shaft", kind="motor_shaft", origin_mm=[0, 0, -end-1.8], axis=[0, 0, -1],
                           center_mm=[0, 0, -end-1.8-free/2], diameter_mm=1, length_mm=free,
                           spec="Ø1 motor shaft beyond terminal envelope"))

    variant = "extended" if extended_shaft else "plain"
    ratio = "1000:1" if gear == 12.5 else "5:1 to 380:1"
    label = "HPCB" if carbon else "LP/MP/HP"
    manifest = _manifest(
        part_id=f"pololu-n20-{brush_type}-{str(gear).replace('.', 'p')}-{variant}",
        name=f"Pololu N20 Gearmotor ({label}, {gear:g} mm gearbox, {variant} rear)",
        summary=f"Pololu Micro Metal Gearmotor, {label}, {ratio}, 10×12 mm body, Ø3 mm shaft envelope, "
                f"{'extended rear shaft' if extended_shaft else 'no rear extension'}, no encoder.",
        category="motors", subcategory="gearmotor", standards=[],
        tags=["pololu", "motor", "n20", "n20 motor", "n20 gearmotor", "pololu micro metal gearmotor",
              "10x12mm gearmotor", "gear-motor", "d-shaft", brush_type],
        supplier=dict(name="Pololu", mpn=None, sku=None, tier="clean_room_envelope",
                      product_url="https://www.pololu.com/category/60/micro-metal-gearmotors", datasheet_url=_URL),
        provenance_notes=f"Rev 6.2 p. {7 if carbon else 8}. Envelope includes terminal reach. "
                         "Mounting holes and output flat omitted.",
        frame=_frame("Gearbox mounting face at output shaft axis", "+Z", "+Z"),
        mating_faces=[dict(id="mounting_face", role="primary_mount", origin_mm=[0, 0, 0], normal=[0, 0, 1])],
        holes=[], shafts=shafts, generator=_GEN, params=params,
    )
    manifest["provenance"].update(geometry_fidelity="envelope", approximated_features=[
        "Clipped can envelope includes endbell and terminal reach. No individual tabs or shaft flat."])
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

    dims = [
        Dimension("width", 12, 0.01, _URL, page, ("bounds", "X")),
        Dimension("height", 10, 0.01, _URL, page, ("bounds", "Y")),
        Dimension("tip to rear extremity", total, 0.01, _URL, page, ("bounds", "Z"),
                  CitationDerivation(tuple((v, 1) for v in terms),
                                     explanation="Output + gearbox + can + terminal or boss and extension")),
        Dimension("pilot diameter", 4, 0.01, _URL, page, ("section_bounds", at(0.69), "X")),
        Dimension("output diameter", 3, 0.01, _URL, page, ("section_bounds", at(0.71), "X")),
        Dimension("output diameter Y", 3, 0.01, _URL, page, ("section_bounds", at(9.9), "Y")),
    ]
    checks = [
        Invariant(("inner_loops", at(-0.2)), 0),
        Invariant(("section_center", at(9.9), "Y"), 0, 0.01),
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


GENERATORS = {_GEN: {"fn": gen_pololu_n20_gearmotor, "fidelity": "envelope",
                     "description": "Pololu N20 Micro Metal Gearmotor envelope without encoder", "params": _PARAMS}}
SPEC_TABLES = {_GEN: _spec}

# SPDX-License-Identifier: CC0-1.0
"""Split aluminum SK and SHF shaft supports, without installed screws."""

import math
from typing import Any, NamedTuple

from build123d import Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Shape, Solid, extrude, fillet

from ..domains import GENERATOR_DOMAINS
from ..dimensions import CitationDerivation, Dimension, Invariant, PartSpec
from .motors import _closed, _frame, _hole, _manifest

_GEN = "linear_shaft_support"
_PARAMS = GENERATOR_DOMAINS[_GEN]["cases"][0]
_SK_URL = "https://my.c.misumi-ec.com/book/S8C1_03/pdf/0090.pdf"
_SHF_URL = "https://us.misumi-ec.com/pdf/fa/2012/p1_0203.pdf"


class Upright(NamedTuple):
    h: float
    width: float
    depth: float
    height: float
    foot: float
    post: float
    pitch: float
    hole: float
    clamp: int


class Flange(NamedTuple):
    width: float
    depth: float
    foot: float
    height: float
    boss: float
    pitch: float
    hole: float
    ears: float
    slot: float
    offset: float
    clamp: int


_SK = {
    8: Upright(20, 42, 14, 32.8, 6, 18, 32, 5.5, 4),
    10: Upright(20, 42, 14, 32.8, 6, 18, 32, 5.5, 4),
    12: Upright(23, 42, 14, 37.5, 6, 20, 32, 5.5, 4),
    16: Upright(27, 48, 16, 44, 8, 25, 38, 5.5, 4),
    20: Upright(31, 60, 20, 51, 10, 30, 45, 6.6, 5),
    25: Upright(35, 70, 24, 60, 12, 38, 56, 6.6, 6),
    30: Upright(42, 84, 28, 70, 12, 44, 64, 9, 6),
}
_SHF = {
    8: Flange(43, 10, 5, 24, 20, 32, 5.5, 18, 2, 9.5, 4),
    10: Flange(43, 10, 5, 24, 20, 32, 5.5, 18, 2, 9.5, 4),
    12: Flange(47, 13, 7, 28, 25, 36, 5.5, 18, 2.5, 11, 4),
    16: Flange(50, 16, 8, 31, 28, 40, 5.5, 18, 2.5, 12.5, 4),
    20: Flange(60, 20, 8, 37, 34, 48, 7, 22, 2.5, 15, 5),
    25: Flange(70, 25, 10, 42, 40, 56, 7, 22, 2.5, 17, 5),
    30: Flange(80, 30, 12, 50, 46, 64, 9, 22, 2.5, 21, 6),
}

# Tap drill, clearance, SK socket head recess, SHF head relief.
_DRILLS = {4: (3.3, 4.5, 7.5, 9), 5: (4.2, 5.5, 9, 10), 6: (5, 6.6, 10.5, 12)}


def _pinch(body: Shape, size: int, y: float, z: float, seat_x: float, *, flanged: bool) -> Shape:
    tap, clearance, recess, relief = _DRILLS[size]
    reach = body.bounding_box().size.X / 2 + 1
    for x, diameter, direction in [(0, tap, -1), (0, clearance, 1), (seat_x, relief if flanged else recess, 1)]:
        plane = Plane(origin=(x, y, z), z_dir=(direction, 0, 0))
        body -= Solid.make_cylinder(diameter / 2, reach, plane)
    return body


def _upright(d: int, s: Upright, slot: float) -> Shape:
    body = Pos(Z=s.foot / 2) * Box(s.width, s.depth, s.foot)
    body += Pos(Z=s.height / 2) * Box(s.post, s.depth, s.height)
    # Round the two roots, the shoulders of the foot and the two upper lugs.
    edges = [e for e in body.edges().filter_by(Axis.Y) if e.center().Z > 0]
    body = fillet(edges, radius=s.foot / 5)
    body -= Pos(Z=s.h) * Cylinder(d / 2, s.depth + 2, rotation=(90, 0, 0))
    body -= Pos(Z=s.height) * Box(slot, s.depth + 2, 2 * (s.height - s.h))
    z = (s.height + s.h + d / 2) / 2
    return _pinch(body, s.clamp, 0, z, s.post / 2 - s.clamp, flanged=False)


def _flanged(d: int, s: Flange) -> Shape:
    # Extend the four 22.5° tangents from the boss to the ends of the flange.
    r, a, x = s.boss / 2, math.radians(22.5), s.width / 2
    u, v = r * math.sin(a), r * math.cos(a)
    y = v - (x - u) * math.tan(a)
    plate = Polygon((x, y), (u, v), (-u, v), (-x, y), (-x, -y), (-u, -v), (u, -v), (x, -y))
    plate = fillet([p for p in plate.vertices() if abs(p.X) > u + 0.01], radius=2)
    body = extrude(plate, amount=s.foot) + extrude(Circle(r), amount=s.depth)
    # The flat ears extend toward -Y. H includes the ears, A is the collar OD.
    reach = s.height - r
    body += Pos(0, -reach / 2, s.depth / 2) * Box(s.ears, reach, s.depth)
    body -= Pos(Z=s.depth / 2) * Cylinder(d / 2, s.depth + 2)
    body -= Pos(0, -reach / 2, s.depth / 2) * Box(s.slot, reach + 1, s.depth + 2)
    return _pinch(body, s.clamp, -s.offset, (s.foot + s.depth) / 2, s.ears / 2, flanged=True)


def gen_linear_shaft_support(code: str = "SK12") -> tuple[Shape, dict[str, Any]]:
    if not isinstance(code, str) or code not in _PARAMS["code"]:
        raise ValueError(f"Unsupported shaft support code: {code!r}")
    if code.startswith("SK"):
        d = int(code[2:])
        s = _SK[d]
        slot = 1.5 if d <= 16 else 2
        body = _upright(d, s, slot)
        style, url, face = "upright", _SK_URL, "base_plane"
        axis, location = [0, 1, 0], dict(center_mm=[0, 0, s.h])
        contact = [0, 0, 0]
        detail = (f"Estimated R{s.foot / 5:g} foot and post rounds, {slot:g} mm slit, "
                  "pinch centered above bore, socket recess one nominal screw diameter deep.")
    else:
        d = int(code[3:])
        s = _SHF[d]
        body = _flanged(d, s)
        style, url, face = "flanged", _SHF_URL, "mounting_face"
        axis, location = [0, 0, 1], dict(origin_mm=[0, 0, 0], center_mm=[0, 0, s.depth / 2])
        contact = [0, (s.boss + d) / 4, 0]
        detail = ("Straight cylindrical collar with flat ears, no casting draft or D1 end relief. "
                  "Pinch midway above flange with head relief to ear face.")
    holes = []
    for i, x in enumerate((-s.pitch / 2, s.pitch / 2), 1):
        body -= Pos(x, 0, s.foot / 2) * Cylinder(s.hole / 2, s.foot + 2)
        hole = _hole(f"mount_{i}", x, 0, s.foot / 2, 1, s.hole, s.foot)
        hole["origin_mm"] = [x, 0, 0]
        holes.append(hole)
    tap, clearance, recess, relief = _DRILLS[s.clamp]
    seat = recess if style == "upright" else relief
    notes = (f"Nominal aluminum body, M{s.clamp} clamp screw omitted. Estimated Ø{tap:g} tap drill, "
             f"Ø{clearance:g} clearance and Ø{seat:g} head cut, no thread helices or edge breaks. " + detail)
    manifest = _manifest(
        part_id=f"{code.lower()}-shaft-support", name=f"{code} {style.title()} Shaft Support",
        summary=f"Aluminum {style} split support for a Ø{d} mm linear shaft, {s.pitch} mm mounting pitch.",
        category="motion", subcategory="shaft_support", standards=[],
        tags=[code, code.lower(), "shaft support", "linear shaft holder", "shaft end support", style, f"{d}mm"],
        supplier=dict(name="Generic aluminum shaft support", mpn=code, sku=None, tier="clean_room_envelope",
                      product_url=None, datasheet_url=url),
        provenance_notes=notes, frame=_frame("Mounting plane at midpoint of hole pair", "+Y" if axis[1] else "+Z", "-Z"),
        mating_faces=[dict(id=face, role="primary_mount", origin_mm=contact, normal=[0, 0, -1])],
        holes=holes, patterns=[dict(id="mount_pair", kind="linear", center_mm=[0, 0, 0], axis=[0, 0, 1],
                                   pitch_mm=s.pitch, count=2, diameter_mm=s.hole)],
        shafts=[dict(id="shaft_axis", kind="shaft_bore", axis=axis, **location,
                     diameter_mm=d, length_mm=s.depth, spec=f"Ø{d} mm split bore")],
        mass_g=body.volume * 0.0027, generator=_GEN, params={"code": code}, tolerance=0.02,
    )
    manifest["provenance"].update(geometry_fidelity="detailed", approximated_features=[
        detail, "Pinch screw omitted, simplified drills and head seat, no threads or minor chamfers.",
    ])
    return body, manifest


GENERATORS = {_GEN: {"fn": gen_linear_shaft_support, "fidelity": "detailed",
                     "description": "SK upright and SHF flanged split linear shaft supports", "params": _PARAMS}}

# Independent drawing transcription for the spec gate. X, Y, Z, hole pitch,
# clearance, flange thickness, then SK center/post or SHF OD/slit/pinch offset.
_SPECS = {
    "SK8": (42, 14, 32.8, 32, 5.5, 6, 20, 18),
    "SK10": (42, 14, 32.8, 32, 5.5, 6, 20, 18),
    "SK12": (42, 14, 37.5, 32, 5.5, 6, 23, 20),
    "SK16": (48, 16, 44, 38, 5.5, 8, 27, 25),
    "SK20": (60, 20, 51, 45, 6.6, 10, 31, 30),
    "SK25": (70, 24, 60, 56, 6.6, 12, 35, 38),
    "SK30": (84, 28, 70, 64, 9, 12, 42, 44),
    "SHF8": (43, 24, 10, 32, 5.5, 5, 20, 2, 9.5),
    "SHF10": (43, 24, 10, 32, 5.5, 5, 20, 2, 9.5),
    "SHF12": (47, 28, 13, 36, 5.5, 7, 25, 2.5, 11),
    "SHF16": (50, 31, 16, 40, 5.5, 8, 28, 2.5, 12.5),
    "SHF20": (60, 37, 20, 48, 7, 8, 34, 2.5, 15),
    "SHF25": (70, 42, 25, 56, 7, 10, 40, 2.5, 17),
    "SHF30": (80, 50, 30, 64, 9, 12, 46, 2.5, 21),
}


def _spec(params: dict) -> PartSpec:
    code = params.get("code", "SK12")
    x, y, z, pitch, hole, foot, *extra = _SPECS[code]
    upright = code.startswith("SK")
    url = _SK_URL if upright else _SHF_URL
    d = int(code[2:] if upright else code[3:])
    base = foot / (2 * z)
    dims = [Dimension(f"overall {axis}", span, 0.02, url, 1, ("bounds", axis))
            for axis, span in zip("XYZ", (x, y, z))]
    dims.append(Dimension("mounting diameter", hole, 0.02, url, 1, ("inner_diameter", base)))
    checks = [
        Invariant(("inner_loops", base), 2),
        Invariant(("inner_center", base, "Y"), 0, 0.02),
        Invariant(("bore_count", "X"), 2),
        Invariant(("bore_obstructed", "Z"), 0),
    ]
    if upright:
        h, post = extra
        dims.extend([
            Dimension("mounting pitch", pitch, 0.02, url, 1, ("bore_pitch", "Z", "X")),
            Dimension("foot thickness", foot, 0.02, url, 1, ("bore_depth", "Z")),
            Dimension("post width", post, 0.02, url, 1, ("section_bounds", (foot + h - d / 2) / (2 * z), "X")),
            Dimension("shaft height", h, 0.02, url, 1, ("bore_edge_offset", "Y", "Z", "min")),
            Dimension("shaft diameter", d, 0.02, url, 1, ("section_gap", h / z, "X")),
        ])
        checks.extend([
            Invariant(("bore_center_offset", "Y", "X"), 0, 0.02),
            Invariant(("section_gap", 0.99, "X"), 1.5 if d <= 16 else 2, 0.02),
        ])
    else:
        od, slit, offset = extra
        # Sections are centered on the asymmetric bounds, not the shaft axis.
        center = (y - od) / 2
        dims.extend([
            Dimension("mounting radius", pitch / 2, 0.02, url, 1, ("bore_pitch", "Z", "X"),
                      CitationDerivation(((pitch, 0.5),), explanation="L1 from hole to hole, shaft at midpoint")),
            Dimension("collar diameter", od, 0.02, url, 1, ("section_bounds", 0.99, "X")),
            Dimension("shaft diameter", d, 0.02, url, 1, ("section_clearance", base, "X", center)),
            Dimension("split width", slit, 0.02, url, 1, ("section_clearance", base, "X", center - offset)),
        ])
        checks.extend([
            Invariant(("inner_loops", (foot - 0.05) / z), 2),
            Invariant(("inner_loops", (foot + 0.05) / z), 0),
        ])
    return PartSpec(tuple(dims), _closed() + tuple(checks))


SPEC_TABLES = {_GEN: _spec}

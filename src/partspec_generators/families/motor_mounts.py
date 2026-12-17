# SPDX-License-Identifier: CC0-1.0
"""Pololu stepper motor L-brackets. Dimensions in mm, base on XY."""

from __future__ import annotations

from typing import Any, NamedTuple

from build123d import Axis, Circle, Plane, Polygon, Pos, Shape, SlotCenterToCenter, extrude, fillet

from ..dimensions import Dimension, Invariant, PartSpec
from .motors import _manifest


class Bracket(NamedTuple):
    mpn: str
    drawing: str
    width: float
    depth: float
    height: float
    thickness: float
    bevel: float
    pilot: float
    center_z: float
    pitch: float
    base_diameter: float
    material: str

    @property
    def url(self):
        return f"https://www.pololu.com/file/{self.drawing}/{self.mpn}-dimension-diagram.pdf"


_BRACKETS = {
    "NEMA14": Bracket("2257", "0J854", 35, 28, 43, 2, 3.5, 26, 24, 26, 3.2, "anodized 5052 aluminum"),
    "NEMA17": Bracket("2266", "0J785", 41.3, 35, 51, 3, 4, 32, 29.4, 31, 4.3, "anodized aluminum"),
    "NEMA23": Bracket("2258", "0J858", 65, 65, 65, 3, 6, 38.1, 36, 47.1, 4.3, "steel"),
}
_GEN = "nema_l_bracket"


def _blank(b: Bracket):
    w, d, h, t, c = b.width / 2, b.depth, b.height, b.thickness, b.bevel
    leg = Plane.XZ * Polygon(
        (-w, 0), (w, 0), (w, h-c), (w-c, h), (c-w, h), (-w, h-c), align=None,
    )
    if b.material == "steel":
        front = [(w, d-8), (w-8, d), (8-w, d), (-w, d-8)]
    else:
        half, y, radius = (9, 19, 1) if b.mpn == "2257" else (11.1, 22, 2)
        front = [(w, d), (half, d), (half, y), (-half, y), (-half, d), (-w, d)]
    base = extrude(Polygon((-w, 0), (w, 0), *front, align=None), amount=t)
    if b.material != "steel":
        base = fillet([e for e in base.edges().filter_by(Axis.Z) if e.center().Y > 0], radius)
    body = base + extrude(leg, amount=-t)
    # Round the fold before attaching the webs. The 2266 drawing shows a sharp inside.
    inside = {"2257": 2, "2266": 0, "2258": 2}[b.mpn]
    for offset, radius in [(0, t + inside), (t, inside)]:
        if radius:
            edge = min(body.edges().filter_by(Axis.X),
                       key=lambda e: abs(e.center().Y-offset) + abs(e.center().Z-offset))
            body = fillet(edge, radius)
    if b.material == "steel":
        web = Plane.YZ * Polygon((t, t), (28, t), (t, 38), align=None)
        for x in (-30, 27):
            body += Pos(x, 0, 0) * extrude(web, amount=3)
    return body


def _base_slots(frame):
    """Positive-X slot midpoints, straight travel and angle in the XY plane."""
    if frame == "NEMA14":
        return [(9.75, 10.5, 6.5, 0), (13, 20.25, 6.5, 90)]
    if frame == "NEMA17":
        return [(14.3, 9.5, 3.2, 0), (14.3, 19, 3.2, 0),
                (6.35, 14.3, 3.2, 90), (15.9, 26.9, 3.2, 90)]
    return [(20, 33.95, 41.7, 90)]


def gen_nema_l_bracket(frame: str = "NEMA17") -> tuple[Shape, dict[str, Any]]:
    if frame not in _BRACKETS:
        raise ValueError(f"Unsupported bracket frame: {frame!r}")
    b = _BRACKETS[frame]
    body = _blank(b)
    t, z, p = b.thickness, b.center_z, b.pitch / 2
    steel = frame == "NEMA23"
    holes, patterns = [], []
    cuts = []

    def opening(name, x, y, diameter, travel=0, angle=90, *, motor=False, relief=False):
        center = [x, t/2, y] if motor else [x, y, t/2]
        axis = [0, 1, 0] if motor else [0, 0, 1]
        datum = dict(id=name, center_mm=center, axis=axis, diameter_mm=diameter)
        if travel:
            profile = SlotCenterToCenter(travel, diameter, rotation=angle)
            direction = ("Z" if motor else "Y") if angle else "X"
            patterns.append(dict(**datum, kind="obround", travel_mm=travel, travel_axis=direction))
        else:
            profile = Circle(diameter / 2)
            if not relief:
                holes.append(dict(**datum, depth_mm=t, hole_type="through"))
        sketch = Pos(x, y) * profile
        cuts.append(extrude(Plane.XZ * sketch, amount=-t) if motor else extrude(sketch, amount=t))

    travel = 0 if steel else 2
    opening("pilot", 0, z, b.pilot, travel, motor=True)
    for i, sign in enumerate((-1, 1)):
        for j, row in enumerate((-1, 1)):
            opening(f"motor_{2*i+j+1}", sign*p, z+row*p, 5.5 if steel else 3.2, travel, motor=True)
        for k, (x, y, length, angle) in enumerate(_base_slots(frame)):
            opening(f"base_{i}_{k}", sign*x, y, b.base_diameter, length, angle)
    if not steel:
        y = 10.5 if frame == "NEMA14" else 9.5
        opening("base_center", 0, y, b.base_diameter)
        opening("relief", 0, 17 if frame == "NEMA14" else 19, b.base_diameter, relief=True)
        # The sixth/tenth punch opens into the notch at the next longitudinal station.
        end = 19 if frame == "NEMA14" else 22
        r = b.base_diameter / 2
        start = 17 if frame == "NEMA14" else 19
        cuts.append(extrude(Polygon((-r, start), (r, start), (r, end+1), (-r, end+1),
                                    align=None), amount=t))
    body = body.cut(*cuts).clean()
    label = f"NEMA {frame[4:]}"
    manifest = _manifest(
        part_id=f"pololu-{b.mpn}-{frame.lower()}-bracket",
        name=f"Pololu {b.mpn} Stepper Motor Mount L-Bracket ({b.pitch:g} mm pitch)",
        summary=f"{b.material.capitalize()} motor mount for {label} steppers with a {b.pitch:g} mm square mounting pattern.",
        category="motors", subcategory="motor_mount", standards=[],
        tags=["motor-mount", "motor mount", "stepper-mount", "l-bracket", "bracket",
              frame.lower(), frame.lower().replace("nema", "nema-"), label.lower(), "pololu", b.mpn, "motors"],
        supplier={"name": "Pololu", "tier": "clean_room_envelope", "mpn": b.mpn, "sku": None,
                  "product_url": f"https://www.pololu.com/product/{b.mpn}", "datasheet_url": b.url},
        provenance_notes=f"Pololu {b.mpn} drawing p. 1. Slot travel is the distance between arc centers.",
        frame={"units": "mm", "handedness": "right", "primary_axis": "+Y", "mating_axis": "-Z",
               "mating_face": "base_face", "origin_definition": "Mid-width intersection of back and base planes"},
        mating_faces=[
            dict(id="base_face", role="primary_mount", origin_mm=[0, 7, 0], normal=[0, 0, -1]),
            dict(id="back_face", role="back", origin_mm=[0, 0, 8], normal=[0, -1, 0]),
            dict(id="motor_face", role="motor_mount", origin_mm=[0, t, 8], normal=[0, 1, 0]),
        ],
        holes=holes, patterns=patterns, shafts=[], generator=_GEN, params={"frame": frame},
        mass_g=body.volume * (0.00785 if steel else 0.0027),
    )
    manifest["provenance"].update(geometry_fidelity="detailed", approximated_features=[
        "Nominal bends, corner treatments and notch reliefs",
        *(["Simplified triangular steel gussets"] if steel else []),
    ])
    return body, manifest


GENERATORS = {_GEN: {"fn": gen_nema_l_bracket, "fidelity": "detailed",
                     "description": "Pololu NEMA stepper motor mount L-bracket",
                     "params": {"frame": list(_BRACKETS)}}}


def _bracket_spec(params: dict) -> PartSpec:
    frame = params.get("frame", "NEMA17")
    url = _BRACKETS[frame].url
    # Independent drawing transcription. Sample the plain wall away from holes and ribs.
    w, d, h, t, wall_z, pilot_z, pilot, pitch, loops = {
        "NEMA14": (35, 28, 43, 2, 7, 24, 26, 26, 5),
        "NEMA17": (41.3, 35, 51, 3, 8, 29.4, 32, 31, 9),
        "NEMA23": (65, 65, 65, 3, 56, 36, 38.1, 47.1, 2),
    }[frame]

    def dim(name, value, *measurement):
        return Dimension(name, value, 0.02, url, 1, measurement)

    rows = [
        dim("width", w, "bounds", "X"), dim("depth", d, "bounds", "Y"),
        dim("height", h, "bounds", "Z"),
        dim("leg thickness", t, "section_bounds", wall_z/h, "Y"),
        dim("pilot width", pilot, "section_gap", pilot_z/h, "X"),
        dim("mounting pitch", pitch, "arc_center_span", "Y", "X"),
    ]
    checks = [
        Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
        Invariant(("inner_loops", (t-0.01)/h), loops),
        Invariant(("inner_loops", (t+0.01)/h), 0),
    ]
    if frame == "NEMA23":
        rows.extend([
            dim("leg bore depth", 3, "bore_depth", "Y"),
            dim("lower mounting row", 12.45, "bore_edge_offset", "Y", "Z", "min"),
            dim("upper mounting margin", 5.45, "bore_edge_offset", "Y", "Z", "max"),
            dim("base slot width", 4.3, "inner_bounds", 1.5/65, "X"),
            dim("base slot length", 46, "inner_bounds", 1.5/65, "Y"),
        ])
        checks.append(Invariant(("bore_count", "Y"), 5))
    else:
        diameter, y = (3.2, 10.5) if frame == "NEMA14" else (4.3, 9.5)
        rows.extend([
            dim("base thickness", t, "bore_depth", "Z"),
            dim("base hole diameter", diameter, "bore_diameter", "Z"),
            dim("base hole station", y, "bore_edge_offset", "Z", "Y", "min"),
            dim("outer mounting centers", pitch+2, "arc_center_span", "Y", "Z"),
        ])
        checks.append(Invariant(("bore_count", "Z"), 1))
        for delta in (-1, 1):
            checks.append(Invariant(("section_gap", (pilot_z+delta)/h, "X"), pilot, 0.02))
    return PartSpec(tuple(rows), tuple(checks))


SPEC_TABLES = {_GEN: _bracket_spec}

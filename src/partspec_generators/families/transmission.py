"""Transmission family: timing pulleys, spur gears and rigid couplings.

Except for grooved GT2-2M, MXL and XL stock, timing pulleys are clearance envelopes. Spur gears
use the unshifted ISO 53 rack; bore and face width are custom dimensions.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Edge,
    Face,
    Solid,
    Wire,
    Locations,
    Mode,
    Plane,
    Polygon,
    chamfer,
    extrude,
)

from ..generators_extended import GT2_PITCH, GT2_PROFILE_URL, GT2_TOOTH_HEIGHT, _gt2_inner_wire
from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec


def _cc0_license(attr: str = "Generated from public engineering standards by PartSpec.") -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": attr,
    }


def _polar(radius: float, angle: float) -> tuple[float, float]:
    return radius * math.cos(angle), radius * math.sin(angle)


def _require_finite(**values: float) -> None:
    """Reject NaN/inf before any comparison, because NaN compares False to everything."""
    for name, value in values.items():
        if not math.isfinite(float(value)):
            raise ValueError(f"{name} must be a finite number, got {value!r}")


# ---------------------------------------------------------------------------
# Timing pulleys
# ---------------------------------------------------------------------------

PULLEY_PROFILES = {
    "GT2-2M": {12: .281, 14: .331, 16: .381, 18: .431, 20: .481, 24: .582,
               30: .732, 36: .882, 40: .983, 48: 1.183, 60: 1.484},
    "GT2-3M": {16: .572, 18: .647, 20: .722, 24: .872, 30: 1.098, 36: 1.323,
               40: 1.474, 48: 1.775, 60: 2.226},
    "HTD-3M": {10: 8.79, 12: 10.70, 14: 12.61, 16: 14.52, 18: 16.43, 20: 18.34,
               24: 22.16, 30: 27.89, 36: 33.62, 40: 37.44, 48: 45.07, 60: 56.53},
    "HTD-5M": {14: 21.14, 16: 24.32, 18: 27.50, 20: 30.69, 24: 37.05,
               30: 46.60, 36: 56.15, 40: 62.52, 48: 75.25, 60: 94.35},
    "T2.5": {10: 7.45, 12: 9.00, 14: 10.60, 16: 12.20, 18: 13.80, 20: 15.40,
             24: 18.55, 30: 23.35, 36: 28.15, 40: 31.30, 48: 37.70, 60: 47.25},
    "T5": {10: 15.05, 12: 18.25, 14: 21.45, 16: 24.60, 18: 27.80, 20: 31.00,
           24: 37.35, 30: 46.90, 36: 56.45, 40: 62.85, 48: 75.55, 60: 94.65},
    "MXL": {10: .236, 12: .287, 14: .338, 16: .388, 18: .439, 20: .490,
            24: .592, 30: .745, 36: .898, 40: 1.000, 48: 1.204, 60: 1.510},
    "XL": {10: .618, 12: .745, 14: .872, 16: 1.000, 18: 1.128, 20: 1.255,
           24: 1.510, 30: 1.892, 36: 2.274, 40: 2.528, 48: 3.038, 60: 3.802},
}


# ISO 5294:2012 Figure 2 and Table 2. Pitch, bw, hg, flank angle, rb max, rt.
_ISO5294 = {
    "MXL": (2.032, 0.84, 0.69, 20, 0.25, 0.13),
    "XL": (5.080, 1.32, 1.65, 25, 0.41, 0.64),
}


def _pulley_od_mm(profile: str, teeth: int) -> float:
    if teeth not in PULLEY_PROFILES[profile]:
        raise ValueError(f"No cited {profile} pulley stock OD for {teeth} teeth")
    if profile in _ISO5294:
        return teeth * _ISO5294[profile][0] / math.pi - 0.508
    return PULLEY_PROFILES[profile][teeth] * PULLEY_SOURCES[profile][1]


def _pulley_land_phase(teeth: int) -> float:
    # Split the bounding-box deficit across X and Y for half-integer quadrant counts.
    return 0.0 if teeth % 4 == 0 else math.pi / (2 * teeth)


def _gt2_web(od: float, bore: float) -> float:
    return (od - bore) / 2 - GT2_TOOTH_HEIGHT


@lru_cache(maxsize=16)
def _gt2_stock_outline(teeth: int, od: float) -> Wire:
    pitch_radius = teeth * GT2_PITCH / math.tau
    phase = _pulley_land_phase(teeth)

    def point(s, depth):
        return (*_polar(od / 2 - depth, phase + s / pitch_radius), 0.0)

    return _gt2_inner_wire(teeth * GT2_PITCH, teeth, point)


@lru_cache(maxsize=24)
def _iso5294_outline(profile: str, teeth: int) -> tuple[Wire, float, float]:
    """Return the full contour, fitted tip radius and projected X/Y span."""
    _, bw, hg, degrees, rb, nominal_rt = _ISO5294[profile]
    radius = _pulley_od_mm(profile, teeth) / 2
    root = radius - hg
    phi = math.radians(degrees)
    half_pitch = math.pi / teeth
    # Local X is radial. The upper flank has normal (-sin phi, cos phi)
    # and passes through the theoretical sharp bottom corner (root, bw/2).
    c, s = math.cos(phi), math.sin(phi)
    offset = c * bw / 2 - s * root
    # A tip centre lies one rt from the flank and at radius R-rt.
    # Limit its angle to just inside the adjacent land's centreline.
    limit = math.sin(half_pitch - phi - 1e-5)
    rt = min(nominal_rt, (radius * limit - offset) / (1 + limit))
    angle = phi + math.asin((offset + rt) / (radius - rt))
    tip = _polar(radius - rt, angle)
    bottom = (root + rb, bw / 2 - rb * (1 - s) / c)

    def on_arc(center, r, a):
        return center[0] + r * math.cos(a), center[1] + r * math.sin(a)

    # Half groove from bottom to land, with a midpoint on each fillet.
    normal = math.pi / 2 + phi
    points = [
        (root, bottom[1]),
        on_arc(bottom, rb, (math.pi + normal) / 2),
        on_arc(bottom, rb, normal),
        on_arc(tip, rt, normal - math.pi),
        on_arc(tip, rt, (normal - math.pi + angle) / 2),
        _polar(radius, angle),
    ]
    phase = _pulley_land_phase(teeth)
    edges = []
    for i in range(teeth):
        a = phase + (2 * i + 1) * half_pitch
        ca, sa = math.cos(a), math.sin(a)
        for sign in (-1, 1):
            floor, mid_b, flank_b, flank_t, mid_t, land = [
                (ca * x - sign * sa * y, sa * x + sign * ca * y) for x, y in points
            ]
            edges.extend([Edge.make_three_point_arc(floor, mid_b, flank_b),
                          Edge.make_line(flank_b, flank_t),
                          Edge.make_three_point_arc(flank_t, mid_t, land)])
            if sign == -1:
                start = floor
        edges.append(Edge.make_line(start, floor))
        edges.append(Edge.make_three_point_arc(land, _polar(radius, a + half_pitch),
                                               _polar(radius, a + 2 * half_pitch - angle)))
    # For 4n+2 teeth the axis can touch a tip fillet instead of the OD land.
    delta = max(0.0, angle - (half_pitch - phase))
    span = 2 * ((radius - rt) * math.cos(delta) + rt)
    return Wire(edges), rt, span


def gen_timing_pulley(profile: str = "GT2-2M", teeth: int = 20, bore_mm: float = 5.0,
                     belt_width_mm: float = 6.0) -> tuple[Any, dict[str, Any]]:
    profile = str(profile).upper()
    if profile not in PULLEY_PROFILES:
        raise ValueError(f"Unsupported timing profile {profile!r}; choose {sorted(PULLEY_PROFILES)}")
    teeth = int(teeth)
    bore_mm = float(bore_mm)
    belt_width_mm = float(belt_width_mm)
    _require_finite(bore_mm=bore_mm, belt_width_mm=belt_width_mm)
    if belt_width_mm <= 0:
        raise ValueError("belt_width_mm must be positive")
    od = _pulley_od_mm(profile, teeth)
    if not 0 < bore_mm < od:
        raise ValueError("bore must be positive and smaller than the stock OD")
    source = "Stock OD from the supplier table."
    standards = [f"{profile} pulley stock outside diameter"]
    if profile == "GT2-2M":
        if _gt2_web(od, bore_mm) < 0.5:
            raise ValueError("GT2-2M bore must leave at least 0.5 mm below the groove root")
        face = Face(_gt2_stock_outline(teeth, od), [Wire.make_circle(bore_mm / 2)])
        shape = Solid.extrude(face, (0, 0, belt_width_mm))
        stock = "grooved pulley stock"
        summary = f"Ø{od:g} mm stock with {teeth} full-width GT2-2M grooves."
        notes = (f"Grooves wrap the belt tooth drawing {GT2_PROFILE_URL}. "
                 f"First groove centre at {math.degrees(_pulley_land_phase(teeth)) + 180 / teeth:g}° "
                 f"from +X about +Z, repeated every 360/{teeth}°. "
                 "For the 20T/20T belt at 100 mm centres use 0° rotation on both pulleys "
                 "and place the stock end at minus half the belt width in Z.")
        approximations = ["Zero nominal clearance. Belt arcs fitted through wrapped endpoints and midpoints "
                          "at the tabulated stock OD, without manufacturing allowances."]
    elif profile in _ISO5294:
        _, _, hg, _, rb, nominal_rt = _ISO5294[profile]
        if bore_mm >= od - 2 * hg:
            raise ValueError(f"{profile} bore must leave material below the groove root")
        outline, rt, _ = _iso5294_outline(profile, teeth)
        face = Face(outline, [Wire.make_circle(bore_mm / 2)])
        shape = Solid.extrude(face, (0, 0, belt_width_mm))
        stock = "grooved pulley stock"
        summary = f"Ø{od:g} mm stock with {teeth} full-width straight-sided {profile} grooves."
        standards = ["ISO 5294:2012 Figure 2 and Table 2"]
        source = "ISO 5294 outside diameter equals pitch diameter minus 0.508 mm."
        notes = (f"Straight-sided grooves with maximum bottom radius {rb:g} mm. "
                 f"First groove centre at {math.degrees(_pulley_land_phase(teeth)) + 180 / teeth:g}° "
                 f"from +X about +Z, repeated every 360/{teeth}°.")
        approximations = ["Nominal straight-sided form without manufacturing allowances."]
        if rt < nominal_rt:
            approximations.append(f"Tip radius clamped from {nominal_rt:g} to {rt:g} mm to retain the land.")
    else:
        approximations = ["Smooth stock envelope omits tooth grooves."]
        stock = "pulley stock envelope"
        summary = f"Smooth Ø{od:g} mm belt-band envelope only. Not a complete pulley or a tooth fit model."
        notes = "No grooves or belt engagement."
        with BuildPart() as bp:
            Cylinder(radius=od / 2, height=belt_width_mm, align=(Align.CENTER, Align.CENTER, Align.MIN))
            Cylinder(radius=bore_mm / 2, height=belt_width_mm,
                     align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        shape = bp.part
    pid = f"timing-pulley-{profile.lower()}-{teeth}t-b{bore_mm:g}-w{belt_width_mm:g}".replace(".", "p")
    return shape, {
        "part_id": pid,
        "name": f"{profile} {teeth}T {stock} (custom Ø{bore_mm:g} bore, {belt_width_mm:g} mm cut)",
        "summary": summary,
        "category": "motion",
        "subcategory": "timing_pulley",
        "tags": ["pulley", "timing-pulley", profile.lower().replace("-", ""), f"{teeth}t", "belt", "motion"],
        "standards": standards,
        "supplier": {"name": "Generic timing pulley", "mpn": f"{profile}-{teeth}T-B{bore_mm:g}-W{belt_width_mm:g}",
                     "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": PULLEY_SOURCES[profile][0],
                     "unit_price_usd_est": 3.0},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric",
                       "geometry_source": "PartSpec timing pulley generator (build123d)",
                       "tolerance_mm": 0.05, "verified_at": utc_now_iso(),
                       "notes": source + " Requested belt width is the custom cut length; "
                                "bore is user specified. No hub, shoulders or retention. " + notes,
                       "approximated_features": approximations},
        "frame": {"units": "mm", "handedness": "right",
                  "origin_definition": "Bore axis +Z, stock end face at Z=0",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.0027, 1),
                     "critical_protrusions": [{"name": "outside_diameter", "dimension_mm": round(od, 2),
                                               "nominal_mm": round(od, 2),
                                               "notes": "Belt seating outside diameter"}]},
        "datums": {
            "mating_faces": [{"id": "stock_end", "role": "end_face", "origin_mm": [0.0, 0.0, 0.0],
                              "contact_mm": [-(od + bore_mm) / 4, 0.0, 0.0],
                              "normal": [0.0, 0.0, -1.0], "notes": "Cut end of the stock."}],
            "mounting_holes": [],
            "ports_and_shafts": [{"id": "shaft_bore", "kind": "shaft_bore",
                                  "center_mm": [0.0, 0.0, belt_width_mm / 2.0], "axis": [0.0, 0.0, 1.0],
                                  "diameter_mm": bore_mm, "length_mm": belt_width_mm,
                                  "spec": f"Ø{bore_mm:g} mm through bore", "end": "through"}],
        },
        "keepout_zones": [],
        "parametric": {"generator": "timing_pulley_std",
                       "params": {"profile": profile, "teeth": teeth, "bore_mm": bore_mm,
                                  "belt_width_mm": belt_width_mm}},
    }


# ---------------------------------------------------------------------------
# Spur gears (ISO 53 basic rack, ISO 54 modules)
# ---------------------------------------------------------------------------

def _involute_gear_outline(module: float, teeth: int, pressure_angle_deg: float) -> list[tuple[float, float]]:
    alpha = math.radians(pressure_angle_deg)
    rp = module * teeth / 2.0
    rb = rp * math.cos(alpha)
    ra = rp + module
    rf = rp - 1.25 * module
    if rf <= 0:
        raise ValueError("dedendum reaches below the gear axis")
    half = math.pi / (2.0 * teeth)
    inv_alpha = math.tan(alpha) - alpha

    def inv(a: float) -> float:
        return math.tan(a) - a

    def flank_angle(r: float) -> float:
        ar = math.acos(max(-1.0, min(1.0, rb / r)))
        return half + inv_alpha - inv(ar)

    def involute_radii() -> list[float]:
        lo = max(rf, rb)
        if lo >= ra:
            raise ValueError("tip circle is below the base circle")
        n = 16
        return [lo + (ra - lo) * i / n for i in range(n + 1)]

    radii = involute_radii()
    phi_b = flank_angle(max(rf, rb))
    points: list[tuple[float, float]] = []
    for k in range(teeth):
        theta = 2.0 * math.pi * k / teeth
        # Right flank, root to tip.
        if rf < rb:
            points.append(_polar(rf, theta - phi_b))
        for r in radii:
            points.append(_polar(r, theta - flank_angle(r)))
        # Tip land.
        tip_phi = flank_angle(ra)
        for j in range(1, 4):
            points.append(_polar(ra, theta - tip_phi + 2.0 * tip_phi * j / 4.0))
        # Left flank, tip to root.
        for r in reversed(radii):
            points.append(_polar(r, theta + flank_angle(r)))
        if rf < rb:
            points.append(_polar(rf, theta + phi_b))
        # Root arc across the tooth space to the next tooth.
        next_theta = theta + 2.0 * math.pi / teeth
        start = theta + phi_b
        end = next_theta - phi_b
        arc_r = rf
        for j in range(1, 8):
            points.append(_polar(arc_r, start + (end - start) * j / 8.0))
    return points


ISO54_MODULES = (0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0)


def gen_spur_gear(module: float = 1.0, teeth: int = 20, bore_mm: float = 5.0,
                  face_width_mm: float = 10.0, pressure_angle_deg: float = 20.0) -> tuple[Any, dict[str, Any]]:
    module = float(module)
    teeth = int(teeth)
    bore_mm = float(bore_mm)
    face_width_mm = float(face_width_mm)
    _require_finite(module=module, bore_mm=bore_mm, face_width_mm=face_width_mm,
                    pressure_angle_deg=float(pressure_angle_deg))
    if module not in ISO54_MODULES:
        raise ValueError(f"Choose an ISO 54 series I module from {ISO54_MODULES}")
    if float(pressure_angle_deg) != 20.0:
        raise ValueError("ISO 53 basic rack requires a 20 degree pressure angle")
    if teeth < math.ceil(2 / math.sin(math.radians(20)) ** 2):
        raise ValueError("Unshifted full-depth gears require at least 18 teeth to avoid undercut")
    if face_width_mm <= 0:
        raise ValueError("face_width_mm must be positive")
    rp = module * teeth / 2.0
    rf = rp - 1.25 * module
    if bore_mm <= 0 or bore_mm >= 2.0 * rf - 1.0:
        raise ValueError("bore leaves no web below the root circle")
    points = _involute_gear_outline(module, teeth, float(pressure_angle_deg))
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            Polygon(*points, align=None)
        extrude(amount=face_width_mm)
        Cylinder(radius=bore_mm / 2.0, height=face_width_mm,
                 align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    shape = bp.part
    tip_d = module * (teeth + 2)
    root_d = module * (teeth - 2.5)
    pid = f"spur-gear-iso-m{module:g}-{teeth}t-b{bore_mm:g}".replace(".", "p")
    return shape, {
        "part_id": pid,
        "name": f"Spur Gear ISO m{module:g} {teeth}T (Ø{bore_mm:g} mm Bore, {face_width_mm:g} mm Face)",
        "summary": f"ISO 53/54 involute spur gear, module {module:g} mm, {teeth} teeth, 20° pressure angle, tip Ø{tip_d:.2f} mm, root Ø{root_d:.2f} mm, Ø{bore_mm:g} mm bore.",
        "category": "motion",
        "subcategory": "spur_gear",
        "tags": ["gear", "spur-gear", "involute", f"m{module:g}".replace(".", "p"), f"{teeth}t", "motion"],
        "standards": ["ISO 53 basic rack profile", "ISO 54 spur gear modules"],
        "supplier": {"name": "Generic spur gear", "mpn": f"SG-ISO-M{module:g}-{teeth}T-B{bore_mm:g}",
                     "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": _KHK_GEAR,
                     "unit_price_usd_est": 5.0},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric",
                       "geometry_source": "PartSpec involute spur gear generator (build123d)",
                       "tolerance_mm": 0.05, "verified_at": utc_now_iso(),
                       "notes": f"Involute flanks from the ISO 53 rack: addendum {module:g} mm, dedendum {1.25 * module:g} mm. "
                                "Custom face width and bore. Layout only, not a generated root for manufacturing.",
                       "approximated_features": ["Sampled involute flanks and lands", "Root arc without cutter fillet"]},
        "frame": {"units": "mm", "handedness": "right",
                  "origin_definition": "Gear axis +Z, bottom face at Z=0",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 1),
                     "critical_protrusions": [{"name": "tip_diameter", "dimension_mm": round(tip_d, 2),
                                               "nominal_mm": round(tip_d, 2),
                                               "notes": "Outside diameter over the tooth tips"}]},
        "datums": {
            "mating_faces": [{"id": "bottom_face", "role": "thrust_seat", "origin_mm": [0.0, 0.0, 0.0],
                              "normal": [0.0, 0.0, -1.0], "notes": "Gear face; meshes in the XY plane."}],
            "mounting_holes": [],
            "ports_and_shafts": [{"id": "shaft_bore", "kind": "shaft_bore",
                                  "center_mm": [0.0, 0.0, round(face_width_mm / 2.0, 3)], "axis": [0.0, 0.0, 1.0],
                                  "diameter_mm": bore_mm, "length_mm": face_width_mm,
                                  "spec": f"Ø{bore_mm:g} mm through bore", "end": "through"}],
        },
        "keepout_zones": [],
        "parametric": {"generator": "spur_gear_iso",
                       "params": {"module": module, "teeth": teeth, "bore_mm": bore_mm,
                                  "face_width_mm": face_width_mm, "pressure_angle_deg": pressure_angle_deg}},
    }


# ---------------------------------------------------------------------------
# Couplings
# ---------------------------------------------------------------------------

# bore pair -> (OD, length)
RIGID_COUPLER_TABLE: dict[tuple[float, float], tuple[float, float]] = {
    (5.0, 5.0): (15.0, 22.0),
    (6.0, 8.0): (24.0, 35.0),
    (8.0, 8.0): (24.0, 35.0),
}


def _cut_clamp_stations(od: float, length: float, screw_offset: float) -> None:
    # ISO 4762 M2/M3 head pockets and normal clearance, with tap-drill
    # diameters on the opposite jaw. S is the X offset from the shaft axis.
    slot, pocket, clearance, tap, seat_y = (
        (0.5, 4.4, 2.4, 1.6, 2.0) if od == 15 else (0.8, 6.0, 3.4, 2.5, 2.8)
    )
    radius = od / 2
    # Both halves share a longitudinal slit. Leave the -X spine intact.
    with Locations((radius / 2, 0, length / 2)):
        Box(radius, slot, length, mode=Mode.SUBTRACT)
        Box(radius, od, slot, mode=Mode.SUBTRACT)
    for station in range(4):
        z = (station + 0.5) * length / 4
        for diameter, low, high in (
            (tap, -radius, 0), (clearance, 0, seat_y), (pocket, seat_y, radius)
        ):
            with Locations((screw_offset, (low + high) / 2, z)):
                Cylinder(diameter / 2, high - low, rotation=(90, 0, 0), mode=Mode.SUBTRACT)


def gen_rigid_coupler(bore_a_mm: float = 8.0, bore_b_mm: float = 8.0) -> tuple[Any, dict[str, Any]]:
    a, b = float(bore_a_mm), float(bore_b_mm)
    _require_finite(bore_a_mm=a, bore_b_mm=b)
    key = tuple(sorted((a, b)))
    if key not in RIGID_COUPLER_TABLE:
        raise ValueError(f"Unsupported rigid coupler bores {key}; choose {sorted(RIGID_COUPLER_TABLE)}")
    od, length = RIGID_COUPLER_TABLE[key]
    model = RIGID_MODELS[key]
    sections = [("shaft_bore", a, 0.0, length, "through")] if a == b else [
        ("bore_a", a, 0.0, 17.5, "Z=0 end"),
        ("bore_b", b, 17.5, 17.5, "Z=35 end"),
    ]
    clamp = key in CLAMP_SCREW_OFFSET
    approximations = ["OD end chamfers", "Screw axial positions", "Threads represented by tap drills"]
    if clamp:
        approximations.extend(["Slot width", "Clamp slit and cross-cut layout",
                               "Counterbore diameter and depth", "Screw clearance diameter"])
        retention = "Four M2 clamp holes" if od == 15 else "Four M3 clamp holes (2.5 mm hex hardware)"
        retention += " with counterbores and clamp slots"
    else:
        retention = "Four M4 set-screw holes in rows 90° apart"
    ports = []
    with BuildPart() as bp:
        Cylinder(radius=od / 2, height=length, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(bp.edges().filter_by(Plane.XY), length=0.3 if od == 15 else 0.5)
        for identifier, diameter, start, depth, end in sections:
            center = start + depth / 2
            with Locations((0, 0, center)):
                Cylinder(radius=diameter / 2, height=depth, mode=Mode.SUBTRACT)
            ports.append({"id": identifier, "kind": "shaft_bore", "center_mm": [0.0, 0.0, center],
                          "axis": [0.0, 0.0, 1.0], "diameter_mm": diameter, "length_mm": depth,
                          "spec": f"Ø{diameter:g} mm bore, {end}", "end": end})
        if clamp:
            _cut_clamp_stations(od, length, CLAMP_SCREW_OFFSET[key])
        else:
            # M4 × 0.7 tap drill from each outside surface into the shaft bore.
            for z in (length / 5, 4 * length / 5):
                with Locations((od / 4, 0, z)):
                    Cylinder(1.65, od / 2, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
                with Locations((0, od / 4, z)):
                    Cylinder(1.65, od / 2, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
    shape = bp.part
    pid = f"rigid-coupler-{a:g}x{b:g}".replace(".", "p")
    return shape, {
        "part_id": pid,
        "name": f"Ruland {model} rigid coupling",
        "summary": f"Ø{od:g} mm OD × {length:g} mm with Ø{a:g} and Ø{b:g} mm shaft interfaces. "
                   f"{retention}. Screws omitted.",
        "category": "motion",
        "subcategory": "shaft_coupler",
        "tags": ["coupler", "rigid-coupler", "shaft-coupling", "motion"],
        "standards": ["Ruland rigid coupling dimensions"],
        "supplier": {"name": "Ruland Manufacturing", "mpn": model,
                     "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": SPEC_RIGID_SOURCE[key],
                     "unit_price_usd_est": 20.0},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric",
                       "geometry_source": "PartSpec rigid coupling generator (build123d)",
                       "tolerance_mm": 0.05, "verified_at": utc_now_iso(),
                       "notes": "Ruland OD, length and bores. MCLX-8-6-F B1/B2 maximum shaft penetration is "
                                "17.5 mm per end. " + retention + ". Screws omitted.",
                       "approximated_features": approximations},
        "frame": {"units": "mm", "handedness": "right",
                  "origin_definition": "Coupling axis +Z, end face at Z=0",
                  "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 1),
                     "critical_protrusions": [{"name": "outside_diameter", "dimension_mm": od,
                                               "nominal_mm": od, "notes": "Rotating OD"}]},
        "datums": {
            "mating_faces": [{"id": "end_a", "role": "end_face", "origin_mm": [0.0, 0.0, 0.0],
                              "normal": [0.0, 0.0, -1.0], "notes": "Lower end."},
                             {"id": "end_b", "role": "end_face", "origin_mm": [0.0, 0.0, length],
                              "normal": [0.0, 0.0, 1.0], "notes": "Upper end."}],
            "mounting_holes": [],
            "ports_and_shafts": ports,
        },
        "keepout_zones": [],
        "parametric": {"generator": "rigid_coupler",
                       "params": {"bore_a_mm": a, "bore_b_mm": b}},
    }


# ---------------------------------------------------------------------------
# Spec tables (transcribed independently of the generator constants)
# ---------------------------------------------------------------------------

_YORK = "https://www.york-ind.com/York-Catalog.pdf"
_HTD_3M = "https://pfeiferindustries.com/documents/(3mm%20HTD)%20Timing%20Belt%20Pulley%20PD%20and%20OD.pdf"
_HTD_5M = "https://pfeiferindustries.com/documents/(5mm%20HTD)%20Timing%20Belt%20Pulley%20PD%20and%20OD.pdf"
_T25 = "https://pfeiferindustries.com/documents/(T2.5)%20Timing%20Belt%20Pulley%20PD%20and%20OD.pdf"
_T5 = "https://pfeiferindustries.com/documents/(T5)%20Timing%20Belt%20Pulley%20PD%20and%20OD.pdf"
_MXL = "https://grobinc.com/mxl"
_XL = "https://grobinc.com/xl"

PULLEY_SOURCES = {
    "GT2-2M": (_YORK, 25.4), "GT2-3M": (_YORK, 25.4),
    "HTD-3M": (_HTD_3M, 1.0), "HTD-5M": (_HTD_5M, 1.0),
    "T2.5": (_T25, 1.0), "T5": (_T5, 1.0),
    "MXL": (_MXL, 25.4), "XL": (_XL, 25.4),
}


def timing_pulley_spec(params: dict) -> PartSpec:
    profile = str(params["profile"]).upper()
    teeth = int(params["teeth"])
    bore = float(params["bore_mm"])
    od = _pulley_od_mm(profile, teeth)
    url, _ = PULLEY_SOURCES[profile]
    area = math.pi * (od ** 2 - bore ** 2) / 4
    page = 1
    if profile == "GT2-2M":
        area = Face(_gt2_stock_outline(teeth, od)).area - math.pi * bore ** 2 / 4
        page = 13 if teeth < 40 else 14
    if profile in _ISO5294:
        outline, _, od = _iso5294_outline(profile, teeth)
        area = Face(outline).area - math.pi * bore ** 2 / 4
        url = "https://preview.sist.si/sist-preview/56003/86677ea4519e4cecb685f0db6a2f74f6/ISO-5294-2012.pdf"
        page = 4
    if profile == "GT2-3M":
        page = 27 if teeth < 48 else 28
    return PartSpec((
        Dimension("outside diameter X", od, 0.05, url, page, ("bounds", "X")),
        Dimension("outside diameter Y", od, 0.05, url, page, ("bounds", "Y")),
    ), (
        Invariant(("bounds", "Z"), float(params["belt_width_mm"]), 0.02),
        Invariant(("inner_diameter", 0.5), bore, 0.02),
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("section_area", 0.5), area, 0.05),
    ))


_KHK_GEAR = "https://roymech.org/Useful_Tables/Drive/Gears.html"


def _involute_space_width(module: float, teeth: int, pressure_angle_deg: float) -> float:
    """Circular tooth-space width at the gate's mid radius for an involute gear.

    ISO 53 basic rack: the tooth thickness at radius r is
    r * (pi/z - 2 inv(alpha) + 2 inv(alpha_r)), with alpha_r = acos(rb/r) and
    rb = m z cos(alpha) / 2. A square tooth with the same tip, root and count
    is wider than this, so the row catches a tooth form that is not involute.
    """
    alpha = math.radians(pressure_angle_deg)
    r = module * (teeth - 0.25) / 2.0
    rb = module * teeth * math.cos(alpha) / 2.0
    alpha_r = math.acos(max(-1.0, min(1.0, rb / r)))
    return r * (math.pi / teeth - 2.0 * (math.tan(alpha) - alpha)
                + 2.0 * (math.tan(alpha_r) - alpha_r))


def spur_gear_spec(params: dict) -> PartSpec:
    m = float(params["module"])
    z = int(params["teeth"])
    bore = float(params["bore_mm"])
    width = float(params["face_width_mm"])
    dims = [Dimension("tooth count", z, 0, _KHK_GEAR, 1, ("tooth_count", 0.5))]
    tip_checks = []
    # A tooth crosses +X when z is even (one at 0 and one at 180), +Y when z is a
    # multiple of four. Otherwise the bounding box is smaller than the tip circle.
    if z % 2 == 0:
        tip_checks.append(Invariant(("bounds", "X"), m * (z + 2), 0.05))
    if z % 4 == 0:
        tip_checks.append(Invariant(("bounds", "Y"), m * (z + 2), 0.05))
    return PartSpec(tuple(dims), tuple(tip_checks) + (
        Invariant(("bounds", "Z"), width, 0.02),
        Invariant(("root_diameter", 0.5), m * (z - 2.5), 0.05),
        Invariant(("inner_diameter", 0.5), bore, 0.02),
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", 0.5), 1),
        Invariant(("tooth_count", 0.5), z),
        Invariant(("groove_width", 0.5),
                  _involute_space_width(m, z, float(params.get("pressure_angle_deg", 20.0))), 0.01),
    ))


SPEC_RIGID: dict[tuple[float, float], tuple[float, float]] = {
    (5.0, 5.0): (15.0, 22.0),
    (6.0, 8.0): (24.0, 35.0),
    (8.0, 8.0): (24.0, 35.0),
}
RIGID_MODELS = {(5.0, 5.0): "MCLX-5-5-F", (6.0, 8.0): "MCLX-8-6-F", (8.0, 8.0): "MSCX-8-8-F"}
CLAMP_SCREW_OFFSET = {(5.0, 5.0): 4.6, (6.0, 8.0): 9.0}
SPEC_RIGID_SOURCE: dict[tuple[float, float], str] = {
    (5.0, 5.0): "https://mt.rsdelivers.com/product/ruland/mclx-5-5-f/ruland-mclx-5-5-f-rigid-shaft-coupling-15-mm-od-nm/0591750",
    (6.0, 8.0): "https://www.rxelectronics.ee/datasheet/73/mclx-8-6-f.pdf",
    (8.0, 8.0): "https://rxelectronics.ee/datasheet/06/mscx-8-8-f.pdf",
}


def rigid_coupler_spec(params: dict) -> PartSpec:
    a = float(params["bore_a_mm"])
    b = float(params["bore_b_mm"])
    key = tuple(sorted((a, b)))
    od, length = SPEC_RIGID[key]
    url = SPEC_RIGID_SOURCE[key]
    dims = [
        Dimension("outside diameter X", od, 0.05, url, 1, ("bounds", "X")),
        Dimension("outside diameter Y", od, 0.05, url, 1, ("bounds", "Y")),
        Dimension("length", length, 0.05, url, 1, ("bounds", "Z")),
    ]
    clamp = key in CLAMP_SCREW_OFFSET
    if a == b:
        dims.append(Dimension("through bore", a, 0.02, url, 1, ("bore_diameter", "Z")))
    else:
        # The slit opens each bore. Measure across Y at X=0 on either side
        # of the step, where the shaft clearance is the bore diameter.
        dims.extend((
            Dimension("bore A", a, 0.02, url, 1, ("section_clearance", 0.25, "Y", 0)),
            Dimension("bore B", b, 0.02, url, 1, ("section_clearance", 0.75, "Y", 0)),
            Dimension("shaft penetration", 17.5, 0.02, url, 1, ("bore_depth", "Z")),
        ))
    return PartSpec(tuple(dims), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", 0.25), 0 if clamp else 1),
        Invariant(("inner_loops", 0.75), 0 if clamp else 1),
        Invariant(("bore_count", "Z"), 1 if a == b else 2),
        Invariant(("bore_count", "X"), 0 if clamp else 2),
        # Each clamp screw has three cylinders: pocket, clearance and tap.
        Invariant(("bore_count", "Y"), 12 if clamp else 2),
    ))


PULLEY_BORES: list[float] = [4.0, 5.0, 6.0, 6.35, 8.0, 10.0]
PULLEY_BELT_WIDTHS: list[int] = [6, 9, 15]


def timing_pulley_domain() -> dict:
    cases = []
    for profile, rows in PULLEY_PROFILES.items():
        for teeth in rows:
            od = _pulley_od_mm(profile, teeth)
            bores = [bore for bore in PULLEY_BORES if bore < od
                     and (profile != "GT2-2M" or _gt2_web(od, bore) >= 0.5)]
            cases.append({"profile": [profile], "teeth": [teeth], "bore_mm": bores,
                          "belt_width_mm": PULLEY_BELT_WIDTHS})
    return {"cases": cases, "source": "York, Pfeifer and Grob stock OD rows with custom bore and cut width."}

GENERATORS = {
    "timing_pulley_std": {
        "fn": gen_timing_pulley,
        "description": "GT2-2M, MXL and XL grooved pulley stock, smooth envelopes for other profiles, custom bore and cut width",
        "params": {"profile": sorted(PULLEY_PROFILES), "teeth": "int", "bore_mm": "float", "belt_width_mm": "float"},
        "fidelity": "envelope",
        "domain": timing_pulley_domain(),
    },
    "spur_gear_iso": {
        "fn": gen_spur_gear,
        "description": "ISO 53/54 involute spur gear, module 0.5–3 (custom teeth, bore, face width)",
        "params": {"module": list(ISO54_MODULES), "teeth": "int (>= 18)", "bore_mm": "float",
                   "face_width_mm": "float", "pressure_angle_deg": [20]},
        "fidelity": "detailed",
    },
    "rigid_coupler": {
        "fn": gen_rigid_coupler,
        "description": "Ruland rigid coupling with clamp slots and screw holes or radial set-screw holes, screws omitted",
        "params": {"bore_a_mm": "float", "bore_b_mm": "float"},
        "fidelity": "detailed",
        "domain": {"cases": [{"bore_a_mm": [5.0], "bore_b_mm": [5.0]},
                             {"bore_a_mm": [6.0], "bore_b_mm": [8.0]},
                             {"bore_a_mm": [8.0], "bore_b_mm": [8.0]}],
                   "source": "Ruland MCLX/MSCX stock bore pairs 5-5, 6-8 and 8-8 (MCLX-8-6-F)."},
    },
}

SPEC_TABLES = {
    "timing_pulley_std": timing_pulley_spec,
    "spur_gear_iso": spur_gear_spec,
    "rigid_coupler": rigid_coupler_spec,
}

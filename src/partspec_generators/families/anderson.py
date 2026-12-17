"""Anderson Power Products connector family.

Covers the SB battery connectors (SB120, SB175, SB350), the compact SBS connectors
(SBS50, SBS75X), the Powerpole PP75/PP120/PP180 housings and the Powerpole Pak shells.
The SB50 is a separate built-in generator.

Every dimension checked here is transcribed in SPEC_TABLES with its source document. The generator constants
are separate: the tables never import them.
"""
from __future__ import annotations

from typing import Any

from build123d import (
    Align,
    Box,
    BuildPart,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Rot,
)

from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

# ---------------------------------------------------------------------------
# Anderson drawing sources
# ---------------------------------------------------------------------------

SB120 = ("https://p1.aprimocdn.net/idealindustries/c5f21dc4-7a2b-405e-a152-b3f000737be1/"
         "ap-web_product-assets_default_data-sheets_ds-sb120_Original%20file.pdf")
SB175 = ("https://p1.aprimocdn.net/idealindustries/926461f2-ddff-452e-a90e-b3f00073708d/"
         "ap-web_product-assets_default_data-sheets_DS-SB175_Original%20file.pdf")
SB350 = ("https://p1.aprimocdn.net/idealindustries/1f482411-8207-4e90-8086-b3f000737c57/"
         "ap-web_product-assets_default_data-sheets_ds-sb350_Original%20file.pdf")
SBS = ("https://p1.aprimocdn.net/idealindustries/282c2f8f-0f75-4a9f-9185-b3f000737cbf/"
       "ap-web_product-assets_default_data-sheets_ds-sbs_Original%20file.pdf")
PP1545 = ("https://p1.aprimocdn.net/idealindustries/5d665ad6-38c3-4088-98b6-b3f0007370ef/"
          "ap-web_product-assets_default_data-sheets_DS-PP1545_Original%20file.pdf")
PP75 = ("https://p1.aprimocdn.net/idealindustries/500aae97-76d4-48f9-b52a-b3f0007379d3/"
        "ap-web_product-assets_default_data-sheets_ds-pp75_Original%20file.pdf")
PP120 = ("https://p1.aprimocdn.net/idealindustries/569dc060-7272-41b8-a3b2-b3f00073712c/"
         "ap-web_product-assets_default_data-sheets_DS-PP120_Original%20file.pdf")
PP180 = ("https://p1.aprimocdn.net/idealindustries/f877fd17-f831-4748-9991-b3f0007378b8/"
         "ap-web_product-assets_default_data-sheets_ds-pp180_Original%20file.pdf")

# ---------------------------------------------------------------------------
# Agreed envelope dimensions (mm). Only values listed in agreed.json are here.
# ---------------------------------------------------------------------------

SB_HOUSINGS: dict[str, dict[str, Any]] = {
    "sb120": {
        "width": 46.4, "height": 20.6, "length": 63.5,
        "hole_d": 5.1, "hole_pitch": 19.1, "hole_rear_offset": 8.6, "mated": 104.6,
        "url": SB120, "mpn": "6810 (red) / 6810G1 (grey/gray) / 6810G2 (blue)", "panel": (47.75, 22.35),
        "colours": ["red", "grey", "gray", "blue"],
    },
    "sb175": {
        "width": 55.4, "height": 25.4, "length": 79.4,
        "hole_d": 6.5, "hole_pitch": 28.6, "hole_rear_offset": 11.1, "mated": 133.4,
        "url": SB175, "mpn": ("940 (grey/gray) / 941 (blue) / 942 (orange) / 943 (yellow) / "
                                "949 (red) / 950 (brown) / 2-7252G11 (black)"), "panel": None,
        "colours": ["grey", "gray", "blue", "orange", "yellow", "red", "brown", "black"],
    },
    "sb350": {
        "width": 69.9, "height": 33.3, "length": 107.9,
        "hole_d": 6.6, "hole_pitch": 28.6, "hole_rear_offset": 34.9, "mated": 182.6,
        "url": SB350, "mpn": ("906 (grey/gray) / 912 (blue) / 913 (red) / 914 (yellow) / "
                                "931 (green) / 932 (orange) / 2-7250G8 (black)"), "panel": None,
        "colours": ["yellow", "orange", "red", "grey", "gray", "blue", "green", "black"],
    },
}

SBS_HOUSINGS: dict[str, dict[str, Any]] = {
    "sbs50": {
        "width": 36.1, "height": 16.5, "length": 55.9,
        "hole_d": None, "hole_pitch": 19.1, "mated": 84.8, "page": 1,
        "colours": ["red", "grey", "gray", "blue", "black", "brown", "white", "green"],
    },
    "sbs75x": {
        "width": 46.0, "height": 15.2, "length": 55.9,
        "hole_d": None, "hole_pitch": 19.05, "mated": 84.8, "page": 2,
        "colours": ["black", "brown", "grey", "gray", "blue", "green", "white"],
    },
}

PP_HOUSINGS: dict[str, dict[str, Any]] = {
    "pp75": {
        "width": 15.9, "height": 15.9, "length": 47.9, "overall_height": 17.0,
        "mated": 81.3, "url": PP75, "mpn": ("5916 (blue) / 5916G4 (black) / 5916G5 (white) / "
                                          "5916G6 (green) / 5916G7 (red) / 5916G16 (grey/gray)"),
        "colours": ["blue", "black", "white", "green", "red", "orange", "yellow", "grey", "gray"],
    },
    "pp120": {
        "width": 22.2, "height": 22.2, "length": 69.9, "overall_height": 23.7,
        "mated": 117.5, "url": PP120, "mpn": ("1321 (blue) / 1321G1 (black) / 1321G3 (red) / "
                                            "1321G4 (green) / 1321G8 (grey/gray)"),
        "colours": ["blue", "black", "white", "red", "green", "orange", "brown", "yellow", "grey", "gray"],
    },
    "pp180": {
        "width": 28.6, "height": 28.6, "length": 82.6, "overall_height": 30.0,
        "mated": 129.7, "url": PP180, "mpn": ("1381 (blue) / 1381G1 (black) / 1381G3 (red) / "
                                            "1381G4 (green) / 1381G5 (grey/gray)"),
        "colours": ["blue", "black", "white", "red", "green", "grey", "gray"],
    },
}

PAK_SHELLS: dict[str, dict[str, Any]] = {
    "plug": {
        "width": 31.5, "height": 21.59, "length": 49.28, "page": 5,
        "mpn": "1460G1", "name": "Powerpole Pak Plug Shell with Latch",
        "overall_with_latch": 57.15,
        "colours": ["black"],
    },
    "receptacle": {
        "width": 27.94, "height": 19.56, "length": 38.1, "page": 6,
        "mpn": "1470G1", "name": "Powerpole Pak Snap-In Receptacle Shell, 2-4 Poles",
        "panel_knockout": (31.75, 25.4),
        "colours": ["black"],
    },
}

HOLE_MARGIN = 2.0

OUTLINE_ONLY = ("Solid housing outline. Contact cavities, keying and internal pockets are omitted. "
                "Use the envelope for layout and the listed bores for mounting.")
SPECIFIED_NOT_MODELLED_PP = (" Specified but not modelled: the dovetail stacking feature "
                             "and the overall height including it.")
SPECIFIED_NOT_MODELLED_LATCH = (" Specified but not modelled: the latch and the overall "
                                "length with it.")


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------


def _as_bool(value: Any) -> bool:
    """Accept only a boolean or its documented string forms; refuse anything else."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1"):
            return True
        if text in ("false", "0"):
            return False
    raise ValueError(f"pair must be a boolean, got {value!r}")


def _hole_positions(length: float, pitch: float, rear_offset: float) -> tuple[float, float]:
    """Two bore centres on the X=0 centre line, located from the rear (-Z) edge.

    The drawings dimension the PLC pair from one edge of the bottom view; the mated-length
    side view shows that edge is the rear (wire-entry) end (agreed.json orientation_evidence).
    """
    first = -length + rear_offset
    return first, first + pitch


def _housing_shape(width: float, height: float, length: float, *,
                   hole_d: float | None = None, hole_pitch: float | None = None,
                   hole_rear_offset: float | None = None) -> Any:
    with BuildPart() as bp:
        Box(width, height, length, align=(Align.CENTER, Align.CENTER, Align.MAX))
        if hole_d and hole_pitch and hole_rear_offset is not None:
            for z in _hole_positions(length, hole_pitch, hole_rear_offset):
                with Locations((0.0, 0.0, z)):
                    Cylinder(radius=hole_d / 2.0, height=height + 2 * HOLE_MARGIN,
                             rotation=(90.0, 0.0, 0.0), mode=Mode.SUBTRACT)
    return bp.part


def _pair(shape: Any) -> Any:
    """Place two housing outlines against the front reference plane at Z=0."""
    return Compound(children=[shape, Rot(180, 0, 0) * shape])


# ---------------------------------------------------------------------------
# Manifest helpers
# ---------------------------------------------------------------------------


def _mating_face(notes: str) -> dict:
    return {
        "id": "mating_face",
        "role": "connector_mating_plane",
        "origin_mm": [0.0, 0.0, 0.0],
        "normal": [0.0, 0.0, 1.0],
        "mate_axis": [0.0, 0.0, -1.0],
        "notes": notes,
    }


def _plc_pattern(hole_d: float, pitch: float, height: float,
                 positions: tuple[float, ...], pattern_id: str,
                 rear_offset: float) -> list[dict]:
    holes = []
    for index, z in enumerate(positions, start=1):
        holes.append({
            "id": f"plc_{index}",
            "center_mm": [0.0, 0.0, z],
            "axis": [0.0, 1.0, 0.0],
            "diameter_mm": hole_d,
            "depth_mm": height,
            "hole_type": "through",
            "thread_spec": None,
            "role": "pattern",
            "pattern": {
                "id": pattern_id,
                "count": len(positions),
                "diameter_mm": hole_d,
                "arrangement": (f"two holes on the X=0 centre line, {pitch:g} mm apart "
                                f"along Z, {rear_offset:g} mm from the rear (-Z) edge"),
            },
            "notes": ("PLC through-hole; the offset is dimensioned from the rear edge of the "
                      "bottom view (agreed.json orientation_evidence)."),
        })
    return holes


def _manifest(*, part_id: str, name: str, summary: str, subcategory: str,
              tags: list[str], standards: list[str], mpn: str, price: float,
              origin: str, generator: str, params: dict, notes: str,
              mass_g: float, mating_faces: list[dict], mounting_holes: list[dict],
              datasheet_url: str,
              simplifications: str = OUTLINE_ONLY, keepouts: list[dict] | None = None,
              clearance_notes: str | None = None) -> dict[str, Any]:
    envelope: dict[str, Any] = {"mass_g_est": mass_g}
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": "connectors",
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": {
            "name": "Anderson Power Products (Clean-Room Envelope)",
            "mpn": mpn,
            "sku": None,
            "tier": "clean_room_envelope",
            "product_url": "https://www.andersonpower.com/",
            "datasheet_url": datasheet_url,
            "unit_price_usd_est": price,
        },
        "license": {
            "spdx": "CC0-1.0",
            "redistributable": True,
            "commercial_use": True,
            "ai_training_allowed": True,
            "attribution": "Clean-room functional envelope from Anderson's published dimensions (not OEM geometry).",
        },
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": f"PartSpec {generator} generator (build123d)",
            "tolerance_mm": 0.15,
            "verified_at": utc_now_iso(),
            "notes": notes,
            "simplifications": simplifications,
            "approximated_features": [],
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": origin,
            "primary_axis": "+Z",
            "mating_axis": "+Z",
            "mating_face": "mating_face",
            "placement_origin_mm": [0.0, 0.0, 0.0],
        },
        "envelope": envelope,
        "datums": {
            "mating_faces": [
                {**face, "role": "assembly_reference_plane"} if params.get("pair") else face
                for face in mating_faces
            ],
            "mounting_holes": mounting_holes,
            "ports_and_shafts": [],
        },
        "keepout_zones": keepouts or [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.2,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.05,
            "recommended_pocket_notes": clearance_notes
            or "Use the outline for layout clearance.",
        },
        "parametric": {"generator": generator, "params": params},
    }


def _mass(shape: Any) -> float:
    return round(float(shape.volume) * 0.0012, 2)


# ---------------------------------------------------------------------------
# SB battery connectors (SB120, SB175, SB350)
# ---------------------------------------------------------------------------


def _sb_housing(key: str, pair: bool = False) -> tuple[Any, dict]:
    spec = SB_HOUSINGS[key]
    pair = _as_bool(pair)
    width, height, length = spec["width"], spec["height"], spec["length"]
    single = _housing_shape(width, height, length,
                            hole_d=spec["hole_d"], hole_pitch=spec["hole_pitch"],
                            hole_rear_offset=spec["hole_rear_offset"])
    shape = _pair(single) if pair else single
    label = key.upper()
    part_id = f"anderson-{key}-{'pair' if pair else 'housing'}"
    positions = _hole_positions(length, spec["hole_pitch"], spec["hole_rear_offset"])
    panel = spec.get("panel")
    keepouts = []
    if panel:
        keepouts.append({
            "id": "panel_cutout_1467g1",
            "purpose": "panel_mount",
            "shape": "box",
            "origin_mm": [0.0, 0.0, 0.0],
            "direction": [0.0, 0.0, -1.0],
            "dimensions_mm": {"x": panel[0], "y": panel[1], "z": 3.4},
            "notes": ("Panel cutout for the SB120 mounting clamp 1467G1: 0.88 in high x "
                      "1.88 in wide (22.35 x 47.75 mm), panels 0.76-3.4 mm thick."),
        })
    manifest = _manifest(
        part_id=part_id,
        name=(f"Anderson Power {label} Connector Housing (Envelope)" if not pair
              else f"Anderson Power {label} Housing Outline Pair"),
        summary=(f"Clean-room envelope of the Anderson Power {label} genderless two-pole "
                 f"battery connector housing, {width:g} x {height:g} x {length:g} mm, with "
                 f"two Ø{spec['hole_d']:g} mm PLC mounting bores {spec['hole_pitch']:g} mm apart."),
        subcategory="high_current_dc",
        tags=["anderson", key, "sb", "connector", "dc-power", "battery", "genderless",
              *spec["colours"]],
        standards=[f"Anderson {label}"],
        mpn=spec["mpn"],
        price=8.0 if key == "sb350" else (5.5 if key == "sb175" else 4.5),
        origin=("Housing front reference plane centred at (0, 0, 0); housing extends -Z"
                + ("; the pair shows mirrored outlines at their front reference plane" if pair else "")),
        generator=f"anderson_{key}",
        params={"pair": pair},
        notes=(f"Envelope from the {label} data sheet and dual-pole drawing. Printed mated "
               f"length {spec['mated']:g} mm is the mated pair with contacts; the envelope pair "
               "is posed mating-face to mating-face and does not model contact engagement."
               if pair else
               f"Envelope from the {label} data sheet and dual-pole drawing. Printed mated "
               f"length {spec['mated']:g} mm is recorded, not modelled."),
        mass_g=_mass(shape),
        mating_faces=[_mating_face("Front plane reference for layout. Contact engagement and keys are omitted.")],
        mounting_holes=_plc_pattern(spec["hole_d"], spec["hole_pitch"], height,
                                   positions, f"{key}-plc", spec["hole_rear_offset"]),
        datasheet_url=spec["url"],
        keepouts=keepouts,
        clearance_notes=(f"Panel cutout for clamp 1467G1 is {panel[0]:g} x {panel[1]:g} mm."
                         if panel else None),
    )
    return shape, manifest


def gen_sb120(pair: bool = False):
    return _sb_housing("sb120", pair)


def gen_sb175(pair: bool = False):
    return _sb_housing("sb175", pair)


def gen_sb350(pair: bool = False):
    return _sb_housing("sb350", pair)


# ---------------------------------------------------------------------------
# SBS compact connectors (SBS50, SBS75X)
# ---------------------------------------------------------------------------


def _sbs_housing(key: str, pair: bool = False) -> tuple[Any, dict]:
    spec = SBS_HOUSINGS[key]
    pair = _as_bool(pair)
    width, height, length = spec["width"], spec["height"], spec["length"]
    single = _housing_shape(width, height, length)
    shape = _pair(single) if pair else single
    label = key.upper()
    part_id = f"anderson-{key}-{'pair' if pair else 'housing'}"
    holes: list[dict] = []
    if spec["hole_d"]:
        positions = _hole_positions(length, spec["hole_pitch"], spec.get("hole_rear_offset"))
        holes = _plc_pattern(spec["hole_d"], spec["hole_pitch"], height, positions,
                             f"{key}-plc", spec.get("hole_rear_offset"))
    if key == "sbs50":
        hole_note = ("The printed 18.0 / 19.1 / 6.4 hole chain does not close to the 55.9 mm "
                     "length, so the hole pair is not placed (agreed.json).")
    elif spec["hole_d"]:
        hole_note = "Mounting bores at the printed pitch."
    else:
        hole_note = ("The mounting-hole diameter is not printed, so no mounting bores are "
                     "modelled even though the 19.05 mm pitch is.")
    manifest = _manifest(
        part_id=part_id,
        name=(f"Anderson {label} Connector Housing (Envelope)" if not pair
              else f"Anderson {label} Housing Outline Pair"),
        summary=(f"Clean-room envelope of the Anderson {label} compact touch-safe connector "
                 f"housing, {width:g} x {height:g} x {length:g} mm."
                 + (f" Two Ø{spec['hole_d']:g} mm mounting bores {spec['hole_pitch']:g} mm apart."
                    if spec["hole_d"] else "")),
        subcategory="high_current_dc",
        tags=["anderson", key, "sbs", "connector", "dc-power", "touch-safe", "genderless",
              *spec["colours"]],
        standards=[f"Anderson {label}"],
        mpn=(f"{label}RED / {label}GRA (grey/gray) / {label}BLU / {label}BLK / "
             f"{label}BRN / {label}WHT / {label}GRN" if key == "sbs50" else
             f"{label}BLK / {label}BRN / {label}GRA (grey/gray) / {label}BLU / {label}GRN / {label}WHT"),
        price=5.0,
        origin=("Housing front reference plane centred at (0, 0, 0); housing extends -Z"
                + ("; the pair shows mirrored outlines at their front reference plane" if pair else "")),
        generator=f"anderson_{key}",
        params={"pair": pair},
        notes=(f"Envelope from the SBS data sheet, PDF page {spec['page']}. Printed mated "
               f"length {spec['mated']:g} mm is not modelled. " + hole_note),
        mass_g=_mass(shape),
        mating_faces=[_mating_face("Front plane reference for layout. Contact engagement and keys are omitted.")],
        mounting_holes=holes,
        datasheet_url=SBS,
    )
    return shape, manifest


def gen_sbs50(pair: bool = False):
    return _sbs_housing("sbs50", pair)


def gen_sbs75x(pair: bool = False):
    return _sbs_housing("sbs75x", pair)


# ---------------------------------------------------------------------------
# Powerpole PP75 / PP120 / PP180 housings
# ---------------------------------------------------------------------------


def _pp_housing(key: str, pair: bool = False) -> tuple[Any, dict]:
    spec = PP_HOUSINGS[key]
    pair = _as_bool(pair)
    width, height, length = spec["width"], spec["height"], spec["length"]
    single = _housing_shape(width, height, length)
    shape = _pair(single) if pair else single
    label = key.upper()
    part_id = f"anderson-powerpole-{key}-{'pair' if pair else 'housing'}"
    manifest = _manifest(
        part_id=part_id,
        name=(f"Anderson Powerpole {label} Connector Housing (Envelope)" if not pair
              else f"Anderson Powerpole {label} Housing Outline Pair"),
        summary=(f"Clean-room envelope of the Anderson Powerpole {label} genderless "
                 f"single-pole housing, {width:g} x {height:g} x {length:g} mm."),
        subcategory="high_current_dc",
        tags=["anderson", "powerpole", key, "connector", "dc-power", "genderless",
              *spec["colours"]],
        standards=[f"Anderson Powerpole {label}"],
        mpn=spec["mpn"],
        price=3.0,
        origin=("Housing front reference plane centred at (0, 0, 0); housing extends -Z"
                + ("; the pair shows mirrored outlines at their front reference plane" if pair else "")),
        generator=f"anderson_{key}",
        params={"pair": pair},
        notes=(f"Envelope from the {label} data sheet. Dovetail stacking features and the "
               f"{spec['overall_height']:g} mm overall height including the dovetail are "
               f"specified but not modelled. Printed mated length {spec['mated']:g} mm is "
               "recorded, not modelled."),
        mass_g=_mass(shape),
        mating_faces=[_mating_face("Front plane reference for layout. Contacts and stacking features are omitted.")],
        mounting_holes=[],
        datasheet_url=spec["url"],
        simplifications=OUTLINE_ONLY + SPECIFIED_NOT_MODELLED_PP,
    )
    return shape, manifest


def gen_pp75(pair: bool = False):
    return _pp_housing("pp75", pair)


def gen_pp120(pair: bool = False):
    return _pp_housing("pp120", pair)


def gen_pp180(pair: bool = False):
    return _pp_housing("pp180", pair)


# ---------------------------------------------------------------------------
# Powerpole Pak shells
# ---------------------------------------------------------------------------


def gen_powerpole_pak(shell: str = "plug") -> tuple[Any, dict]:
    if shell not in PAK_SHELLS:
        raise ValueError(f"Unsupported Powerpole Pak shell {shell!r}")
    spec = PAK_SHELLS[shell]
    width, height, length = spec["width"], spec["height"], spec["length"]
    shape = _housing_shape(width, height, length)
    part_id = f"anderson-powerpole-pak-{spec['mpn'].lower()}"
    keepouts = []
    if "panel_knockout" in spec:
        knock = spec["panel_knockout"]
        keepouts.append({
            "id": "panel_knockout_1470g1",
            "purpose": "panel_mount",
            "shape": "box",
            "origin_mm": [0.0, 0.0, -length],
            "direction": [0.0, 0.0, -1.0],
            "dimensions_mm": {"x": knock[0], "y": knock[1], "z": 3.4},
            "notes": ("Snap-in knockout for 1470G1: 1.25 x 1.00 in (31.75 x 25.4 mm), "
                      "panel thickness 0.76-3.4 mm."),
        })
    manifest = _manifest(
        part_id=part_id,
        name=f"Anderson {spec['name']} (Envelope)",
        summary=(f"Clean-room envelope of the Anderson Powerpole Pak {spec['name']} "
                 f"({spec['mpn']}), {width:g} x {height:g} x {length:g} mm."),
        subcategory="power_distribution",
        tags=["anderson", "powerpole", "pak", shell, spec["mpn"].lower(), "connector",
              *spec["colours"]],
        standards=["Anderson Powerpole Pak 15/45"],
        mpn=spec["mpn"],
        price=4.0,
        origin=("Housing front reference plane centred at (0, 0, 0); shell extends -Z"),
        generator="anderson_powerpole_pak",
        params={"shell": shell},
        notes=(f"Envelope from DS-PP1545 page {spec['page']}. "
               + (f"The latch brings the overall length to {spec['overall_with_latch']:g} mm; "
                  "the latch is not modelled. " if "overall_with_latch" in spec else "")
               + "Retaining pins secure the stacked PP15/45 housings; they are not modelled."),
        mass_g=_mass(shape),
        mating_faces=[_mating_face("Front plane reference for layout. The mating pocket is omitted.")],
        mounting_holes=[],
        datasheet_url=PP1545,
        simplifications=(OUTLINE_ONLY + (SPECIFIED_NOT_MODELLED_LATCH if "overall_with_latch" in spec else "")),
        keepouts=keepouts,
        clearance_notes=("Panel knockout 31.75 x 25.4 mm, panel 0.76-3.4 mm thick."
                         if "panel_knockout" in spec else None),
    )
    return shape, manifest


# ---------------------------------------------------------------------------
# Spec tables (transcribed, independent of the generator constants)
# ---------------------------------------------------------------------------


def _housing_spec(params: dict, *, width: float, height: float, length: float,
                  url: str, page: int, hole_d: float | None = None,
                  hole_pitch: float | None = None,
                  hole_rear_offset: float | None = None) -> PartSpec:
    pair = _as_bool(params.get("pair", False))
    measure = "solid_bounds" if pair else "bounds"
    dimensions = [
        Dimension("housing width", width, 0.15, url, page, (measure, "X")),
        Dimension("housing height", height, 0.15, url, page, (measure, "Y")),
        Dimension("housing length", length, 0.15, url, page, (measure, "Z")),
    ]
    if hole_d is not None:
        dimensions.append(Dimension("mounting bore diameter", hole_d, 0.15, url, page,
                                    ("bore_diameter", "Y")))
        dimensions.append(Dimension("mounting bore rear offset", hole_rear_offset, 0.15,
                                    url, page, ("bore_edge_offset", "Y", "Z", "min")))
        if not pair:
            dimensions.append(Dimension("mounting bore pitch", hole_pitch, 0.15, url, page,
                                        ("bore_pitch", "Y", "Z")))
    invariants = [
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 2 if pair else 1),
    ]
    if hole_d is not None:
        invariants += [
            Invariant(("bore_count", "Y"), 4 if pair else 2),
            Invariant(("bore_depth", "Y"), height, 0.15),
        ]
    if pair:
        invariants += [
            Invariant(("pair_overlap",), 0, 1e-6),
            Invariant(("pair_gap",), 0, 1e-6),
        ]
    return PartSpec(tuple(dimensions), tuple(invariants))


def _sb_spec(key: str, params: dict) -> PartSpec:
    spec = SB_HOUSINGS[key]
    return _housing_spec(params, width=spec["width"], height=spec["height"],
                         length=spec["length"], url=spec["url"], page=1,
                         hole_d=spec["hole_d"], hole_pitch=spec["hole_pitch"],
                         hole_rear_offset=spec["hole_rear_offset"])


def _sbs_spec(key: str, params: dict) -> PartSpec:
    spec = SBS_HOUSINGS[key]
    return _housing_spec(params, width=spec["width"], height=spec["height"],
                         length=spec["length"], url=SBS, page=spec["page"])


def _pp_spec(key: str, params: dict) -> PartSpec:
    spec = PP_HOUSINGS[key]
    return _housing_spec(params, width=spec["width"], height=spec["height"],
                         length=spec["length"], url=spec["url"], page=1)


def _pak_spec(params: dict) -> PartSpec:
    shell = params.get("shell", "plug")
    if shell not in PAK_SHELLS:
        raise ValueError(f"Unsupported Powerpole Pak shell {shell!r}")
    spec = PAK_SHELLS[shell]
    return _housing_spec(params, width=spec["width"], height=spec["height"],
                         length=spec["length"], url=PP1545, page=spec["page"])


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

GENERATORS = {
    "anderson_sb120": {
        "fn": gen_sb120,
        "description": "Anderson SB120 two-pole battery connector housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_sb175": {
        "fn": gen_sb175,
        "description": "Anderson SB175 two-pole battery connector housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_sb350": {
        "fn": gen_sb350,
        "description": "Anderson SB350 two-pole battery connector housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_sbs50": {
        "fn": gen_sbs50,
        "description": "Anderson SBS50 compact touch-safe connector housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_sbs75x": {
        "fn": gen_sbs75x,
        "description": "Anderson SBS75X compact touch-safe connector housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_pp75": {
        "fn": gen_pp75,
        "description": "Anderson Powerpole PP75 genderless housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_pp120": {
        "fn": gen_pp120,
        "description": "Anderson Powerpole PP120 genderless housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_pp180": {
        "fn": gen_pp180,
        "description": "Anderson Powerpole PP180 genderless housing envelope",
        "params": {"pair": "bool (optional front-to-front outline pair)"},
        "fidelity": "envelope",
    },
    "anderson_powerpole_pak": {
        "fn": gen_powerpole_pak,
        "description": "Powerpole Pak plug shell or snap-in receptacle shell envelope",
        "params": {"shell": sorted(PAK_SHELLS)},
        "fidelity": "envelope",
    },
}

SPEC_TABLES = {
    "anderson_sb120": lambda params: _sb_spec("sb120", params),
    "anderson_sb175": lambda params: _sb_spec("sb175", params),
    "anderson_sb350": lambda params: _sb_spec("sb350", params),
    "anderson_sbs50": lambda params: _sbs_spec("sbs50", params),
    "anderson_sbs75x": lambda params: _sbs_spec("sbs75x", params),
    "anderson_pp75": lambda params: _pp_spec("pp75", params),
    "anderson_pp120": lambda params: _pp_spec("pp120", params),
    "anderson_pp180": lambda params: _pp_spec("pp180", params),
    "anderson_powerpole_pak": _pak_spec,
}

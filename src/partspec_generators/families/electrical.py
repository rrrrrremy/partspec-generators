"""Electrical family: DIN rail, blade and cartridge fuses.

Every dimension checked here is transcribed in SPEC_TABLES with its source document.
The generator constants are separate: the tables never import them.
"""
from __future__ import annotations

import math
from typing import Any, NamedTuple

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polygon,
    SlotOverall,
    extrude,
    fillet,
)

from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------

RTECH_5X20 = "https://static.rapidonline.com/pdf/597239_v1.pdf"
LF_ATO = ("http://web.archive.org/web/20251008181718id_/https://www.littelfuse.com/"
          "assetdocs/littelfuse-datasheet-ato?assetguid=bba6ed2a-96e5-4b07-ab5d-0e8d267c0bd1")
LF_MICRO2 = ("https://www.littelfuse.com/assetdocs/littelfuse-datasheet-327-micro2"
             "?assetguid=a43b3ed7-5f7d-40ea-888f-4a2d42aeebe8")
LF_MICRO3 = ("https://www.littelfuse.com/assetdocs/littelfuse-datasheet-micro3"
             "?assetguid=576aad81-c744-49f8-a865-1abea020c6a9")
LF_MINI = ("http://web.archive.org/web/20260412223131id_/https://www.littelfuse.com/"
           "assetdocs/littelfuse_datasheet_297_mini32v.pdf"
           "?assetguid=42c9dd21-a88e-4328-8e67-2f832444faf1")
LF_MAXI = ("http://web.archive.org/web/20251119051625id_/https://www.littelfuse.com/"
           "assetdocs/littelfuse-datasheet-299-maxi32v"
           "?assetguid=68B8BBE8-3E51-4C7B-BBDA-3C71667F75F3")
IEC60127_2 = "https://webstore.iec.ch/en/publication/67623"
SCHURTER_5X20 = "https://www.schurter.com/en/datasheet/typ_fst_5x20.pdf"
SCHURTER_6X32 = "https://www.schurter.com/en/datasheet/typ_SHF_6.3x32.pdf"

# ---------------------------------------------------------------------------
# Manifest helper
# ---------------------------------------------------------------------------


def _license(attribute: str = "Generated from public engineering standards by PartSpec.") -> dict:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": attribute,
    }


def _manifest(*, part_id: str, name: str, summary: str, category: str, subcategory: str,
              tags: list[str], standards: list[str], supplier: str, mpn: str,
              supplier_tier: str, price: float | None, notes: str, origin: str,
              generator: str, params: dict, primary_axis: str = "+Z",
              mass_g: float | None = None, ports: list[dict] | None = None,
              keepouts: list[dict] | None = None, clearance_notes: str | None = None,
              fidelity_note: str | None = None) -> dict[str, Any]:
    prov = {
        "verification_tier": "standard_parametric",
        "geometry_source": f"PartSpec {generator} generator",
        "tolerance_mm": 0.2,
        "verified_at": utc_now_iso(),
        "notes": notes,
    }
    if fidelity_note:
        prov["simplifications"] = fidelity_note
    env: dict[str, Any] = {}
    if mass_g is not None:
        env["mass_g_est"] = mass_g
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": category,
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": {
            "name": supplier, "mpn": mpn, "sku": None, "tier": supplier_tier,
            "product_url": None, "datasheet_url": None, "unit_price_usd_est": price,
        },
        "license": _license(f"{summary} Clean-room functional envelope."),
        "provenance": prov,
        "frame": {
            "units": "mm", "handedness": "right", "origin_definition": origin,
            "primary_axis": primary_axis,
        },
        "envelope": env,
        "datums": {
            "mating_faces": [],
            "mounting_holes": [],
            "ports_and_shafts": ports or [],
        },
        "keepout_zones": keepouts or [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.05,
            "recommended_pocket_notes": clearance_notes or "Use the published envelope for panel pockets.",
        },
        "parametric": {"generator": generator, "params": params},
    }


def _closed() -> tuple[Invariant, ...]:
    return Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1)


# ---------------------------------------------------------------------------
# DIN rail (EN 60715 / IEC 60715)
# ---------------------------------------------------------------------------

class _Rail(NamedTuple):
    width: float
    height: float
    web_span: float  # across the outside faces
    thickness: float
    radius: float  # inside bend
    slot_length: float
    slot_width: float
    pitch: float
    drawing: str
    page: int


DIN_RAIL = {
    "ts35-7.5": _Rail(35, 7.5, 27, 1, 0.8, 15, 6.2, 25,
                      "https://pdf2.datasheet.su/phoenix%20contact/1207640.pdf", 4),
    "ts35-15": _Rail(35, 15, 27, 1.5, 1.25, 15, 6.2, 25,
                     "https://pdf2.datasheet.su/phoenix%20contact/1201730.pdf", 2),
    "ts15-5.5": _Rail(15, 5.5, 10.5, 1, 0.5, 12.2, 4.2, 20,
                      "https://uploadcdn.oneyac.com/attachments/files/brand_pdf/phoenix/17/7E/1207644.pdf", 2),
}


def _slot_count(rail: _Rail, length: float) -> int:
    # Leave at least 5 mm of uncut stock beyond both rounded ends.
    return max(0, 1 + math.floor((length - (rail.slot_length + 10)) / rail.pitch))


def _rail_shape(rail: _Rail, length: float, count: int):
    tip, web = rail.width / 2, rail.web_span / 2
    h, t, r = rail.height, rail.thickness, rail.radius
    with BuildPart() as part:
        with BuildSketch(Plane.XZ.offset(-length / 2)) as section:
            right = [(web, 0), (web, h - t), (tip, h - t), (tip, h),
                     (web - t, h), (web - t, t)]
            Polygon(*right, *((-x, z) for x, z in reversed(right)), align=None)
            # Concentric quarter circles preserve the gauge through each fold.
            for radius, corners in ((r, (right[1], right[5])), (r + t, (right[0], right[4]))):
                fillet([v for v in section.vertices() if (abs(v.X), v.Y) in corners], radius)
        extrude(amount=length)
        if count:
            with BuildSketch(Plane.XY):
                with Locations(*[(0, (i - (count - 1) / 2) * rail.pitch) for i in range(count)]):
                    SlotOverall(rail.slot_length, rail.slot_width, rotation=90)
            extrude(amount=t, mode=Mode.SUBTRACT)
    return part.part


def gen_din_rail(profile: str = "ts35-7.5", length_mm: float = 1000.0,
                 slotted: bool = False) -> tuple[Any, dict]:
    if not isinstance(slotted, bool):
        raise ValueError("slotted must be a boolean")
    if profile not in DIN_RAIL:
        raise ValueError(f"Unsupported DIN rail profile {profile!r}")
    try:
        length = float(length_mm)
    except (TypeError, ValueError):
        raise ValueError(f"length_mm must be a number, got {length_mm!r}") from None
    if not math.isfinite(length) or length <= 0 or length > 2000:
        raise ValueError(f"length_mm must be finite and in (0, 2000] mm, got {length_mm!r}")
    rail = DIN_RAIL[profile]
    count = _slot_count(rail, length) if slotted else 0
    shape = _rail_shape(rail, length, count)
    variant = " PERF" if slotted else ""
    label = {"ts35-7.5": "TS35x7.5", "ts35-15": "TS35x15", "ts15-5.5": "TS15x5.5"}[profile]
    pid = f"din-rail-{profile}-l{int(round(length))}" + ("-perf" if slotted else "")
    manifest = _manifest(
        part_id=pid,
        name=f"DIN Rail {label}{variant}, {length:g} mm",
        summary=f"EN 60715 {label}{variant} top-hat DIN rail, {length:g} mm long.",
        category="machine_parts", subcategory="din_rail",
        tags=["din-rail", "top-hat", "en 60715", "iec 60715", profile.split("-")[0], profile],
        standards=["EN 60715 / IEC 60715"],
        supplier="Generic DIN rail (clean-room standard profile)", mpn=label + variant,
        supplier_tier="open_standard", price=3.0,
        notes=(f"Phoenix Contact PERF drawing {rail.drawing}#page={rail.page}. "
               f"Outside web span {rail.web_span:g} mm, sheet {rail.thickness:g} mm. "
               f"{count} centered slots."),
        origin="Back face on Z=0, rail runs along Y, centred on Y=0 and X=0",
        generator="din_rail", params={"profile": profile, "length_mm": length, "slotted": slotted},
        primary_axis="+Z",
        clearance_notes="Reserve the overall rail volume. Use the vendor profile for clip and fastener fit.",
    )
    manifest["license"] = _license("Clean-room DIN rail profile based on Phoenix Contact drawings.")
    manifest["supplier"]["datasheet_url"] = rail.drawing
    if profile == "ts35-15":
        manifest["provenance"]["approximated_features"] = ["Omitted 0.8 mm × 15° flange tip bevel."]
    elif profile == "ts15-5.5":
        manifest["provenance"]["approximated_features"] = ["Assumed R0.5 mm inside bends."]
    contact_x = (rail.width / 2 + rail.web_span / 2 + rail.radius) / 2
    manifest["datums"]["mating_faces"] = [{
        "id": "flanges", "role": "mounting_face", "normal": [0, 0, 1],
        "origin_mm": [0, 0, rail.height], "contact_mm": [contact_x, 0, rail.height],
        "notes": "Coplanar upper surfaces of both flanges.",
    }]
    return shape, manifest


def _din_spec(params: dict) -> PartSpec:
    rail = DIN_RAIL[params.get("profile", "ts35-7.5")]
    length = float(params.get("length_mm", 1000.0))
    count = _slot_count(rail, length) if params.get("slotted", False) else 0
    # Horizontal slice halfway through the base intersects the outside bend arcs.
    z = rail.thickness / 2
    outer = rail.radius + rail.thickness
    span = rail.web_span - 2 * (outer - math.sqrt(outer**2 - (outer - z)**2))
    slot = rail.slot_width * (rail.slot_length - rail.slot_width) + math.pi * (rail.slot_width / 2)**2
    return PartSpec(
        (
            Dimension("rail width", rail.width, 0.3, rail.drawing, rail.page, ("bounds", "X")),
            Dimension("rail depth", rail.height, 0.3, rail.drawing, rail.page, ("bounds", "Z")),
        ),
        _closed() + (
            Invariant(("bounds", "Y"), length, 0.01),
            Invariant(("section_area", z / rail.height), span * length - count * slot, 0.01),
        ),
    )


# ---------------------------------------------------------------------------
# Blade fuses (ISO 8820-3 family)
# ---------------------------------------------------------------------------

# size: overall width, thickness, height, blade count
BLADE_FUSE = {
    "micro2": (9.1, 3.8, 15.3, 2),
    "micro3": (14.4, 4.2, 18.0, 3),
    "mini": (10.9, 3.8, 16.3, 2),
    "regular": (19.1, 5.1, 18.8, 2),
    "maxi": (29.2, 8.9, 34.3, 2),
}

# Projection below housing, blade width, sheet thickness, centre pitch (mm).
BLADE_TERMINALS = {
    "micro2": (7.4, 2.8, 0.8, 5.0),
    "micro3": (7.4, 2.8, 0.8, 5.0),
    "mini": (7.5, 2.8, 0.81, 8.1),
    "regular": (6.4, 5.2, 0.65, 9.3),
    "maxi": (12.7, 8.0, 0.8, 21.2),
}

# Trade names agents search for: ATO/ATC = regular, APM/ATM = mini, APX = maxi.
BLADE_FUSE_ALIAS = {
    "micro2": "Micro2 ATR/APT",
    "micro3": "Micro3 ATL",
    "mini": "Mini APM/ATM",
    "regular": "Regular ATO/ATC/APR",
    "maxi": "Maxi APX",
}


def gen_blade_fuse(size: str = "regular") -> tuple[Any, dict]:
    if size not in BLADE_FUSE:
        raise ValueError(f"Unsupported blade fuse size {size!r}")
    w, t, h, count = BLADE_FUSE[size]
    length, width, sheet, pitch = BLADE_TERMINALS[size]
    centers = [(i - (count - 1) / 2) * pitch for i in range(count)]
    half = width / 2
    cap = (h - length) * 0.15
    base = (Align.CENTER, Align.CENTER, Align.MIN)
    with BuildPart() as fuse:
        with Locations((0, 0, length)):
            Box(w, t * 0.85, h - length - cap, align=base)
        with Locations((0, 0, h - cap)):
            Box(w, t, cap, align=base)
        with Locations(*[(x, 0, h - cap / 2) for x in centers]):
            Box(width / 2, t / 3, cap, align=base, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XZ):
            with Locations(*[(x, 0) for x in centers]):
                Polygon((-half, length), (-half, 1), (-half + 0.5, 0),
                        (half - 0.5, 0), (half, 1), (half, length), align=None)
        extrude(amount=sheet / 2, both=True)

    ports = [
        {"id": f"blade_{i}", "kind": "blade_terminal", "axis": [0, 0, -1],
         "center_mm": [x, 0, length / 2], "length_mm": length,
         "width_mm": width, "thickness_mm": sheet,
         "spec": f"{width:g} x {sheet:g} mm flat blade"}
        for i, x in enumerate(centers, 1)
    ]
    approximations = [
        "Simplified solid housing with estimated cap height, shoulder depth and test-point pockets.",
        "Internal fuse links, moulding details and stamped blade reliefs omitted.",
    ]
    if size in ("micro2", "micro3"):
        approximations.append(f"Unsourced housing thickness of {t:g} mm.")
    else:
        approximations.append("Assumed 0.5 x 1 mm blade tip chamfers.")
    if size == "regular":
        approximations.append("Blade projection scaled from drawing (~6.4 mm), giving ~12.4 mm housing height.")
    alias = BLADE_FUSE_ALIAS[size]
    pid = f"blade-fuse-{size}"
    manifest = _manifest(
        part_id=pid,
        name=f"Automotive Blade Fuse {alias} (ISO 8820-3)",
        summary=(f"Blade-type automotive fuse, {size} size ({alias}), "
                 f"{w:g} x {t:g} x {h:g} mm overall."),
        category="electronics", subcategory="fuse",
        tags=["fuse", "blade-fuse", "automotive", "iso 8820", size,
              *(a.lower() for a in alias.replace("/", " ").split())],
        standards=["ISO 8820-3"],
        supplier="Generic automotive blade fuse", mpn=alias,
        supplier_tier="clean_room_envelope", price=0.3,
        notes="Blade geometry follows Littelfuse catalogue dimensions. Blade tips lie on Z=0.",
        origin="Overall base plane on Z=0, outline extends +Z, centred on X=Y=0",
        generator="blade_fuse", params={"size": size}, ports=ports, mass_g=1.0,
        fidelity_note="Housing and flat terminals form one solid. Internal construction is omitted.",
        clearance_notes="Use the outline for layout. Use the manufacturer drawing for socket design.",
    )
    manifest["license"] = _license("Clean-room blade fuse based on Littelfuse drawings.")
    manifest["provenance"]["approximated_features"] = approximations
    manifest["supplier"]["datasheet_url"] = BLADE_FUSE_DRAWINGS[size]
    return fuse.part, manifest


BLADE_FUSE_DRAWINGS = {
    "micro2": LF_MICRO2,
    "micro3": LF_MICRO3,
    "mini": LF_MINI,
    "regular": LF_ATO,
    "maxi": LF_MAXI,
}


def _blade_fuse_spec(params: dict) -> PartSpec:
    size = params.get("size", "regular")
    w, t, h, _ = BLADE_FUSE[size]
    url = BLADE_FUSE_DRAWINGS[size]
    dims = [
        Dimension("overall width", w, 0.3, url, 2, ("bounds", "X")),
        Dimension("overall height", h, 0.5, url, 2, ("bounds", "Z")),
    ]
    checks = _closed()
    if size in ("micro2", "micro3"):
        checks += (Invariant(("bounds", "Y"), t, 0.01),)
    else:
        dims.append(Dimension("overall thickness", t, 0.3, url, 2, ("bounds", "Y")))
    return PartSpec(tuple(dims), checks)


# ---------------------------------------------------------------------------
# Cartridge fuses (IEC 60127-2)
# ---------------------------------------------------------------------------

# Size: overall diameter and length.
CARTRIDGE_FUSE = {
    "5x20": (5.2, 20.0),
    "6.3x32": (6.3, 32.0),
}


def gen_cartridge_fuse(size: str = "5x20") -> tuple[Any, dict]:
    if size not in CARTRIDGE_FUSE:
        raise ValueError(f"Unsupported cartridge fuse {size!r}")
    diameter, length = CARTRIDGE_FUSE[size]
    shape = Cylinder(radius=diameter / 2, height=length)
    manifest = _manifest(
        part_id=f"cartridge-fuse-{size.replace('.', 'p')}",
        name=f"Miniature Cartridge Fuse {size.replace('x', ' x ')} mm (IEC 60127-2)",
        summary=f"Cartridge fuse clearance envelope, Ø{diameter:g} × {length:g} mm.",
        category="electronics", subcategory="fuse",
        tags=["fuse", "cartridge-fuse", "iec 60127", size],
        standards=["IEC 60127-2"],
        supplier="Generic miniature cartridge fuse (clean-room envelope)", mpn=size,
        supplier_tier="clean_room_envelope", price=0.4,
        notes="Overall diameter and length are represented by a solid cylinder.",
        origin="Fuse axis on Z, centred at the origin",
        generator="cartridge_fuse", params={"size": size}, mass_g=1.0,
        fidelity_note="The tube, terminals and internal element are omitted.",
    )
    return shape, manifest


def _cartridge_fuse_spec(params: dict) -> PartSpec:
    size = params.get("size", "5x20")
    if size == "5x20":
        diameter, length, source, page = 5.2, 20.0, RTECH_5X20, 5
    else:
        diameter, length, source, page = 6.3, 32.0, IEC60127_2, 1
    return PartSpec(
        (
            Dimension("overall length", length, 0.5, source, page, ("bounds", "Z")),
            Dimension("overall diameter", diameter, 0.15, source, page, ("bounds", "X")),
        ),
        _closed() + (
            Invariant(("inner_loops", 0.5), 0),
            Invariant(("section_area", 0.5), math.pi * (diameter / 2) ** 2, 0.02),
        ),
    )

GENERATORS = {
    "din_rail": {
        "fn": gen_din_rail,
        "description": "EN 60715 top-hat DIN rail, optional Phoenix Contact PERF slots",
        "params": {"profile": sorted(DIN_RAIL), "length_mm": "float (0-2000, positive)",
                   "slotted": "bool (default false)"},
        "fidelity": "detailed",
    },
    "blade_fuse": {
        "fn": gen_blade_fuse,
        "description": "Automotive blade fuse (ISO 8820-3: micro2, micro3, mini, regular, maxi)",
        "params": {"size": sorted(BLADE_FUSE)},
        "fidelity": "detailed",
    },
    "cartridge_fuse": {
        "fn": gen_cartridge_fuse,
        "description": "Miniature cartridge fuse clearance envelope (IEC 60127-2: 5x20 mm, 6.3x32 mm)",
        "params": {"size": sorted(CARTRIDGE_FUSE)},
        "fidelity": "envelope",
    },
}

SPEC_TABLES = {
    "din_rail": _din_spec,
    "blade_fuse": _blade_fuse_spec,
    "cartridge_fuse": _cartridge_fuse_spec,
}

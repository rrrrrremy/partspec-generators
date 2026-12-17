"""Drawing-backed hardware for 20-series frames and miniature linear stages."""
from math import sqrt
from typing import NamedTuple

from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Cone, Cylinder, Locations, Mode, Plane, Polygon,
    Pos, Shape, extrude, fillet,
)

from ..domains import GENERATOR_DOMAINS
from ..dimensions import CitationDerivation, Dimension, Invariant, PartSpec
from .motors import _closed, _frame, _hole, _manifest

MOTEDIS = "https://www.motedis.com/shop/products_files/Motedis_"
HAMMER_THREADS = {"S6BHASNM3": "M3x0.5", "S6BHASNM4": "M4x0.7", "S6BHASNM5": "M5x0.8"}
HIWIN = "https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf"
ABOVE = (Align.CENTER, Align.CENTER, Align.MIN)


def _supplier(name, model, url):
    return {"name": name, "mpn": model, "sku": None, "tier": "clean_room_envelope",
            "product_url": None, "datasheet_url": url}


def _face(name, z=0, normal=1):
    return {"id": name, "role": "primary_mount" if normal == 1 else "rail_contact",
            "origin_mm": [0, 0, z], "normal": [0, 0, normal]}


def gen_hammer_nut(model: str) -> tuple[Shape, dict]:
    if model not in HAMMER_THREADS:
        raise ValueError(f"Unsupported Motedis hammer nut: {model}")
    thread = HAMMER_THREADS[model]
    size = thread.split("x")[0]
    diameter = int(size[1:])
    # Motedis STEP supplements section A/B/C: 2 x 45° bevels, opposite
    # R5.75 corners for the clockwise turn, R3 corners on the locking boss.
    with BuildPart() as head:
        with BuildSketch(Plane.XZ):
            Polygon((-5.75, 0), (5.75, 0), (5.75, -1.2), (3.75, -3.2),
                    (-3.75, -3.2), (-5.75, -1.2), align=None)
        extrude(amount=2.85, both=True)
    body = head.part
    boss = Box(5.7, 5.7, 1, align=ABOVE)
    for sign in (-1, 1):
        quadrant = Pos(3 * sign, -3 * sign, -1.6) * Box(6, 6, 4)
        body -= quadrant - Cylinder(5.75, 8)
        body -= quadrant - Pos(0, 0, -3.2) * Cone(3.75, 7.75, 4, align=ABOVE)
        corner = Pos(1.5 * sign, -1.5 * sign, 0.5) * Box(3.3, 3.3, 2)
        boss -= corner - Pos(-0.15 * sign, 0.15 * sign) * Cylinder(3, 4)
    body = fillet(body.faces().sort_by(Axis.Z)[-1].edges(), 0.3)
    shape = (body + boss) - Cylinder(diameter / 2, 8)
    manifest = _manifest(
        part_id=f"motedis-2020-t-nut-{size.lower()}", name=f"2020 T-nut {size} (slot 6 hammer nut)",
        summary=f"Motedis {model} drop-in {thread} hammer nut for 20-series B-type 6 mm slots.",
        category="fasteners", subcategory="tslot_nut",
        tags=["2020", "t-nut", "tnut", "hammer", "drop-in", "t-slot", size.lower()],
        standards=["B-type slot 6"], supplier=_supplier("Motedis", model, f"{MOTEDIS}{model}-Drawing.pdf"),
        provenance_notes=(f"Motedis {model} drawing p. 1 and {MOTEDIS}{model}.zip (underside bevel and "
                          "turning radii). Slot along Y when seated. Insert long side along slot, then turn "
                          "clockwise as viewed from +Z. Thread represented by nominal diameter."),
        frame=_frame("Slot lip bearing plane at thread axis", "+Z", "+Z"),
        mating_faces=[dict(_face("lip_seat"), role="clamping_seat", contact_mm=[4, 0, 0])], holes=[_hole("thread", 0, 0, -1.1, -1, diameter, 4.2, thread)],
        shafts=[], generator="hammer_nut", params={"model": model})
    manifest["provenance"]["approximated_features"] = ["Flat serration crests", "Small edge breaks omitted",
                                                       "Nominal cylindrical thread"]
    return shape, manifest


def hammer_spec(params: dict) -> PartSpec:
    model = params["model"]
    url = f"{MOTEDIS}{model}-Drawing.pdf"
    return PartSpec((
        Dimension("head span", 11.5, 0.01, url, 1, ("bounds", "X")),
        Dimension("insertion width", 5.7, 0.01, url, 1, ("bounds", "Y")),
        Dimension("head plus boss", 4.2, 0.01, url, 1, ("bounds", "Z"),
                  CitationDerivation(((3.2, 1), (1, 1)), explanation="Head + locking boss")),
        Dimension("boss width", 5.7, 0.01, url, 1, ("section_bounds", 3.21 / 4.2, "X")),
    ), _closed() + (
        Invariant(("section_bounds", 3.19 / 4.2, "X"), 10.9 + 2 * sqrt(0.3**2 - 0.29**2), 0.01),
        Invariant(("section_bounds", 1 / 4.2, "X"), 9.5, 0.01),
        Invariant(("bore_eccentricity", 0.5), 0, 0.01),
        Invariant(("inner_diameter", 0.5), int(model[-1]), 0.01),
        Invariant(("bore_depth", "Z"), 4.2, 0.01),
    ))


# HIWIN G99TE24-2410 pp. 88–89. Rail width is the series number.
class Carriage(NamedTuple):
    H: float
    H1: float
    W: float
    B: float
    C: float
    L1: float
    L: float
    Lmax: float | None
    M: int
    depth: float
    WR: int
    HR: float

    @property
    def length(self):
        return self.Lmax or self.L


CARRIAGES = {
    "MGN7C":  Carriage(8, 1.5, 17, 12, 8, 13.5, 22.5, None, 2, 2.5, 7, 4.8),
    "MGN7H":  Carriage(8, 1.5, 17, 12, 13, 21.8, 30.8, 31.4, 2, 2.5, 7, 4.8),
    "MGN9C":  Carriage(10, 2, 20, 15, 10, 18.9, 28.9, None, 3, 3, 9, 6.5),
    "MGN9H":  Carriage(10, 2, 20, 15, 16, 29.9, 39.9, 40.9, 3, 3, 9, 6.5),
    "MGN12C": Carriage(13, 3, 27, 20, 15, 21.7, 34.7, None, 3, 3.5, 12, 8),
    "MGN12H": Carriage(13, 3, 27, 20, 20, 32.4, 45.4, 45.8, 3, 3.5, 12, 8),
    "MGN15C": Carriage(16, 4, 32, 25, 20, 26.7, 42.1, None, 3, 4, 15, 10),
    "MGN15H": Carriage(16, 4, 32, 25, 25, 43.4, 58.8, 59.4, 3, 4, 15, 10),
}


def _carriage_section(d, length, inset, bevel):
    w, top = d.W / 2 - inset, d.H - inset
    with BuildPart() as section:
        with BuildSketch(Plane.YZ):
            Polygon((-w, d.H1), (w, d.H1), (w, top - bevel), (w - bevel, top),
                    (bevel - w, top), (-w, top - bevel), align=None)
        extrude(amount=length / 2, both=True)
    return section.part


def gen_mgn_carriage(model: str = "MGN12H") -> tuple[Shape, dict]:
    if model not in CARRIAGES:
        raise ValueError(f"Unsupported HIWIN carriage: {model}")
    d = CARRIAGES[model]
    height = d.H - d.H1
    channel = d.HR - d.H1
    centers = [(x, y, d.H) for x in (-d.C / 2, d.C / 2) for y in (-d.B / 2, d.B / 2)]
    # Nest the three profiles so the smaller ones extend beyond the steel at both ends.
    shape = _carriage_section(d, d.L1, 0, .06 * height)
    shape += _carriage_section(d, d.L - .22 * height, .025 * height, .13 * height)
    shape += _carriage_section(d, d.length, .055 * height, .12 * height)
    shape -= Pos(0, 0, d.H1) * Box(d.length + 2, d.WR, channel, align=ABOVE)
    for side in (-1, 1):
        flank = side * d.WR / 2
        for level in (.51, .61):
            shape -= Pos(0, flank - side * .07 * channel, d.H1 + level * channel) * Cylinder(
                .16 * channel, d.length + 2, rotation=(0, 90, 0))
        shape -= Pos(0, flank, d.H1 + .2 * channel) * Box(d.length + 2, .07 * channel, .05 * channel)
    shape -= Pos(d.length / 2, 0, (d.H + d.HR) / 2) * Cylinder(
        .6 if d.WR < 15 else 1, .6 * height, rotation=(0, 90, 0))
    for x, y, z in centers:
        shape -= Pos(x, y, z - d.depth) * Cylinder(d.M / 2, d.depth, align=ABOVE)

    thread = "M2x0.4" if d.M == 2 else "M3x0.5"
    holes = [_hole(f"mount_{i}", x, y, z - d.depth / 2, -1, d.M, d.depth, thread)
             for i, (x, y, z) in enumerate(centers, 1)]
    pitch = ({"kind": "bolt_square", "pitch_mm": d.B} if d.B == d.C else
             {"kind": "bolt_rectangle", "pitch_x_mm": d.C, "pitch_y_mm": d.B})
    manifest = _manifest(
        part_id=f"hiwin-{model.lower()}-carriage", name=f"{model} Carriage (HIWIN miniature linear guide block)",
        summary=f"{model} carriage for the {model[:-1]} rail, {d.H} mm assembled height and four M{d.M} taps.",
        category="motion", subcategory="linear_guide_block",
        tags=[model.lower(), model[:-1].lower(), "carriage", "block", "hiwin", "linear-guide"],
        standards=[f"HIWIN {model}"], supplier=_supplier("HIWIN", model, HIWIN),
        provenance_notes=("HIWIN G99TE24-2410 pp. 88–89. H blocks use LMax including seal lips, "
                          "C blocks use nominal L. Rail top is the contact reference along X."),
        frame=_frame("Rail base directly below block center", "+X", "+Z"),
        mating_faces=[_face("mounting_face", d.H), _face("rail_contact", d.HR, -1)], holes=holes, shafts=[],
        patterns=[{"id": "mount_pattern", **pitch, "count": 4,
                   "hole_ids": [h["id"] for h in holes], "center_mm": [0, 0, d.H], "axis": [0, 0, 1],
                   "diameter_mm": d.M, "thread_spec": thread}],
        generator="mgn_carriage", params={"model": model})
    manifest["provenance"]["approximated_features"] = [
        "Fused steel body, caps and seals with estimated steps, bevels and seal thickness",
        "Seal envelope absorbs end screws and lips, side relief omitted",
        "Rectangular rail clearance with estimated paired circular raceway arcs and recessed retainer lines",
        "Balls and return circuits omitted", "Nominal cylindrical threads",
        "Blind lubrication port with estimated position and depth, MGN15 diameter estimated, no nipple"]
    return shape, manifest


def carriage_spec(params: dict) -> PartSpec:
    d = CARRIAGES[params["model"]]
    height = d.H - d.H1
    roof = (d.HR - d.H1) / height
    bore = 1 - d.depth / height
    return PartSpec((
        Dimension("L max" if d.Lmax else "L", d.length, 0.01, HIWIN, 91, ("bounds", "X")),
        Dimension("rail channel", d.WR, 0.01, HIWIN, 91, ("section_gap", roof - .001, "Y")),
        Dimension("W", d.W, 0.01, HIWIN, 91, ("bounds", "Y")),
        Dimension("block height", height, 0.01, HIWIN, 91, ("bounds", "Z"),
                  CitationDerivation(((d.H, 1), (d.H1, -1)), explanation="H minus H1")),
    ), _closed() + (
        Invariant(("section_bounds", roof + .001, "Y"), d.W, 0.01),
        Invariant(("inner_loops", bore - .001), 0),
        Invariant(("inner_loops", bore + .001), 4),
        Invariant(("inner_diameter", bore + .001), d.M, 0.01),
        Invariant(("bore_eccentricity", bore + .001), sqrt(d.B**2 + d.C**2) / 2, 0.01),
    ) + tuple(Invariant(("closed_cavity", .8, .5 + x / d.length, .5 + y / d.W), 1)
              for x in (-d.C / 2, d.C / 2) for y in (-d.B / 2, d.B / 2)))


ROBOTDIGG = "https://www.robotdigg.com/product/667/Brass-Nut-for-8mm-Trapezoidal-Lead-Screw"
T8_DRAWING = "https://www.robotdigg.com/manage/asset/js/umeditor/php/upload/20151230/14514476068724.jpg"


def gen_t8_flange_nut(model: str) -> tuple[Shape, dict]:
    if model != "BN8Nut-Tr8*8":
        raise ValueError(f"Unsupported RobotDigg nut: {model}")
    centers = [(8, 0), (0, 8), (-8, 0), (0, -8)]
    with BuildPart() as nut:
        with Locations((0, 0, -13.5)):
            Cylinder(5.1, 15, align=ABOVE)
        with Locations((0, 0, -3.5)):
            Cylinder(11, 3.5, align=ABOVE)
        with Locations((0, 0, -13.5)):
            Cylinder(4, 15, align=ABOVE, mode=Mode.SUBTRACT)
        with Locations(*[(x, y, -3.5) for x, y in centers]):
            Cylinder(1.75, 3.5, align=ABOVE, mode=Mode.SUBTRACT)
    holes = [_hole(f"mount_{i}", x, y, -1.75, -1, 3.5, 3.5)
             for i, (x, y) in enumerate(centers, 1)]
    supplier = _supplier("RobotDigg", model, T8_DRAWING)
    supplier["product_url"] = ROBOTDIGG
    manifest = _manifest(
        part_id="robotdigg-t8x8-flange-nut", name="T8 Nut (Tr8x8 brass lead screw flange nut)",
        summary="RobotDigg brass T8 nut for 8 mm lead, Ø22 flange and four Ø3.5 holes on Ø16 PCD.",
        category="motion", subcategory="lead_screw_nut",
        tags=["t8", "nut", "t8x8", "tr8x8", "brass", "flange", "lead-screw"],
        standards=["Tr8x8"], supplier=supplier,
        provenance_notes=("RobotDigg item 667, Tr8*8 variant, section A-A. Short pilot projects 1.5 mm "
                          "from the mounting face. Screw bore at nominal thread diameter."),
        frame=_frame("Flange mounting plane on screw axis", "+Z", "+Z"),
        mating_faces=[dict(_face("flange_mount"), contact_mm=[6, 6, 0])], holes=holes,
        shafts=[{"id": "screw_axis", "kind": "bore", "origin_mm": [0, 0, -13.5], "axis": [0, 0, 1],
                 "center_mm": [0, 0, -6], "diameter_mm": 8, "length_mm": 15, "lead_mm": 8,
                 "spec": "Tr8x8, 8 mm lead"}],
        patterns=[{"id": "flange_pattern", "kind": "bolt_circle", "count": 4,
                   "hole_ids": [h["id"] for h in holes], "center_mm": [0, 0, 0], "axis": [0, 0, 1],
                   "pcd_mm": 16, "diameter_mm": 3.5}],
        generator="t8_flange_nut", params={"model": model})
    manifest["provenance"]["approximated_features"] = ["Nominal cylindrical thread", "Edge breaks omitted"]
    return nut.part, manifest


def flange_spec(params: dict) -> PartSpec:
    return PartSpec((
        Dimension("flange OD", 22, 0.01, T8_DRAWING, 1, ("bounds", "X")),
        Dimension("barrel OD", 10.2, 0.01, T8_DRAWING, 1, ("section_bounds", 0.5, "X")),
        Dimension("length", 15, 0.01, T8_DRAWING, 1, ("bounds", "Z"),
                  CitationDerivation(((10, 1), (3.5, 1), (1.5, 1)), explanation="Barrel + flange + pilot")),
        Dimension("pitch circle", 16, 0.01, T8_DRAWING, 1, ("bolt_circle", 0.75)),
        Dimension("mounting holes", 3.5, 0.01, T8_DRAWING, 1, ("bolt_diameter", 0.75)),
    ), _closed() + (
        Invariant(("inner_diameter", 0.5), 8, 0.01),
        Invariant(("bore_eccentricity", 0.5), 0, 0.01),
        Invariant(("inner_loops", 0.75), 5),
        Invariant(("section_bounds", 9.99 / 15, "X"), 10.2, 0.01),
        Invariant(("section_bounds", 10.01 / 15, "X"), 22, 0.01),
        Invariant(("section_bounds", 13.49 / 15, "X"), 22, 0.01),
        Invariant(("section_bounds", 13.51 / 15, "X"), 10.2, 0.01),
    ) + tuple(Invariant(("closed_cavity", 0.75, 0.5 + x / 22, 0.5 + y / 22), 1)
              for x, y in ((8, 0), (0, 8), (-8, 0), (0, -8))))


def _entry(name, fn, description):
    domain = GENERATOR_DOMAINS[name]
    return {"fn": fn, "description": description, "params": domain["cases"][0],
            "domain": domain, "fidelity": "envelope"}


GENERATOR_DOMAINS["mgn_carriage"]["cases"][0]["model"] = list(CARRIAGES)
GENERATORS = {
    "t8_flange_nut": _entry("t8_flange_nut", gen_t8_flange_nut, "RobotDigg brass T8x8 lead screw flange nut"),
    "hammer_nut": _entry("hammer_nut", gen_hammer_nut, "Motedis 2020 B-type slot 6 hammer T-nut"),
    "mgn_carriage": _entry("mgn_carriage", gen_mgn_carriage, "HIWIN MGN miniature linear guide carriage"),
}
SPEC_TABLES = {"t8_flange_nut": flange_spec, "hammer_nut": hammer_spec, "mgn_carriage": carriage_spec}

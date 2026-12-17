"""Cut-to-length 20 mm rails. Coordinates are in mm relative to the core."""
from functools import partial
from math import sqrt

from build123d import Circle, Edge, Face, Rectangle, RectangleRounded, Rot, Vector, Wire, extrude

from ..dimensions import Dimension, Invariant, PartSpec
from .vslot_hardware import _closed, _drawing, _hole, _manifest, _v_groove

OPENBUILDS = _drawing("V-Slot 20x20 Linear Rail")
BULKMAN = "https://bulkman3d.com/wp-content/uploads/2019/04/2-2-16.jpg"
MOTEDIS = "https://www.motedis.com/media-images/product/1_1/w-700/Aluprofil-20x20-B-Typ-Nut-6_1.jpeg"
SECTION = "https://www.motedis.com/shop/products_files/motedis-profile-20x20-b-type-slot-6.zip"


def _motedis_slot(throat=3.1, entry=3.65, notch=0.9):
    # Sharp intersections extended from the STEP tangencies before blending.
    # Throat and entry are half-widths. The floor notch slopes at 30 degrees.
    half = [(entry, 11), (entry, 9.5), (throat, 9.5), (throat, 8.5),
            (6, 8.5), (6, 7.06066), (3.43934, 4.5), (notch, 4.5)]
    slot = Face(Wire.make_polygon(half + [(0, 4.5 - notch / sqrt(3))]
                                  + [(-x, y) for x, y in reversed(half)]))
    # Round the entry at the exterior face after cutting the slot.
    slot = slot.fillet_2d(0.5, [v for v in slot.vertices() if v.Y <= 8.5 and abs(v.X) >= throat])
    return slot.fillet_2d(0.2, [v for v in slot.vertices() if abs(v.X) < 1
                               or (abs(abs(v.X) - throat) < 1e-6 and abs(v.Y - 9.5) < 1e-6)])


def _motedis_core(*, rounded=False):
    # One quadrant of the relieved Ø5.5 bore. The relief endpoints differ
    # slightly about the diagonal, so mirror them across X and Y.
    a, b = 2.445295, 1.258185  # endpoints of the circular lands
    relief_start = (2.992175, 1.909931)
    relief_end = (1.913895, 2.989641)
    if rounded:
        # 4040 has symmetric reliefs with R0.2 blends at both ends.
        a, b = 2.437872, 1.272509
        relief_start = (2.983899, 1.923239)
        relief_end = relief_start[::-1]
    edges = []
    for sign in (-1, 1):
        edges.append(Edge.make_three_point_arc((sign * a, -b), (sign * 2.75, 0), (sign * a, b)))
        edges.append(Edge.make_three_point_arc((-b, sign * a), (0, sign * 2.75), (b, sign * a)))
        for sy in (-1, 1):
            p, q = (Vector(sign * x, sy * y) for x, y in (relief_start, relief_end))
            edges.extend([Edge.make_line((sign * a, sy * b), p),
                          Edge.make_three_point_arc(p, (p + q).normalized() * (3.55 if rounded else 3.549781), q),
                          Edge.make_line(q, (sign * b, sy * a))])
    core = Face(Wire(edges))
    return core.fillet_2d(0.2, core.vertices()) if rounded else core


def _rail(length_mm, *, vslot):
    length = float(length_mm)
    if not 20 <= length <= 3000:
        raise ValueError("2020 cut length must be between 20 and 3000 mm")
    if vslot:
        points, lip, *_ = _v_groove()
        slot = Face(Wire.make_polygon([(u, 10 - depth) for u, depth in points]))
        section = Rectangle(20, 20) - Circle(2.1)
    else:
        lip = 1.5
        slot = _motedis_slot()
        section = RectangleRounded(20, 20, 1.5) - _motedis_core()
    for angle in range(0, 360, 90):
        section -= Rot(0, 0, angle) * slot
    if not vslot:
        face = section.face()
        section = face.fillet_2d(0.2, [v for v in face.vertices()
                                       if abs(abs(v.X) + abs(v.Y) - 13.65) < 1e-6])
    shape = extrude(section, amount=length, dir=(0, 0, 1))
    cut = str(length).removesuffix(".0")
    kind = "vslot" if vslot else "tslot"
    generator = "vslot_rail_2020" if vslot else "extrusion_tslot"
    params = {"length_mm": length}
    if not vslot:
        params["profile"] = "2020"
    title = "V-Slot Linear Rail" if vslot else "T-Slot Extrusion B-Type Slot 6"
    notes = ("OpenBuilds 20×20 aluminium V-slot extrusion, untapped Ø4.2 bore. "
             "Undimensioned corner rounds and small floor marks omitted." if vslot else
             "Motedis 20×20 aluminium extrusion. Nominal slot 6, 6.2 mm throat in the vendor STEP, "
             "relieved Ø5.5 core. No end thread assumed.")
    manifest = _manifest(
        f"{kind}-2020-l{cut}", f"2020 {title} × {cut} mm", "extrusions",
        "vslot_rail" if vslot else "20_series_tslot", generator, params, length,
        OPENBUILDS if vslot else MOTEDIS, "https://bulkman3d.com/product/v-slot-2020/" if vslot else SECTION,
        [_hole("end_bore_0_0", 0, 0, 4.2 if vslot else 5.5, length)], notes)
    manifest["provenance"]["geometry_fidelity"] = "detailed"
    if vslot:
        manifest["provenance"]["approximated_features"] = ["Outer rounds and floor marks omitted"]
    else:
        manifest["supplier"].update(name="Motedis", tier="clean_room_envelope")
        manifest["tags"] = ["t-slot", "slot 6", "B-type", "motedis"]
        manifest["standards"] = ["Motedis B-type slot 6"]
    manifest["tags"].extend(["2020", "extrusion", "aluminum", kind])
    faces = manifest["datums"]["mating_faces"]
    for face in faces:
        face["contact_mm"] = [8, 8, face["origin_mm"][2]]
    for side, x, y in (("x_min", -1, 0), ("x_max", 1, 0), ("y_min", 0, -1), ("y_max", 0, 1)):
        for role, radius, direction, offset in (("slot", 10, 1, 8), ("lip", 10 - lip, -1, 4)):
            faces.append({"id": f"{role}_{side}", "role": "seat_face",
                          "origin_mm": [radius * x, radius * y, length / 2],
                          "normal": [direction * x, direction * y, 0],
                          "contact_mm": [radius * x - offset * y, radius * y + offset * x, length / 2]})
    return shape, manifest


def gen_tslot_2020(length_mm):
    return _rail(length_mm, vslot=False)


def gen_rail_2020(length_mm=300):
    return _rail(length_mm, vslot=True)


def _spec(params, *, vslot):
    if params.get("profile", "2020") != "2020":
        return None
    sources = (OPENBUILDS, BULKMAN) if vslot else (SECTION,)
    rows = (("width", 20, ("bounds", "X")), ("height", 20, ("bounds", "Y")),
            ("core", 4.2 if vslot else 5.5, ("inner_clear_diameter", 0.5)),
            ("throat", 6.25 if vslot else 6.2, ("slot_widths", 0.5, 1.6 if vslot else 0.85)),
            ("undercut", 11 if vslot else 12, ("slot_widths", 0.5, 2.5)))
    if vslot:
        rows += (("flank width at 0.5 depth", 8.16, ("slot_widths", 0.5, 0.5)),)
    # Probe both sides of each lip and shelf away from corner blends and
    # the Motedis centre notch. Reject blocked mouths and closed cavities.
    lip, floor = (1.8, 6.1) if vslot else (1.5, 5.5)
    probes = [(0, 0.1, 1), (4, lip - 0.02, 0), (4, lip + 0.02, 1),
              (2, floor - 0.02, 1), (2, floor + 0.02, 0)]
    interfaces = tuple(
        Invariant(("outside_profile", 0.5, 0.5 + x / 20, 0.5 + y / 20), outside)
        for u, depth, outside in probes
        for radius in (10 - depth,)
        for x, y in ((u, radius), (-u, -radius), (radius, -u), (-radius, u))
    )
    return PartSpec(tuple(Dimension(name, value, 0.02, url, 1, measure)
                          for name, value, measure in rows for url in sources),
                    _closed(1) + interfaces + (Invariant(("bounds", "Z"), params["length_mm"], 0.02),))


GENERATORS = {
    "vslot_rail_2020": {
        "fn": gen_rail_2020, "description": "OpenBuilds 2020 V-slot aluminium extrusion linear rail",
        "params": {"length_mm": "float (20–3000)"}, "fidelity": "detailed",
        "domain": {"length_mm": [500, 1000, 1500]},
    },
}
SPEC_TABLES = {"vslot_rail_2020": partial(_spec, vslot=True),
               "extrusion_tslot": partial(_spec, vslot=False)}

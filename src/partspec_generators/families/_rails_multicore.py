"""Motedis B-type slot 6 sections on a 20 mm core pitch."""
from math import sqrt

from build123d import Axis, Face, Pos, RectangleRounded, Rot, Vector, Wire, extrude

from .rails_2020 import _motedis_core, _motedis_slot
from .vslot_hardware import _hole, _manifest

CAD = {
    "2040": "https://www.motedis.com/shop/products_files/Motedis_20x40%20B-Typ%20Nut%206.zip",
    "4040": "https://www.motedis.com/shop/products_files/Motedis_profile%2040x40%20B-Type%20slot%206.zip",
}
PRODUCT = {
    "2040": "https://www.motedis.com/en/Profile-20x40-B-Typ-Slot-6",
    "4040": "https://www.motedis.com/en/Profile-40x40-B-type-slot-6",
}


def _hollow_2040():
    # The 45° web is 1.5 mm thick normal to the adjacent slot flank.
    quarter = [(8.5, 2.5), (6.43934, 2.5), (3.43934, 5.5), (0.9, 5.5)]
    top = quarter + [(0, 5.5 + 0.9 / sqrt(3))] + [(-x, y) for x, y in reversed(quarter)]
    face = Face(Wire.make_polygon(top + [(x, -y) for x, y in reversed(top)]))
    face = face.fillet_2d(0.5, [v for v in face.vertices() if abs(v.X) > 3])
    return face.fillet_2d(0.2, [v for v in face.vertices() if abs(v.X) < 1])


def _hollow_4040():
    # Sharp intersections of the measured tangents. The short diagonal
    # between the core walls lies on x+y=12.2 in the first quadrant.
    octant = [(18.5, 2.5), (16.43934, 2.5), (13.43934, 5.5), (6.7, 5.5)]
    quarter = octant + [(y, x) for x, y in reversed(octant)]
    face = Face(Wire.make_polygon([Vector(x, y).rotate(Axis.Z, angle)
                                   for angle in range(0, 360, 90) for x, y in quarter]))
    for distance, radius in ((16.43934, 1.6), (13.43934, 1.4)):
        face = face.fillet_2d(radius, [v for v in face.vertices()
                                       if abs(max(abs(v.X), abs(v.Y)) - distance) < 1e-6])
    return face.fillet_2d(0.7, [v for v in face.vertices()
                               if max(abs(v.X), abs(v.Y)) > 18 or max(abs(v.X), abs(v.Y)) < 7])


def gen_tslot_multicore(profile, length_mm):
    length = float(length_mm)
    if not 20 <= length <= 2000:
        raise ValueError("length_mm must be between 20 and 2000")
    square = profile == "4040"
    width = 40 if square else 20
    xs = (-10, 10) if square else (0,)
    core = _motedis_core(rounded=square)
    slot = _motedis_slot(throat=3, entry=3.5, notch=sqrt(3) / 2 if square else 0.9)
    section = RectangleRounded(width, 40, 1.5) - (_hollow_4040() if square else _hollow_2040())
    holes = []
    for i, x in enumerate(xs):
        for j, y in enumerate((-10, 10)):
            section -= Pos(x, y) * core
            holes.append(_hole(f"end_bore_{i}_{j}", x, y, 5.5, length))
            # Cut only the outward-facing sides of each 20 mm cell.
            angles = [0 if y > 0 else 180]
            if x >= 0:
                angles.append(-90)
            if x <= 0:
                angles.append(90)
            for angle in angles:
                section -= Pos(x, y) * Rot(0, 0, angle) * slot
    face = section.face()
    # On each outer plane, exclude the tangencies at the R1.5 corners.
    entries = [v for v in face.vertices()
               if (abs(abs(v.X) - width / 2) < 1e-6 and abs(v.Y) < 18)
               or (abs(abs(v.Y) - 20) < 1e-6 and abs(v.X) < width / 2 - 2)]
    face = face.fillet_2d(0.2, entries)
    shape = extrude(face, amount=length, dir=(0, 0, 1))
    if len(shape.solids()) != 1 or not shape.is_valid:
        raise ValueError(f"{profile}: T-slot extrusion must be one valid solid")

    notes = (f"Motedis {width}×40 aluminium extrusion, B-type slot 6. "
             f"{len(holes)} relieved Ø5.5 cores on 20 mm pitch and a central hollow. No end thread assumed.")
    manifest = _manifest(
        f"tslot-{profile}-l{int(length)}", f"{profile} T-Slot Extrusion B-Type Slot 6 × {length:g} mm",
        "extrusions", "20_series_tslot", "extrusion_tslot", {"profile": profile, "length_mm": length},
        length, CAD[profile], PRODUCT[profile], holes, notes)
    manifest["provenance"].update(geometry_fidelity="detailed", geometry_source=f"Motedis STEP measurements, {CAD[profile]}")
    manifest["supplier"].update(name="Motedis", tier="clean_room_envelope")
    manifest["tags"] = ["t-slot", "slot 6", "B-type", "motedis", profile, "extrusion", "aluminum", "tslot"]
    manifest["standards"] = ["Motedis B-type slot 6"]
    manifest["envelope"]["mass_g_est"] = round(face.area * length * 0.0027, 2)
    faces = manifest["datums"]["mating_faces"]
    for side, end in zip(("min", "max"), faces[:]):
        end["role"] = "end_mount_reference_plane"
        contact = [width / 2 - 2, 18, end["origin_mm"][2]]
        faces.append({"id": f"end_seat_{side}", "role": "end_mount_face",
                      "origin_mm": contact, "normal": end["normal"]})
    return shape, manifest

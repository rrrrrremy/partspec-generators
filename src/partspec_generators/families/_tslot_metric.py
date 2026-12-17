"""Motedis B sections reconstructed from measurements of the cited vendor sections."""
from math import cos, radians, sin, sqrt

from build123d import Edge, Face, Pos, Rectangle, RectangleRounded, Rot, Wire

# CAD archive, measured end area (mm²), documented tap capability.
_BASE = "https://www.motedis.com/shop/products_files/"
SECTIONS = {
    "30x30": (_BASE + "30x30%20B-Type%20Slot%208.zip", 313.930, "M8"),
    "30x60": (_BASE + "Motedis_Profile%2030x60%20B-Type%20slot%208.zip", 552.840, None),
    "40x80": (_BASE + "Motedis_022668.zip", 985.962, "M12"),
    "45x45": (_BASE + "Motedis_Profile%2045x45L%20B-Type%20Slot%2010_2.zip", 572.658, "M12"),
    "45x90": (_BASE + "45x90L%20B-Type%20slot%2010.zip", 1128.931, "M12"),
    "45x180": (_BASE + "Motedis_P45x180L_glatt_N10B.zip", 2370.464, "M12"),
}


def _mirror(points, axis):
    return [(-x, y) if axis == "x" else (x, -y) for x, y in reversed(points)]


def _symmetric(quarter):
    top = quarter + _mirror(quarter, "x")
    return Face(Wire.make_polygon(top + _mirror(top, "y")))


def _slot(width, flat):
    # Half slot from the outside to the floor, relative to the cell centre.
    if width == 30:
        half = [(4.5, 16), (4.5, 14.5), (4, 14.5), (4, 12.8), (8.25, 12.8),
                (8.25, 10.05), (4.2, 6), (.9, 6)]
        bottom = [(0, 5.48)]
    else:
        r = width / 2
        half = [(5.8, r + 1), (5.8, r - 1.5), (5, r - 1.5), (5, r - 6), (10.05, r - 6)]
        if flat:
            half += [(10.05, 12.313), (7.237, 9.5)]
            bottom = []
        elif width == 40:
            half += [(10.05, 11.464), (6.086, 7.5), (.866, 7.5)]
            bottom = [(0, 7)]
        else:
            # Approximate the R8 floor between its notch and the R2 flank blend.
            half += [(10.05, 11.747), (5.85, 7.548), (4.8, 7.02),
                     (3.55, 7.17), (2.2, 7.69), (.82, 7.96)]
            bottom = [(0, 7.5)]
    face = Face(Wire.make_polygon(half + bottom + _mirror(half, "x")))
    if flat:
        return face
    if width == 30:
        return face.fillet_2d(.5, [v for v in face.vertices() if v.Y <= 12.8 and abs(v.X) >= 4])
    if width == 45:
        face = face.fillet_2d(2, [v for v in face.vertices() if abs(v.Y - 11.747) < .001])
    return face.fillet_2d(.3, [v for v in face.vertices() if abs(abs(v.X) - 5) < .001])


def _core(width, flat):
    # Alternating circular lands and reliefs. The 40 series has square reliefs.
    if width == 30:
        radius, relief, pitch, land, start = 3.65, 5.5, 90, 26, 35
    elif width == 40:
        radius, relief, pitch, land, start = 5, 5.2, 90, 23.56, 23.56
    else:
        radius, relief, pitch, land, start = 5, 8 if flat else 6.1, 45, 10, 10

    def polar(r, angle):
        return r * cos(radians(angle)), r * sin(radians(angle))

    edges = []
    for a in range(0, 360, pitch):
        p, q = polar(radius, a + land), polar(radius, a + pitch - land)
        edges.append(Edge.make_three_point_arc(polar(radius, a - land), polar(radius, a), p))
        if width == 40:
            reach = relief / cos(radians(land))
            u, v = polar(reach, a + land), polar(reach, a + pitch - land)
            corner = polar(relief * sqrt(2), a + 45)
            edges.extend([Edge.make_line(u, corner), Edge.make_line(corner, v)])
        else:
            u, v = polar(relief, a + start), polar(relief, a + pitch - start)
            edges.append(Edge.make_three_point_arc(u, polar(relief, a + pitch / 2), v))
        edges.extend([Edge.make_line(p, u), Edge.make_line(v, q)])
    face = Face(Wire(edges))
    if width == 40:
        return face.fillet_2d(.7, [v for v in face.vertices() if v.center().length > 7])
    if width == 45 and not flat:
        return face.fillet_2d(.5, [v for v in face.vertices() if v.center().length > 6])
    return face


def _corner(profile):
    # One pocket relative to the upper right cell, repeated by quarter turns.
    if profile.startswith("30"):
        return Pos(11.6, 11.6) * RectangleRounded(4.2, 4.2, 1).face()
    line, arc = Edge.make_line, Edge.make_three_point_arc
    if profile == "40x80":
        d = 2.75 / sqrt(2)
        return Face(Wire([
            line((11.75, 15.5), (11.75, 14.5)),
            arc((11.75, 14.5), (14.5-d, 14.5-d), (14.5, 11.75)),
            line((14.5, 11.75), (15.5, 11.75)), line((15.5, 11.75), (15.5, 9.5)),
            arc((15.5, 9.5), (17, 8), (18.5, 9.5)), line((18.5, 9.5), (18.5, 14.5)),
            line((18.5, 14.5), (17.25, 14.5)),
            arc((17.25, 14.5), (14.5+d, 14.5+d), (14.5, 17.25)),
            line((14.5, 17.25), (14.5, 18.5)), line((14.5, 18.5), (9.5, 18.5)),
            arc((9.5, 18.5), (8, 17), (9.5, 15.5)), line((9.5, 15.5), (11.75, 15.5)),
        ]))
    if profile == "45x180":
        half = [(20.5, 8), (18.5, 8), (18.5, 12.05)]
        face = Face(Wire.make_polygon(half + [(12.05, 12.05)] +
                                      [(y, x) for x, y in reversed(half)] + [(20.5, 20.5)]))
        return face.fillet_2d(1, [v for v in face.vertices() if v.X + v.Y > 40])
    wall = 11.55 if profile == "45x45" else 11.5
    points = [(21, 9), (21, 21), (9, 21)]
    inner = [(9, 18), (wall, 18), (wall, wall), (18, wall), (18, 9)]
    face = Face(Wire([line(a, b) for path in (points, inner) for a, b in zip(path, path[1:])] +
                     [arc(points[-1], (7.5, 19.5), inner[0]), arc(inner[-1], (19.5, 7.5), points[0])]))
    face = face.fillet_2d(2.5, [v for v in face.vertices() if v.X + v.Y > 40])
    return face.fillet_2d(1, [v for v in face.vertices() if max(v.X, v.Y) <= 18 and min(v.X, v.Y) > 10])


def _hollows(profile):
    if profile == "45x180":
        # The middle two slot stations flank a transverse web, without bores.
        yield _symmetric([(20.2, 9.763), (10.757, 9.763), (6.5, 14.02), (6.5, 21)])
        side = [(6.5, 24), (6.5, 30.98), (10.757, 35.237), (20.2, 35.237),
                (20.2, 54.48), (10.757, 54.48), (7.237, 58)]
        pocket = Face(Wire.make_polygon(side + _mirror(side, "x")))
        yield pocket
        yield Rot(0, 0, 180) * pocket
    elif profile == "45x90":
        # End caps of the hollow follow a circle of radius 20.
        top = [(18.33, 8), (16.48, 10.19), (13.75, 11), (11.95, 11),
               (9.3, 12), (7.98, 12.5)]
        top += _mirror(top, "x")
        edges = [Edge.make_line(a, b) for path in (top, _mirror(top, "y")) for a, b in zip(path, path[1:])]
        for x in (-1, 1):
            edges.append(Edge.make_three_point_arc((x*18.33, 8), (x*20, 0), (x*18.33, -8)))
        yield Face(Wire(edges))
    elif profile in ("30x60", "40x80"):
        if profile == "30x60":
            face = _symmetric([(13.35, 5.1), (9.367, 5.1), (5.971, 8.496)])
            radius = 1.5
        else:
            face = _symmetric([(17, 8), (10.586, 8), (6.086, 12.5)])
            radius = 1
        yield face.fillet_2d(radius, face.vertices())


def section(profile):
    width, height = map(int, profile.split("x"))
    flat = profile == "45x180"
    offset = (height - width) / 2
    centres = [-offset, offset] if offset else [0]
    slot = _slot(width, flat)
    cuts = [Pos(0, sign * offset) * Rot(0, 0, angle) * slot for sign, angle in ((1, 0), (-1, 180))]
    for station in range(height // width):
        y = station * width - offset
        cuts.extend(Pos(0, y) * Rot(0, 0, angle) * slot for angle in (-90, 90))
    if profile in ("40x80", "45x90"):
        for sign in (-1, 1):
            cuts.append(Pos(sign * width / 2, 0) * Rectangle(2, 12 if width == 40 else 15).face())
    stock = RectangleRounded(width, height, 2 if width == 30 else 3).face()
    face = stock.cut(*cuts).face()
    if not flat:
        entries = [v for v in face.vertices()
                   if (abs(abs(v.X) - width/2) < 1e-6 and abs(v.Y) < height/2 - 3)
                   or (abs(abs(v.Y) - height/2) < 1e-6 and abs(v.X) < width/2 - 3)]
        face = face.fillet_2d(.2 if width == 30 else .5, entries)
    core, corner = _core(width, flat), _corner(profile)
    voids = [Pos(0, y) * core for y in centres] + list(_hollows(profile))
    for angle in range(0, 360, 90):
        voids.append(Pos(0, offset if angle < 180 else -offset) * Rot(0, 0, angle) * corner)
    return Face(face.outer_wire(), [v.outer_wire() for v in voids]), centres

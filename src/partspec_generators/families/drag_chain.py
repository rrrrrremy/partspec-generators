"""igus E-Z Chain articulated links. The channel runs along +Z and bends toward +Y."""

from math import asin, ceil, cos, degrees, pi, sin

from build123d import Box, Compound, Plane, Pos, Rot, Solid

from ..domains import GENERATOR_DOMAINS
from ..dimensions import Dimension, Invariant, PartSpec
from ._layout import layout_manifest

# Inner H x W -> series-width, outer H, outer W, pitch, available R.
LINKS = {
    "10.7x10": ("E06-10", 15, 16.5, 20, (18, 28, 38)),
    "10.7x16": ("E06-16", 15, 22.5, 20, (18, 28, 38)),
    "14.6x20": ("E08-20", 19.3, 28.2, 20, (28, 38, 48)),
    "19x25": ("E14-2", 25, 37, 30.5, (28, 38, 48, 75, 100, 125)),
}
# The rounded inner size buyers search with ("10x10 drag chain"); search only, never geometry.
NOMINAL = {"10.7x10": "10x10", "10.7x16": "10x16", "14.6x20": "15x20", "19x25": "19x25"}
MAX_LINKS = 256  # Resource limit on a single generated compound, not a product rating.


def _url(code):
    return f"https://www.igus.com/us/pdf/se{code[1:3]}.pdf"


def _variant(size):
    if not isinstance(size, str) or size not in LINKS:
        raise ValueError(f"Available igus inner HxW sizes are {tuple(LINKS)}")
    return LINKS[size]


def _link(width, height, inner_w, inner_h, pitch, split):
    # Each cheek occupies half the wall thickness. The incoming lug runs
    # inside the outgoing socket, with the stud reaching through its bore.
    x = inner_w / 2
    t = (width - inner_w) / 4
    r, pin = height / 2, 0.15 * height
    mid = pitch / 2
    bar = 0.36 * pitch
    skin = (height - inner_h) / 2
    relief = 0.12

    def disc(z, start, depth, radius):
        return Solid.make_cylinder(radius, depth, Plane((start, 0, z), z_dir=(1, 0, 0)))

    # The straight shoulder stops short of the swept corner at the tightest
    # bend. The circular cut lets the next D-shaped cheek turn inside it.
    stop = min(r + 0.1, 0.47 * pitch)

    def cheek(start, depth, incoming):
        end = 0 if incoming else pitch
        opposite = pitch - end
        centre = mid + (-stop if incoming else stop) / 2
        wall = Pos(start + depth / 2, 0, centre) * Box(depth, height, pitch - stop)
        return (wall + disc(end, start, depth, r)) - disc(opposite, start, depth, r + 0.18)

    lug = cheek(x, t, True)
    socket = cheek(x + t + relief, t - relief, False)
    socket -= disc(pitch, x + t, t, pin + 0.25)
    socket -= Solid.make_cone(pin + 0.25, pin + 0.65, 0.4,
                              Plane((width / 2 - 0.4, 0, pitch), z_dir=(1, 0, 0)))
    # A recessed thrust face leaves only the collar in contact at the joint.
    root = Pos(x + t + relief / 2, 0, mid) * Box(relief, height, pitch - 2 * stop)
    for z in (0, pitch):
        root -= disc(z, x + t, relief, r + 0.18)
    plate = lug + root + socket
    plate += disc(0, x + t, relief, 0.3 * height)
    plate += disc(0, x + t + relief, t - relief, pin)
    y = (height - skin) / 2
    bridge = Pos(0, y, mid) * Box(inner_w, skin, bar)
    # +Y is inside the bend. Leave the outer fingers open for cable insertion.
    fingers = Pos(0, -y, mid) * Box(inner_w, skin, bar)
    fingers -= Pos(0, -y, mid) * Box(split, skin + 1, bar + 1)
    latch = Pos(x - 0.55, -height / 2, mid) * Box(0.35, skin * 0.55, bar + 1)
    return (bridge + plate + plate.mirror(Plane.YZ) + fingers - latch).solid()


def _angles(n, pitch, radius):
    if n == 1:
        return [0]
    step = 2 * asin(pitch / (2 * radius))
    turns = ceil(pi / step)
    if n <= turns:
        return [i * step for i in range(n)]
    # Split the remaining turn between the two transitions to straight runs.
    first = (pi - (turns - 2) * step) / 2
    straight = n - turns + 1
    return ([0] * (straight // 2) + [first + i * step for i in range(turns - 1)]
            + [pi] * (straight - straight // 2))


def _bracket(code, end, point, angle):
    # External bracket footprints, in the pin plane. Page 4, plan views.
    near, spacing, diameter = {"E06": (10, 8, 3.2), "E08": (15, 8, 3.2),
                               "E14": (17, 14, 4)}[code[:3]]
    sign = 1 if end else -1
    holes = []
    for i in range(2):
        offset = sign * (near + i * spacing)
        x = sign * (1 - 2 * i) * 5 if code.startswith("E14") else 0
        holes.append([x, point[1] + offset * sin(angle), point[2] + offset * cos(angle)])
    return {"id": "end_bracket" if end else "start_bracket", "role": "external_bracket",
            "axis": [0, cos(angle), -sin(angle)], "center_mm": [(a + b) / 2 for a, b in zip(*holes)],
            "hole_centers_mm": holes, "diameter_mm": diameter,
            **({"slot_length_mm": 6.5} if code.startswith("E14") else {})}


def _build(size, count, radius=None):
    code, h, w, pitch, _ = _variant(size)
    ih, iw = map(float, size.split("x"))
    angles = _angles(count, pitch, radius)
    params = {"size": size}
    label = "link"
    if radius is not None:
        params.update(length_mm=count * pitch, bend_radius_mm=radius)
        label = f"{count} links R{radius}"
    generator = "drag_chain" if radius is not None else "drag_chain_link"
    notes = ("Only the outer envelope, channel, pin pitch, bend radii and external bracket "
             "hole patterns are sourced fit dimensions. Link details are cosmetic. "
             "Bracket patterns project to the pin plane. No screw holes in the links.")
    manifest = layout_manifest(
        generator, params, f"igus-{code.lower()}-{label.replace(' ', '-').lower()}",
        f"igus {code} {size} mm E-Z cable drag chain {label}", "igus", _url(code),
        ["energy chain", "drag chain", "cable carrier", "igus", code, size, NOMINAL[size]],
        "First pin at channel centre", notes)
    split = 5.5 if code.startswith("E06") else 1.5
    manifest["provenance"]["approximated_features"] = [
        "Full-height side plates and D-shaped ends", "Overlapping hinge lugs and sockets",
        "Pin bosses, socket bevels and clearances", "Recessed thrust collars and stop shoulders",
        "Crossbar profiles and latch groove",
        "Split fingers (E06 gap 5.5 mm per drawing, other gaps estimated)",
    ]
    if radius is not None:
        manifest["supplier"]["mpn"] = f"{code}-{radius:03d}-0"
    datums = manifest["datums"]
    ports = datums["ports_and_shafts"]
    point = [0, 0, 0]
    datums["mounting_patterns"].append(_bracket(code, False, point, 0))
    datums["mating_faces"].append({"id": "entry", "normal": [0, 0, -1],
                                    "origin_mm": point, "contact_mm": [(w + iw) / 4, 0, 0]})
    parts = []
    link = _link(w, h, iw, ih, pitch, split)
    ports.append({"id": "pin_0", "axis": [1, 0, 0], "origin_mm": point})
    for i, angle in enumerate(angles):
        parts.append(Pos(*point) * Rot(X=-degrees(angle)) * link)
        axis = [0, sin(angle), cos(angle)]
        ports.append({"id": f"channel_{i}", "axis": axis, "origin_mm": point,
                      "width_mm": iw, "height_mm": ih, "length_mm": pitch})
        point = [x + pitch * d for x, d in zip(point, axis)]
        ports.append({"id": f"pin_{i + 1}", "axis": [1, 0, 0], "origin_mm": point})
    datums["mounting_patterns"].append(_bracket(code, True, point, angles[-1]))
    return (Compound(children=parts) if count > 1 else parts[0]), manifest


def gen_drag_chain_link(size="10.7x10"):
    return _build(size, 1)


def gen_drag_chain(size="10.7x10", length_mm=200, bend_radius_mm=38):
    _, _, _, pitch, radii = _variant(size)
    if type(bend_radius_mm) not in (int, float) or bend_radius_mm not in radii:
        raise ValueError(f"Available bend radii for {size} are {radii} mm")
    if type(length_mm) not in (int, float) or not pitch < length_mm <= MAX_LINKS * pitch:
        raise ValueError(f"Request over one pitch and at most {MAX_LINKS} pitches")
    return _build(size, ceil(length_mm / pitch), int(bend_radius_mm))


def _spec(params):
    # Independent drawing transcription. The assembled cross sections rotate about X.
    series, ih, iw, h, w, pitch = {
        "10.7x10": ("E06", 10.7, 10, 15, 16.5, 20),
        "10.7x16": ("E06", 10.7, 16, 15, 22.5, 20),
        "14.6x20": ("E08", 14.6, 20, 19.3, 28.2, 20),
        "19x25": ("E14", 19, 25, 25, 37, 30.5),
    }[params["size"]]
    count = ceil(params.get("length_mm", pitch) / pitch)
    rows = [("outer width", w, ("solid_bounds", "X"))]
    checks = [Invariant(("closed_solids",), 1), Invariant(("solid_count",), count)]
    if count == 1:
        # Probe under a finger because the insertion split opens the channel.
        gap = 5.5 if series == "E06" else 1.5
        rows.extend([("outer height", h, ("bounds", "Y")),
                     ("pitch", pitch, ("arc_center_span", "X", "Z")),
                     ("inner height", ih, ("section_clearance", 0.5, "Y", iw * 0.4)),
                     ("inner width", iw, ("section_clearance", 0.5, "X", 0))])
        if series == "E06":
            rows.append(("crossbar gap", gap, ("section_clearance", 0.5, "X", -(h + ih) / 4)))
        # The groove cuts 27.5% of the finger thickness.
        removed = (gap + 0.35 * 0.275) * (h - ih) / 2
        checks.extend([Invariant(("inner_loops", 0.5), 0),
                       Invariant(("section_area", 0.5), w * h - iw * ih - removed, 0.001)])
    else:
        # The projected envelope is the pin path expanded by the cheek radius.
        angles = _angles(count, pitch, params["bend_radius_mm"])
        y = z = 0
        r = h / 2
        corners = [(-r, -r), (r, r)]
        for a in angles:
            y, z = y + pitch * sin(a), z + pitch * cos(a)
            corners.extend(((y - r, z - r), (y + r, z + r)))
        for axis, coords in zip("YZ", zip(*corners)):
            checks.append(Invariant(("bounds", axis), max(coords) - min(coords), 0.001))
    return PartSpec(tuple(Dimension(name, value, 0.001, _url(series), 3, measure)
                          for name, value, measure in rows), tuple(checks))


GENERATORS = {
    "drag_chain_link": {"fn": gen_drag_chain_link, "description": "igus E-Z cable drag chain link envelope",
                        "params": {"size": "inner HxW (mm)"}, "fidelity": "envelope",
                        "domain": GENERATOR_DOMAINS["drag_chain_link"]},
    "drag_chain": {"fn": gen_drag_chain, "description": "igus E-Z energy chain assembly, one U bend",
                   "params": {"size": "inner HxW (mm)", "bend_radius_mm": "catalogue radius",
                              "length_mm": "round up to whole pitches, 2–256 links"},
                   "fidelity": "envelope",
                   "domain": GENERATOR_DOMAINS["drag_chain"]},
}
SPEC_TABLES = {"drag_chain_link": _spec, "drag_chain": _spec}

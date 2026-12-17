"""igus E-Z Chain articulated links. The channel runs along +Z and bends toward +Y."""

from math import asin, ceil, cos, degrees, pi, sin, tan

from build123d import Compound, Plane, Polygon, Pos, Rot, extrude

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


def _link(width, height, inner_w, inner_h, pitch, start=0, end=0):
    # Cut adjacent clearance sections on the joint bisector. The miter
    # follows the specified route without introducing a pin or a socket.
    def prism(w, h):
        y = h / 2
        a, b = y * tan(start / 2), y * tan(end / 2)
        section = Plane.YZ * Polygon((-y, -a), (y, a), (y, pitch - b),
                                     (-y, pitch + b), align=None)
        return extrude(section, amount=w / 2, both=True)

    return (prism(width, height) - prism(inner_w, inner_h)).solid()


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
    notes = ("Pitch-length clearance sections with a continuous channel. Hinge hardware, "
             "insertion slots and crossbars omitted. Bracket patterns project to the pin plane.")
    manifest = layout_manifest(
        generator, params, f"igus-{code.lower()}-{label.replace(' ', '-').lower()}",
        f"igus {code} {size} mm E-Z cable drag chain {label}", "igus", _url(code),
        ["energy chain", "drag chain", "cable carrier", "igus", code, size, NOMINAL[size]],
        "First pin at channel centre", notes)
    manifest["provenance"]["approximated_features"] = [
        "Mitered clearance sections omit individual hinge and crossbar details."]
    if radius is not None:
        manifest["supplier"]["mpn"] = f"{code}-{radius:03d}-0"
    datums = manifest["datums"]
    ports = datums["ports_and_shafts"]
    point = [0, 0, 0]
    datums["mounting_patterns"].append(_bracket(code, False, point, 0))
    datums["mating_faces"].append({"id": "entry", "normal": [0, 0, -1],
                                    "origin_mm": point, "contact_mm": [(w + iw) / 4, 0, 0]})
    parts = []
    ports.append({"id": "pin_0", "axis": [1, 0, 0], "origin_mm": point})
    for i, angle in enumerate(angles):
        start = angle - angles[i - 1] if i else 0
        end = angles[i + 1] - angle if i + 1 < count else 0
        link = _link(w, h, iw, ih, pitch, start, end)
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
        rows.extend([("outer height", h, ("bounds", "Y")),
                     ("pitch", pitch, ("bounds", "Z")),
                     ("inner height", ih, ("inner_bounds", 0.5, "Y")),
                     ("inner width", iw, ("inner_bounds", 0.5, "X"))])
        checks.append(Invariant(("inner_loops", 0.5), 1))
    else:
        angles = _angles(count, pitch, params["bend_radius_mm"])
        y = z = 0
        corners = []
        # At a joint the outside edge follows the angle bisector.
        for i in range(count + 1):
            before, after = angles[max(0, i - 1)], angles[min(i, count - 1)]
            axis = (before + after) / 2
            reach = h / (2 * cos((after - before) / 2))
            for r in (-reach, reach):
                corners.append((y + r * cos(axis), z - r * sin(axis)))
            y, z = y + pitch * sin(after), z + pitch * cos(after)
        for axis, coords in zip("YZ", zip(*corners)):
            checks.append(Invariant(("bounds", axis), max(coords) - min(coords), 0.001))
        checks.append(Invariant(("solid_volume",), (w * h - iw * ih) * pitch, 0.001))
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

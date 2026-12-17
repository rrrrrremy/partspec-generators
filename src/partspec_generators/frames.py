"""Turn declared placement axes and mounting datums into STEP transforms."""

from typing import Any

import numpy as np

AXIS_VECTORS = {
    "+X": (1.0, 0.0, 0.0), "-X": (-1.0, 0.0, 0.0),
    "+Y": (0.0, 1.0, 0.0), "-Y": (0.0, -1.0, 0.0),
    "+Z": (0.0, 0.0, 1.0), "-Z": (0.0, 0.0, -1.0),
}

# ---------------------------------------------------------------------------
# Machine-readable datum transforms
#
# Every matrix is 4x4, row-major, homogeneous, and maps coordinates expressed in
# the datum's own frame into the package's canonical STEP coordinates:
#   columns 0..2 are x_axis, y_axis and z_axis (unit, right-handed, x cross y = z),
#   column 3 is the datum origin.
# For a bore or shaft, +Z runs from start_mm to end_mm, which are signed axial
# offsets from center_mm, sorted so start_mm <= end_mm. The sign of `axis` no
# longer matters: the segment is center_mm + t * axis for t in [start_mm, end_mm].
#
# Field contract (published in every record that carries a matrix):
#   center_mm  geometric midpoint of the bore/shaft segment, in STEP coordinates.
#   start_mm   signed offset from center_mm to the low-t end (start_mm <= end_mm).
#   end_mm     signed offset from center_mm to the high-t end.
#   origin_mm  the datum origin = the start_mm end = matrix column 3. For a mating
#              face it is the face datum point. `origin` is the same point.
#   z_axis     matrix column 2: the bore/shaft axis for holes and ports, the outward
#              face normal for mating faces.
#   mate_axis  the direction a mating part approaches from: the outward normal for
#              faces, the axis for holes and ports. A seat mates against a target
#              whose outward axis is opposite (normals oppose); a bore mates
#              coaxially (axes align).
# ---------------------------------------------------------------------------

MATRIX_CONVENTION = (
    "row-major 4x4, column vectors, translation in last column, mm, "
    "local datum frame -> canonical STEP coordinates"
)

def _unit(vector: Any) -> np.ndarray:
    arr = np.asarray([float(x) for x in vector], dtype=float)
    norm = float(np.linalg.norm(arr))
    if norm < 1e-12:
        raise ValueError(f"zero-length vector {vector!r}")
    return arr / norm


def _vector_list(vector: np.ndarray, digits: int = 6) -> list[float]:
    return [round(float(x), digits) or 0.0 for x in vector]


def _perpendicular(z: np.ndarray) -> np.ndarray:
    """Deterministic +X for a +Z direction: project canonical +X (or +Y) onto the plane.

    A +Z datum therefore gets the identity matrix, not an arbitrary -90 deg turn about Z.
    """
    for reference in (np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])):
        x = reference - z * float(reference @ z)
        if float(np.linalg.norm(x)) > 1e-9:
            return _unit(x)
    return np.array([1.0, 0.0, 0.0])


def axis_matrix(origin: Any, z_axis: Any, x_axis: Any | None = None) -> list[list[float]]:
    """4x4 local-to-canonical matrix from an origin, a +Z direction and an optional +X hint."""
    z = _unit(z_axis)
    x = _unit(x_axis) if x_axis is not None else _perpendicular(z)
    x = _unit(x - z * float(x @ z))
    y = np.cross(z, x)
    o = np.asarray([float(v) for v in origin], dtype=float)
    rows = [[x[i], y[i], z[i], o[i]] for i in range(3)]
    return [[round(float(v), 6) or 0.0 for v in row] for row in rows] + [[0.0, 0.0, 0.0, 1.0]]


def frame_matrix(frame: dict[str, Any]) -> list[list[float]] | None:
    """Matrix of the placement frame (origin + primary axis) in STEP coordinates, if it is known."""
    axis = frame.get("primary_axis_vector") or AXIS_VECTORS.get(frame.get("primary_axis") or "")
    if axis is None:
        return None
    return axis_matrix(frame.get("placement_origin_mm") or [0.0, 0.0, 0.0], axis)


def _axis_label(vector: Any) -> str:
    arr = np.asarray([float(v) for v in vector], dtype=float)
    for name, direction in AXIS_VECTORS.items():
        if float(np.linalg.norm(arr - np.asarray(direction))) < 1e-5:
            return name
    return "vector"


def _fmt_point(point: Any) -> str:
    return "(" + ", ".join(f"{round(float(v), 4):g}" for v in point) + ")"


def describe_frame(frame: dict[str, Any]) -> str:
    """One sentence generated from the frame data, so prose and matrix cannot disagree.

    The human feature phrase comes from `origin_feature`; every coordinate and axis name is
    read back out of `frame_matrix`, never typed by hand.
    """
    feature = frame.get("origin_feature") or "Placement datum"
    matrix = frame_matrix(frame)
    if matrix is None:
        return f"{feature}. Placement frame is not established (see frame.inference)."
    origin = [matrix[i][3] for i in range(3)]
    x = [matrix[i][0] for i in range(3)]
    y = [matrix[i][1] for i in range(3)]
    z = [matrix[i][2] for i in range(3)]
    return (
        f"{feature} at {_fmt_point(origin)} mm. Placement frame: "
        f"+X {_axis_label(x)} {_fmt_point(x)}, +Y {_axis_label(y)} {_fmt_point(y)}, "
        f"+Z {_axis_label(z)} {_fmt_point(z)}. "
        "The matrix maps placement-frame coordinates to STEP coordinates."
    )


def _feature_from_definition(definition: str | None) -> str:
    """Recover the human feature phrase from an older hand-written origin sentence."""
    if not definition:
        return "Placement datum"
    head = definition.split(";")[0]
    head = head.split(" is ")[0] if " is " in head else head
    for marker in (" centered", " at ", " through ", ", "):
        if marker in head:
            head = head.split(marker)[0]
    return head.strip().rstrip(",.") or "Placement datum"


def finalize_frame(frame: dict[str, Any]) -> dict[str, Any]:
    """Publish origin_definition as a sentence derived from origin_feature and the matrix."""
    frame.setdefault("origin_feature", _feature_from_definition(frame.get("origin_definition")))
    frame["origin_definition"] = describe_frame(frame)
    return frame


def _matrix_fields(record: dict[str, Any], origin: Any, z_axis: Any, x_axis: Any | None = None) -> None:
    matrix = axis_matrix(origin, z_axis, x_axis)
    record["matrix"] = matrix
    record["origin"] = [matrix[0][3], matrix[1][3], matrix[2][3]]
    record["origin_mm"] = list(record["origin"])
    record["z_axis"] = [matrix[0][2], matrix[1][2], matrix[2][2]]
    record["x_axis"] = [matrix[0][0], matrix[1][0], matrix[2][0]]
    record["matrix_convention"] = MATRIX_CONVENTION


def _segment(center: Any, axis: np.ndarray, depth: float | None) -> tuple[float, float]:
    half = float(depth) / 2.0 if depth else 0.0
    return -half, half


def annotate_datum_transforms(manifest: dict[str, Any]) -> dict[str, Any]:
    """Add `matrix` (plus origin/z_axis/x_axis and start_mm/end_mm) to every datum.

    Idempotent: running it again on an annotated manifest replaces the fields with the same
    values. Only call it for a frame the package is confident in.

    Every record with a matrix also gets `matrix_convention`. center_mm stays the segment
    midpoint; origin_mm/origin/matrix column 3 are the start_mm end. For a port that already
    declares origin_mm, that origin is authoritative and center_mm is recomputed from it, so
    the three fields can never drift apart.
    """
    frame = manifest.setdefault("frame", {})
    matrix = frame_matrix(frame)
    if matrix is not None:
        frame["matrix"] = matrix
        frame["matrix_convention"] = MATRIX_CONVENTION

    datums = manifest.setdefault("datums", {})
    for face in datums.get("mating_faces") or []:
        if not face.get("origin_mm") or not face.get("normal"):
            continue
        normal = _unit(face["normal"])
        _matrix_fields(face, face["origin_mm"], normal)
        face["mate_axis"] = _vector_list(-normal)
        seat = axis_matrix(face["origin_mm"], -normal)
        face["seat_matrix"] = seat
        face["seat_z_axis"] = [seat[0][2], seat[1][2], seat[2][2]]

    for pattern in datums.get("mounting_patterns") or []:
        if not pattern.get("center_mm") or not pattern.get("axis"):
            continue
        axis = _unit(pattern["axis"])
        _matrix_fields(pattern, pattern["center_mm"], axis)
        pattern["mate_axis"] = list(pattern["z_axis"])

    for hole in datums.get("mounting_holes") or []:
        if not hole.get("center_mm") or not hole.get("axis"):
            continue
        axis = _unit(hole["axis"])
        center = np.asarray(hole["center_mm"], dtype=float)
        ends = hole.get("end_centers_mm") or []
        if len(ends) == 2:
            start, end = sorted(float((np.asarray(point, dtype=float) - center) @ axis) for point in ends)
        else:
            start, end = _segment(center, axis, hole.get("depth_mm"))
        hole["start_mm"], hole["end_mm"] = round(start, 4), round(end, 4)
        _matrix_fields(hole, center + start * axis, axis)

    for port in datums.get("ports_and_shafts") or []:
        if not port.get("axis"):
            continue
        axis = _unit(port["axis"])
        length = port.get("length_mm")
        if port.get("origin_mm"):
            origin = np.asarray(port["origin_mm"], dtype=float)
            center = origin + float(length) / 2.0 * axis if length else origin
        else:
            center = np.asarray(port.get("center_mm") or [0.0, 0.0, 0.0], dtype=float)
        ends = port.get("end_centers_mm") or []
        if len(ends) == 2:
            start, end = sorted(float((np.asarray(point, dtype=float) - center) @ axis) for point in ends)
        else:
            start, end = _segment(center, axis, length)
        port["center_mm"] = _vector_list(center)
        port["start_mm"], port["end_mm"] = round(start, 4), round(end, 4)
        _matrix_fields(port, center + start * axis, axis)
    return manifest

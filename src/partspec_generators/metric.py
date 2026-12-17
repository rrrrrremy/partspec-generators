# ISO metric: nominal, tap drill, clearance fine (ISO 273), clearance coarse.
METRIC = [
    ("M1.6", 1.6, 1.25, 1.7, 2.0), ("M2", 2.0, 1.6, 2.2, 2.6), ("M2.5", 2.5, 2.05, 2.7, 3.1),
    ("M3", 3.0, 2.5, 3.2, 3.6), ("M4", 4.0, 3.3, 4.3, 4.8), ("M5", 5.0, 4.2, 5.3, 5.8),
    ("M6", 6.0, 5.0, 6.4, 7.0), ("M8", 8.0, 6.8, 8.4, 10.0), ("M10", 10.0, 8.5, 10.5, 12.0),
    ("M12", 12.0, 10.2, 13.0, 14.5),
]


def fastener_for(d: float) -> tuple[str | None, str | None, str | None]:
    """(hole role, metric size, description) for a bore diameter, or Nones if it fits no metric size.

    Roles: "tap_drill" (the diameter of a metric tap drill), "nominal" (major diameter), "clearance".

    A smooth cylinder has no thread geometry, so none of these is a thread claim: a tap-drill
    diameter is the size a thread would have if the bore were tapped, and a nominal diameter is a
    plain bore or a thread drawn at its major diameter, which geometry cannot tell apart. Callers
    keep the size as a hint only.

    Tap-drill matches win over nominal-diameter matches: Ø2.5 is more often the drill for an M3
    thread than an M2.5 thread drawn at its major diameter, so both readings are given.
    """
    for name, nom, tap, fine, coarse in METRIC:
        if abs(d - tap) <= 0.15:
            alt = next((n for n, nm, *_ in METRIC if abs(d - nm) <= 0.1), None)
            return "tap_drill", name, f"Ø{d:g} bore: {name} tap-drill size (only if the bore is tapped)" + (f", or {alt} at its major diameter" if alt else "")
    for name, nom, tap, fine, coarse in METRIC:
        if abs(d - nom) <= 0.1:  # a plain Ø8 bore and an M8 thread drawn at nominal look the same
            return "nominal", name, f"Ø{nom:g} plain bore, or {name} thread drawn at nominal Ø"
    for name, nom, tap, fine, coarse in METRIC:
        if fine - 0.1 <= d <= coarse + 0.2:
            return "clearance", name, f"{name} clearance hole"
    return None, None, None

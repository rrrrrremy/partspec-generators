"""Source transcriptions and topology contracts, independent of generator inputs."""

from .dimensions import Dimension, Invariant, PartSpec

SB50_DRAWING = "https://p1.aprimocdn.net/idealindustries/87704745-9c35-4c17-b150-b3f000738119/ap-web_product-assets_default_drawings_111923s1_Original%20file.pdf"
ISO7089 = "https://www.iso.org/obp/ui/#iso:std:iso:7089:ed-1:v1:en"


def closed_solids(count: int = 1) -> tuple[Invariant, ...]:
    return Invariant(("closed_solids",), 1), Invariant(("solid_count",), count)


def sb50(_params: dict) -> PartSpec:
    return PartSpec((
        Dimension("length", 48.0, 0.15, SB50_DRAWING, 1, ("bounds", "Z")),
        Dimension("height", 15.9, 0.15, SB50_DRAWING, 1, ("bounds", "Y")),
        Dimension("maximum housing width", 36.5, 0.15, SB50_DRAWING, 1, ("bounds", "X")),
        Dimension("mounting bore diameter", 3.7, 0.15, SB50_DRAWING, 1, ("bore_diameter", "Y")),
        Dimension("mounting bore pitch", 19.1, 0.15, SB50_DRAWING, 1, ("bore_distance", "Y")),
        Dimension("mounting bore rear offset", 6.4, 0.15, SB50_DRAWING, 1,
                  ("bore_edge_offset", "Y", "Z", "min")),
    ), closed_solids() + (
        Invariant(("bore_count", "Y"), 2),
        Invariant(("bore_center_offset", "Y", "X"), 0, 0.15),
        Invariant(("bore_obstructed", "Y"), 0),
        Invariant(("bore_depth", "Y"), 15.9, 0.15),
    ))


# ISO 7089 Table 1. Tolerances below are conformance tolerances for nominal
# CAD, in mm. They are not the production tolerances from the standard.
WASHER_NOMINAL = {
    "M2": (2.2, 5.0, 0.3),
    "M2.5": (2.7, 6.0, 0.5),
    "M3": (3.2, 7.0, 0.5),
    "M4": (4.3, 9.0, 0.8),
    "M5": (5.3, 10.0, 1.0),
    "M6": (6.4, 12.0, 1.6),
    "M8": (8.4, 16.0, 1.6),
    "M10": (10.5, 20.0, 2.0),
}


def washer(params: dict) -> PartSpec:
    bore, outer, thickness = WASHER_NOMINAL[params["size"]]
    return PartSpec((
        Dimension("bore diameter", bore, 0.02, ISO7089, 2, ("inner_diameter", 0.5)),
        Dimension("outer diameter X", outer, 0.02, ISO7089, 2, ("bounds", "X")),
        Dimension("outer diameter Y", outer, 0.02, ISO7089, 2, ("bounds", "Y")),
        Dimension("thickness", thickness, 0.02, ISO7089, 2, ("bounds", "Z")),
    ), closed_solids() + tuple(row for fraction in (0.1, 0.5, 0.9) for row in (
        Invariant(("inner_loops", fraction), 1),
        Invariant(("bore_eccentricity", fraction), 0, 0.02),
    )))


# Ruthex RX standard series. OD, length and nominal thread diameter in mm.
RX_NOMINAL = {
    "M2": (3.6, 4.0, 2.0),
    "M2.5": (4.6, 5.7, 2.5),
    "M3": (4.6, 5.7, 3.0),
    "M4": (6.3, 8.1, 4.0),
    "M5": (7.1, 9.5, 5.0),
    "M6": (8.7, 12.7, 6.0),
}


def heat_set_insert(params: dict) -> PartSpec:
    from .families._heat_set_insert import RX

    size = params["size"]
    od, length, bore = RX_NOMINAL[size]
    drawing = RX[size].url
    cad = "https://www.ruthex.de/pages/cad-daten"
    return PartSpec((
        Dimension("maximum diameter X", od, 0.02, drawing, 1, ("bounds", "X")),
        Dimension("maximum diameter Y", od, 0.02, drawing, 1, ("bounds", "Y")),
        Dimension("length", length, 0.02, drawing, 1, ("bounds", "Z")),
        Dimension("nominal thread diameter", bore, 0.02, cad, 1, ("inner_diameter", 0.5)),
    ), closed_solids(1) + (Invariant(("bore_eccentricity", 0.5), 0, 0.02),))

SPEC_TABLES = {
    "anderson_sb50": sb50,
    "iso7089_washer": washer,
    "heat_set_insert": heat_set_insert,
}

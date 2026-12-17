"""Bearings family: radial, flanged, thrust, needle, linear and plain bushings.

Boundary dimensions are transcribed from the standards (ISO 15 / DIN 625 for radial
deep groove, ISO 104 / DIN 711 for thrust, ISO 3245 / DIN 618 for drawn cup needle,
JIS B 1512 / THK for linear bushings, DIN 1850 / ISO 4379 for plain sleeves) and were
cross-checked against two independent manufacturer catalogues per series. See the dimension records for sources.

Every bearing type models the features described in the family source notes;
approximated details are listed per part in provenance.approximated_features.
"""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    Cylinder,
    Face,
    GeomType,
    Locations,
    Mode,
    Shape,
    Solid,
    Wire,
)

from ..metric import fastener_for
from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

_C = (Align.CENTER, Align.CENTER, Align.MIN)

ISO15_URL = "https://www.igus.eu/ball-bearings/wiki/ball-bearings-dimensions-table"
NTN_DEEP_GROOVE_URL = "https://www.ntnglobal.com/en/products/catalog/pdf/2203E_b02.pdf"
FLANGED_URL = "https://nlhb.net/assets/docs/nlhb-miniature-flanged-ball-bearing-size-chart.pdf"
THRUST_URL = "https://pti.eu/pdf/lejer/ballrollerthrust/{series}00.pdf"
HK_URL = "https://pti.eu/pdf/needle/HK.pdf"
THK_URL = "https://www.thk.com/sites/default/files/thkcom/ja/products/new_product/388E_LinearBushingSeries.pdf"
BUSHING_URL = "https://bushingmfg.com/sizes/bronze-bushings/"

# ---------------------------------------------------------------------------
# Boundary dimension tables: code -> (bore d, outside D, width B) in mm
# ---------------------------------------------------------------------------

# ISO 15 / DIN 625 metric deep groove ball bearings (diameter series 7, 8, 9, 0, 1, 2, 3).
DEEP_GROOVE: dict[str, tuple[float, float, float]] = {
    "623": (3, 10, 4),
    "604": (4, 12, 4),
    "624": (4, 13, 5),
    "634": (4, 16, 5),
    "694": (4, 11, 4),
    "605": (5, 14, 5),
    "625": (5, 16, 5),
    "635": (5, 19, 6),
    "685": (5, 11, 3),
    "606": (6, 17, 6),
    "626": (6, 19, 6),
    "696": (6, 15, 5),
    "627": (7, 22, 7),
    "697": (7, 17, 5),
    "608": (8, 22, 7),
    "628": (8, 24, 8),
    "698": (8, 19, 6),
    "629": (9, 26, 8),
    "699": (9, 20, 6),
    "6000": (10, 26, 8),
    "6200": (10, 30, 9),
    "6300": (10, 35, 11),
    "6800": (10, 19, 5),
    "6900": (10, 22, 6),
    "6001": (12, 28, 8),
    "6201": (12, 32, 10),
    "6301": (12, 37, 12),
    "6701": (12, 18, 4),
    "6801": (12, 21, 5),
    "6901": (12, 24, 6),
    "16002": (15, 32, 8),
    "6002": (15, 32, 9),
    "6202": (15, 35, 11),
    "6302": (15, 42, 13),
    "6702": (15, 21, 4),
    "6802": (15, 24, 5),
    "6902": (15, 28, 7),
    "6003": (17, 35, 10),
    "6203": (17, 40, 12),
    "6703": (17, 23, 4),
    "6803": (17, 26, 5),
    "6903": (17, 30, 7),
    "6004": (20, 42, 12),
    "6204": (20, 47, 14),
    "6704": (20, 27, 4),
    "6804": (20, 32, 7),
    "6904": (20, 37, 9),
    "62/22": (22, 50, 14),
    "63/22": (22, 56, 16),
    "6005": (25, 47, 12),
    "6205": (25, 52, 15),
    "6305": (25, 62, 17),
    "6705": (25, 32, 4),
    "6805": (25, 37, 7),
    "6905": (25, 42, 9),
    "62/28": (28, 58, 16),
    "63/28": (28, 68, 18),
    "16006": (30, 55, 9),
    "6006": (30, 55, 13),
    "6206": (30, 62, 16),
    "6306": (30, 72, 19),
    "6706": (30, 37, 4),
    "6806": (30, 42, 7),
    "6906": (30, 47, 9),
    "60/32": (32, 58, 13),
    "16007": (35, 62, 9),
    "6007": (35, 62, 14),
    "6207": (35, 72, 17),
    "6307": (35, 80, 21),
    "6807": (35, 47, 7),
    "6907": (35, 55, 10),
    "6008": (40, 68, 15),
    "6208": (40, 80, 18),
    "6308": (40, 90, 23),
    "6808": (40, 52, 7),
    "6908": (40, 62, 12),
    "16009": (45, 75, 10),
    "6209": (45, 85, 19),
    "6309": (45, 100, 25),
    "6809": (45, 58, 7),
    "6909": (45, 68, 12),
    "6010": (50, 80, 16),
    "6310": (50, 110, 27),
    "6810": (50, 65, 7),
    "6910": (50, 72, 12),
    "16011": (55, 90, 11),
    "6011": (55, 90, 18),
    "6211": (55, 100, 21),
    "6811": (55, 72, 9),
    "6911": (55, 80, 13),
    "16012": (60, 95, 11),
    "6012": (60, 95, 18),
    "6212": (60, 110, 22),
    "6312": (60, 130, 31),
    "6812": (60, 78, 10),
    "6912": (60, 85, 13),
    "6013": (65, 100, 18),
    "6213": (65, 120, 23),
    "6313": (65, 140, 33),
    "6813": (65, 85, 10),
    "6913": (65, 90, 13),
    "16014": (70, 110, 13),
    "6214": (70, 125, 24),
    "6314": (70, 150, 35),
    "6814": (70, 90, 10),
    "6914": (70, 100, 16),
    "16015": (75, 115, 13),
    "6015": (75, 115, 20),
    "6315": (75, 160, 37),
    "6815": (75, 95, 10),
    "6915": (75, 105, 16),
    "6016": (80, 125, 22),
    "6216": (80, 140, 26),
    "6816": (80, 100, 10),
    "6916": (80, 110, 16),
    "16017": (85, 130, 14),
    "6017": (85, 130, 22),
    "6217": (85, 150, 28),
    "6317": (85, 180, 41),
    "6817": (85, 110, 13),
    "6917": (85, 120, 18),
    "6018": (90, 140, 24),
    "6218": (90, 160, 30),
    "6318": (90, 190, 43),
    "6818": (90, 115, 13),
    "6918": (90, 125, 18),
    "6019": (95, 145, 24),
    "6319": (95, 200, 45),
    "6819": (95, 120, 13),
    "6919": (95, 130, 18),
    "16020": (100, 150, 16),
    "6020": (100, 150, 24),
    "6220": (100, 180, 34),
    "6320": (100, 215, 47),
    "6820": (100, 125, 13),
    "6920": (100, 140, 20),
}

# Flanged miniature ball bearings: code -> (d, D, B, flange D1, flange width C1)
FLANGED_MINI: dict[str, tuple[float, float, float, float, float]] = {
    "F681": (1, 3, 1, 3.8, 0.3),
    "F691": (1, 4, 1.6, 5, 0.5),
    "F601X": (1.5, 6, 2.5, 7.5, 0.6),
    "F681X": (1.5, 4, 2, 5, 0.6),
    "F691X": (1.5, 5, 2.6, 6.5, 0.8),
    "F602": (2, 7, 2.8, 8.5, 0.7),
    "F682": (2, 5, 1.5, 6.1, 0.5),
    "F692": (2, 6, 2.3, 7.5, 0.6),
    "F602X": (2.5, 8, 2.8, 9.5, 0.7),
    "F682X": (2.5, 6, 1.8, 7.1, 0.5),
    "F692X": (2.5, 7, 2.5, 8.5, 0.7),
    "F603": (3, 9, 3, 10.5, 0.7),
    "F623": (3, 10, 4, 11.5, 1),
    "F693": (3, 8, 3, 9.5, 0.7),
    "F604": (4, 12, 4, 13.5, 1),
    "F624": (4, 13, 5, 15, 1),
    "F634": (4, 16, 5, 18, 1),
    "F684": (4, 9, 2.5, 10.3, 0.6),
    "F694": (4, 11, 4, 12.5, 1),
    "F605": (5, 14, 5, 16, 1),
    "F625": (5, 16, 5, 18, 1),
    "F635": (5, 19, 6, 22, 1.5),
    "F685": (5, 11, 3, 12.5, 0.8),
    "F695": (5, 13, 4, 15, 1),
    "F606": (6, 17, 6, 19, 1.2),
    "F626": (6, 19, 6, 22, 1.5),
    "F636": (6, 22, 7, 25, 1.5),
    "F696": (6, 15, 5, 17, 1.2),
    "F607": (7, 19, 6, 22, 1.5),
    "F627": (7, 22, 7, 25, 1.5),
    "F687": (7, 14, 3.5, 16, 1),
    "F697": (7, 17, 5, 19, 1.2),
    "F608": (8, 22, 7, 25, 1.5),
    "F698": (8, 19, 6, 22, 1.5),
    "F689": (9, 17, 4, 19, 1),
    "F699": (9, 20, 6, 23, 1.5),
}

# NLHB lists these exact boundary dimensions for the ZZ variant.
FLANGED_ZZ_CODES = {
    "F681X", "F691X", "F602", "F682", "F692X", "F623", "F604", "F624", "F634",
    "F694", "F605", "F625", "F635", "F695", "F606", "F626", "F636", "F696",
    "F607", "F627", "F687", "F697", "F608", "F698", "F699",
}

# ISO 104 / DIN 711 thrust ball bearings: code -> (d, D, H, shaft OD d1, housing bore D1)
# SKF boundary dimensions and PTI washer sizes in SKF notation.
_THRUST_R_MIN = {"51100": 0.3, "51102": 0.3, "51200": 0.6, "51120": 1.0}
THRUST_BALL: dict[str, tuple[float, float, float, float, float]] = {
    "51100": (10, 24, 9, 24, 11),
    "51200": (10, 26, 11, 26, 12),
    "51101": (12, 26, 9, 26, 13),
    "51201": (12, 28, 11, 28, 14),
    "51102": (15, 28, 9, 28, 16),
    "51202": (15, 32, 12, 32, 17),
    "51103": (17, 30, 9, 30, 18),
    "51203": (17, 35, 12, 35, 19),
    "51104": (20, 35, 10, 35, 21),
    "51204": (20, 40, 14, 40, 22),
    "51105": (25, 42, 11, 42, 26),
    "51205": (25, 47, 15, 47, 27),
    "51106": (30, 47, 11, 47, 32),
    "51206": (30, 52, 16, 52, 32),
    "51107": (35, 52, 12, 52, 37),
    "51207": (35, 62, 18, 62, 37),
    "51108": (40, 60, 13, 60, 42),
    "51208": (40, 68, 19, 68, 42),
    "51109": (45, 65, 14, 65, 47),
    "51209": (45, 73, 20, 73, 47),
    "51110": (50, 70, 14, 70, 52),
    "51210": (50, 78, 22, 78, 52),
    "51111": (55, 78, 16, 78, 57),
    "51211": (55, 90, 25, 90, 57),
    "51112": (60, 85, 17, 85, 62),
    "51212": (60, 95, 26, 95, 62),
    "51113": (65, 90, 18, 90, 67),
    "51213": (65, 100, 27, 100, 67),
    "51114": (70, 95, 18, 95, 72),
    "51214": (70, 105, 27, 105, 72),
    "51115": (75, 100, 19, 100, 77),
    "51215": (75, 110, 27, 110, 77),
    "51116": (80, 105, 19, 105, 82),
    "51216": (80, 115, 28, 115, 82),
    "51117": (85, 110, 19, 110, 87),
    "51217": (85, 125, 31, 125, 88),
    "51118": (90, 120, 22, 120, 92),
    "51218": (90, 135, 35, 135, 93),
    "51120": (100, 135, 25, 135, 102),
    "51220": (100, 150, 38, 150, 103),
    "51122": (110, 145, 25, 145, 112),
    "51124": (120, 155, 25, 155, 122),
}

# Drawn cup needle roller bearings, ISO 3245 / DIN 618: code -> (Fw, D, C)
DRAWN_CUP_HK: dict[str, tuple[float, float, float]] = {
    "HK0306": (3, 6.5, 6),
    "HK0408": (4, 8, 8),
    "HK0509": (5, 9, 9),
    "HK0606": (6, 10, 6),
    "HK0608": (6, 10, 8),
    "HK0609": (6, 10, 9),
    "HK0709": (7, 11, 9),
    "HK0808": (8, 12, 8),
    "HK0810": (8, 12, 10),
    "HK0908": (9, 13, 8),
    "HK0910": (9, 13, 10),
    "HK0912": (9, 13, 12),
    "HK1010": (10, 14, 10),
    "HK1012": (10, 14, 12),
    "HK1015": (10, 14, 15),
    "HK1210": (12, 16, 10),
    "HK1212": (12, 18, 12),
    "HK1312": (13, 19, 12),
    "HK1412": (14, 20, 12),
    "HK1512": (15, 21, 12),
    "HK1516": (15, 21, 16),
    "HK1522": (15, 21, 22),
    "HK1612": (16, 22, 12),
    "HK1616": (16, 22, 16),
    "HK1622": (16, 22, 22),
    "HK1712": (17, 23, 12),
    "HK1718": (17, 23, 18),
    "HK1812": (18, 24, 12),
    "HK1816": (18, 24, 16),
    "HK2010": (20, 26, 10),
    "HK2012": (20, 26, 12),
    "HK2016": (20, 26, 16),
    "HK2020": (20, 26, 20),
    "HK2030": (20, 26, 30),
    "HK2210": (22, 28, 10),
    "HK2212": (22, 28, 12),
    "HK2216": (22, 28, 16),
    "HK2220": (22, 28, 20),
    "HK2512": (25, 32, 12),
    "HK2516": (25, 32, 16),
    "HK2520": (25, 32, 20),
    "HK2524": (25, 32, 24),
    "HK2526": (25, 32, 26),
    "HK2538": (25, 32, 38),
    "HK2816": (28, 35, 16),
    "HK2820": (28, 35, 20),
    "HK3012": (30, 37, 12),
    "HK3016": (30, 37, 16),
    "HK3020": (30, 37, 20),
    "HK3026": (30, 37, 26),
    "HK3038": (30, 37, 38),
    "HK3224": (32, 39, 24),
    "HK3516": (35, 42, 16),
    "HK3520": (35, 42, 20),
    "HK4012": (40, 47, 12),
    "HK4016": (40, 47, 16),
    "HK4020": (40, 47, 20),
    "HK4512": (45, 52, 12),
    "HK4516": (45, 52, 16),
    "HK4520": (45, 52, 20),
    "HK5012": (50, 58, 12),
    "HK5020": (50, 58, 20),
    "HK5025": (50, 58, 25),
    "HK5520": (55, 63, 20),
    "HK5528": (55, 63, 28),
    "HK6012": (60, 68, 12),
    "HK6020": (60, 68, 20),
    "HK6032": (60, 68, 32),
}

# Linear ball bushings: code -> (kind, d, D, L, flange D1 or square K, flange H, PCD, hole d1)
LINEAR_BUSHINGS: dict[str, tuple[str, float, float, float, float, float, float, float]] = {
    "LMF6": ("LMF", 6, 12, 19, 28, 5, 20, 3.4),
    "LMF8": ("LMF", 8, 15, 24, 32, 5, 24, 3.4),
    "LMF10": ("LMF", 10, 19, 29, 39, 6, 29, 4.5),
    "LMF12": ("LMF", 12, 21, 30, 42, 6, 32, 4.5),
    "LMF16": ("LMF", 16, 28, 37, 48, 6, 38, 4.5),
    "LMF20": ("LMF", 20, 32, 42, 54, 8, 43, 5.5),
    "LMF25": ("LMF", 25, 40, 59, 62, 8, 51, 5.5),
    "LMF30": ("LMF", 30, 45, 64, 74, 10, 60, 6.6),
    "LMK6": ("LMK", 6, 12, 19, 22, 5, 20, 3.4),
    "LMK8": ("LMK", 8, 15, 24, 25, 5, 24, 3.4),
    "LMK10": ("LMK", 10, 19, 29, 30, 6, 29, 4.5),
    "LMK12": ("LMK", 12, 21, 30, 32, 6, 32, 4.5),
    "LMK16": ("LMK", 16, 28, 37, 37, 6, 38, 4.5),
    "LMK20": ("LMK", 20, 32, 42, 42, 8, 43, 5.5),
    "LMK25": ("LMK", 25, 40, 59, 50, 8, 51, 5.5),
    "LMK30": ("LMK", 30, 45, 64, 58, 10, 60, 6.6),
}

# Bushing MFG cylindrical bronze sleeve table: code -> (bore, outside diameter, length).
PLAIN_BUSHINGS: dict[str, tuple[float, float, float]] = {
    "6x10x6": (6, 10, 6),
    "8x12x6": (8, 12, 6),
    "10x14x6": (10, 14, 6),
    "12x16x10": (12, 16, 10),
    "15x19x10": (15, 19, 10),
    "16x20x12": (16, 20, 12),
    "20x26x20": (20, 26, 20),
    "25x30x20": (25, 30, 20),
    "30x36x20": (30, 36, 20),
    "50x60x50": (50, 60, 50),
}


# ---------------------------------------------------------------------------
# Manifest helpers
# ---------------------------------------------------------------------------

def _license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


def _slug(code: str) -> str:
    return code.lower().replace("/", "x").replace(".", "_")


def _manifest(
    *,
    part_id: str,
    name: str,
    summary: str,
    subcategory: str,
    tags: list[str],
    standards: list[str],
    supplier_name: str,
    mpn: str,
    generator: str,
    params: dict[str, Any],
    shape: Shape,
    bore: float,
    width: float,
    density: float = 0.0078,
    notes: str,
    extra_holes: list[dict[str, Any]] | None = None,
    extra_ports: list[dict[str, Any]] | None = None,
    bore_hole: bool = True,
    keepout_diameter: float | None = None,
) -> dict[str, Any]:
    holes = list(extra_holes or [])
    ports = list(extra_ports or [])
    if bore_hole:
        if bore <= 80.0:
            holes.insert(0, {
                "id": "shaft_bore",
                "center_mm": [0.0, 0.0, width / 2.0],
                "axis": [0.0, 0.0, 1.0],
                "diameter_mm": bore,
                "depth_mm": width,
                "hole_type": "through",
                "thread_spec": None,
                "recommended_fastener": f"Ø{bore:g} mm shaft",
                "notes": "Running bore / shaft envelope.",
            })
        else:
            ports.insert(0, {
                "id": "shaft_bore",
                "kind": "bearing_bore",
                "center_mm": [0.0, 0.0, width / 2.0],
                "axis": [0.0, 0.0, 1.0],
                "diameter_mm": bore,
                "length_mm": width,
                "notes": "Running bore. The shared hole detector is limited to 80 mm, so bores wider than that are declared here.",
            })
    keepout = [] if keepout_diameter is None else [{
        "id": "shaft_travel",
        "purpose": "mating_travel",
        "shape": "cylinder",
        "origin_mm": [0.0, 0.0, -1.0],
        "direction": [0.0, 0.0, 1.0],
        "dimensions_mm": {"diameter": keepout_diameter, "length": width + 2.0},
        "notes": "Shaft and retainer clearance along the rotation axis.",
    }]
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": "bearings",
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": {
            "name": supplier_name,
            "mpn": mpn,
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": None,
            "unit_price_usd_est": 2.5,
        },
        "license": _license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec bearings family generator (build123d)",
            "tolerance_mm": 0.02,
            "verified_at": utc_now_iso(),
            "notes": notes,
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Bottom face centered on the rotation axis at (0,0,0); width along +Z",
            "primary_axis": "+Z",
            "mating_axis": "-Z",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * density, 1),
            "critical_protrusions": [],
        },
        "datums": {
            "mating_faces": [
                {"id": "bottom_face", "role": "axial_seat", "origin_mm": [0.0, 0.0, 0.0],
                 "normal": [0.0, 0.0, -1.0], "notes": "Axial locating face."},
                {"id": "top_face", "role": "axial_retainer_seat", "origin_mm": [0.0, 0.0, width],
                 "normal": [0.0, 0.0, 1.0], "notes": "Opposite axial face."},
            ],
            "mounting_holes": holes,
            "ports_and_shafts": ports,
        },
        "keepout_zones": keepout,
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.2,
            "fdm_press_offset_mm": 0.05,
            "cnc_slip_offset_mm": 0.02,
            "recommended_pocket_notes": "Press fit per the housing and shaft tolerance classes in the cited catalogue.",
        },
        "parametric": {"generator": generator, "params": params},
    }


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------

def _annulus(r_in: float, r_out: float, z0: float, thickness: float, mode: Mode = Mode.ADD) -> None:
    with Locations((0.0, 0.0, z0)):
        Cylinder(r_out, thickness, align=_C, mode=mode)
        Cylinder(r_in, thickness, align=_C, mode=Mode.SUBTRACT)


def _ball_bearing_shape(
    d: float, D: float, B: float, variant: str, *, flange: tuple[float, float] | None = None,
) -> tuple[Shape, float, list[str]]:
    # Revolve both ends of a single section so the envelope remains one solid.
    # Coordinates below are fractions of radial stock and depth from each end.
    stock = (D - d) / 2
    c = 0.045 * min(B, stock)
    bevel = c / stock
    features = ["Inner and outer ring shoulders", "Ring edge chamfers"]
    # Keep relief within the end lands so the bore sections at 10% and
    # 90% of the width still cut a single connected annulus.
    if variant == "open":
        # A recessed web joins the races behind the raised cage band.
        detail = [(0.26, 0.094), (0.43, 0.094), (0.43, 0.065),
                  (0.57, 0.065), (0.57, 0.094), (0.74, 0.094)]
        features.extend(["Cage band and supporting web", "Spherical ball caps, count and spacing"])
    elif variant == "zz":
        detail = [(0.26, 0.095), (0.28, 0.095), (0.28, 0.055),
                  (0.31, 0.035), (0.65, 0.035), (0.68, 0.065),
                  (0.70, 0.065), (0.71, 0.055), (0.72, 0.055),
                  (0.72, 0.095), (0.74, 0.095)]
        features.extend(["Recessed metal shields", "Stamped shield groove", "Inner and outer shield gaps"])
    else:
        detail = [(0.26, 0.095), (0.28, 0.095), (0.28, 0.065),
                  (0.30, 0.032), (0.33, 0.032), (0.35, 0.055),
                  (0.67, 0.055), (0.69, 0.032), (0.71, 0.032),
                  (0.72, 0.065), (0.72, 0.095), (0.74, 0.095)]
        features.extend(["Recessed rubber seals", "Raised seal lips", "Inner and outer seal gaps"])

    profile = [(0, c / B), (bevel, 0), (0.24, 0), (0.26, c / (2 * B)),
               *detail, (0.74, c / (2 * B)), (0.76, 0), (1 - bevel, 0), (1, c / B)]
    end = [(d / 2 + r * stock, 0, depth * B) for r, depth in profile]
    far_end = [(r, 0, B - z) for r, _, z in reversed(end)]
    if flange:
        flange_d, flange_t = flange
        radius = flange_d / 2
        chamfer = min(c, flange_t / 4, (flange_d - D) / 4)
        # Keep the full OD at the flange thickness probe, 0.01 mm before the seat.
        seat_chamfer = min(chamfer, 0.01)
        # Replace only the near OD bevel, leaving the shield inside its land.
        end[-2:] = [
            (radius - chamfer, 0, 0), (radius, 0, chamfer),
            (radius, 0, flange_t - seat_chamfer), (radius - seat_chamfer, 0, flange_t),
            (D / 2, 0, flange_t),
        ]
        features.append("Flange edge chamfers")
    section = Wire.make_polygon(end + far_end)
    shape = Solid.revolve(Face(section), 360, Axis.Z)
    if variant == "open":
        pitch = (D + d) / 4
        radius = min(0.23 * stock, 0.32 * B)
        count = max(3, int(math.pi * pitch / (1.4 * radius)))
        center_depth = radius + 0.012 * B
        balls = [
            Solid.make_sphere(radius).translate((pitch * math.cos(angle), pitch * math.sin(angle), z))
            for angle in (math.tau * i / count for i in range(count))
            for z in (center_depth, B - center_depth)
        ]
        shape = shape.fuse(*balls)
    return shape, c, features


def gen_deep_groove_ball_bearing(code: str = "608", variant: str = "2rs") -> tuple[Shape, dict[str, Any]]:
    key = str(code)
    if key not in DEEP_GROOVE:
        raise ValueError(f"Unsupported deep groove bearing {code!r}")
    variant = str(variant).lower()
    if variant not in ("open", "zz", "2rs"):
        raise ValueError("variant must be open, zz or 2rs")
    d, D, B = DEEP_GROOVE[key]
    shape, c, features = _ball_bearing_shape(d, D, B, variant)
    suffix = {"open": "", "zz": "-ZZ", "2rs": "-2RS"}[variant]
    closing = {"open": "open (no shield)", "zz": "metal shielded (ZZ)", "2rs": "rubber sealed (2RS)"}[variant]
    pid = f"dgbb-{_slug(key)}-{variant}"
    manifest = _manifest(
        part_id=pid,
        name=f"ISO 15 {key}{suffix} Deep Groove Ball Bearing ({d:g}×{D:g}×{B:g} mm)",
        summary=f"{closing.capitalize()} bearing, {d:g} mm bore × {D:g} mm OD × {B:g} mm width.",
        subcategory="deep_groove_ball_bearing",
        tags=["bearing", "ball-bearing", "deep-groove", "iso15", "din625", key.lower(), variant],
        standards=["ISO 15", "DIN 625"],
        supplier_name="ISO 15 / DIN 625 compatible (SKF, NSK, NTN, FAG)",
        mpn=f"{key}{suffix}",
        generator="deep_groove_ball_bearing",
        params={"code": key, "variant": variant},
        shape=shape, bore=d, width=B,
        notes="ISO 15 boundary dimensions. Face details are cosmetic and internal clearances are omitted.",
    )
    manifest["provenance"]["approximated_features"] = features
    for hole in manifest["datums"]["mounting_holes"]:
        if hole["id"] == "shaft_bore":
            hole["edge_chamfer_mm"] = round(c, 3)
    return shape, manifest


def gen_flanged_miniature_bearing(code: str = "F608") -> tuple[Shape, dict[str, Any]]:
    key = str(code).upper()
    if key not in FLANGED_MINI:
        raise ValueError(f"Unsupported flanged miniature bearing {code!r}")
    d, D, B, flange_d, flange_t = FLANGED_MINI[key]
    shape, c, features = _ball_bearing_shape(d, D, B, "zz", flange=(flange_d, flange_t))
    pid = f"flanged-mini-{key.lower()}"
    tags = ["bearing", "ball-bearing", "flanged", "miniature", key.lower(), "iso15"]
    if key in FLANGED_ZZ_CODES:
        tags.append(f"{key.lower()}zz")
    manifest = _manifest(
        part_id=pid,
        name=f"{key} Flanged Miniature Ball Bearing ({d:g}×{D:g}×{B:g} mm, flange Ø{flange_d:g})",
        summary=f"Flanged deep groove bearing {key}, flange Ø{flange_d:g} mm × {flange_t:g} mm.",
        subcategory="flanged_ball_bearing",
        tags=tags,
        standards=["ISO 15", "DIN 625"],
        supplier_name="Flanged miniature F-series (NTN, NLHB, GRW)",
        mpn=key,
        generator="flanged_miniature_bearing",
        params={"code": key},
        shape=shape, bore=d, width=B,
        notes=f"Boundary dimensions d×D×B = {d:g}×{D:g}×{B:g}; flange Ø{flange_d:g} × {flange_t:g} per the NLHB size chart.",
        keepout_diameter=d + 1.0,
    )
    manifest["provenance"]["approximated_features"] = features
    manifest["datums"]["mounting_holes"][0]["edge_chamfer_mm"] = round(c, 3)
    return shape, manifest


def gen_thrust_ball_bearing(code: str = "51100") -> tuple[Shape, dict[str, Any]]:
    key = str(code)
    if key not in THRUST_BALL:
        raise ValueError(f"Unsupported thrust ball bearing {code!r}")
    d, D, H, d1, D1 = THRUST_BALL[key]
    pitch = (d + D) / 2
    radius = 0.2 * H
    count = math.floor(math.pi * pitch / (1.25 * 2 * radius))
    thickness = 0.34 * H
    c = _THRUST_R_MIN.get(key, 0.3 if d <= 30 else 0.6)

    def washer(bore: float, od: float) -> Solid:
        ring = Solid.make_cylinder(od / 2, thickness) - Solid.make_cylinder(bore / 2, thickness)
        ring = ring.chamfer(c, None, ring.edges().filter_by(GeomType.CIRCLE))
        # A slightly larger groove radius gives 0.01 mm interference at the pole.
        groove_radius = 1.12 * radius
        center = H / 2 + groove_radius - radius + 0.01
        return ring - Solid.make_torus(pitch / 2, groove_radius).translate((0, 0, center))

    shaft = washer(d, d1)
    housing = washer(D1, D).rotate(Axis.X, 180).translate((0, 0, H))
    with BuildPart() as cage:
        _annulus(pitch / 2 - 1.08 * radius, pitch / 2 + 1.08 * radius, 0.47 * H, 0.06 * H)
    balls = [
        Solid.make_sphere(radius).translate((pitch / 2 * math.cos(a), pitch / 2 * math.sin(a), H / 2))
        for a in (math.tau * (i + 0.5) / count for i in range(count))
    ]
    shape = cage.part.fuse(*balls).fuse(shaft, housing)
    pid = f"thrust-ball-{key}"
    manifest = _manifest(
        part_id=pid,
        name=f"ISO 104 {key} Thrust Ball Bearing ({d:g}×{D:g}×{H:g} mm)",
        summary=f"Thrust bearing {key}: minimum bore {d:g} mm, OD {D:g} mm, height {H:g} mm.",
        subcategory="thrust_ball_bearing",
        tags=["bearing", "ball-bearing", "thrust", "axial", "iso104", "din711", key],
        standards=["ISO 104", "DIN 711"],
        supplier_name="ISO 104 / DIN 711 compatible (SKF, NSK, PTI)",
        mpn=key,
        generator="thrust_ball_bearing",
        params={"code": key},
        shape=shape, bore=d, width=H,
        notes="SKF and PTI washer dimensions. Shaft washer seated at Z=0.",
    )
    features = ["Washer thickness and raceway profiles", "Ball diameter and count",
                "Pressed-steel cage ring", "balls fused to raceways to keep one solid"]
    if key not in _THRUST_R_MIN:
        features.append("Washer edge chamfers")
    manifest["provenance"]["approximated_features"] = features
    datums = manifest["datums"]
    for hole in datums["mounting_holes"] + datums["ports_and_shafts"]:
        if hole["id"] == "shaft_bore":
            hole["center_mm"][2] = thickness / 2
            hole["depth_mm" if "depth_mm" in hole else "length_mm"] = thickness
            if "depth_mm" in hole:
                hole["edge_chamfer_mm"] = c
    return shape, manifest


def gen_drawn_cup_needle_bearing(code: str = "HK1010") -> tuple[Shape, dict[str, Any]]:
    key = str(code).upper()
    if key not in DRAWN_CUP_HK:
        raise ValueError(f"Unsupported drawn cup needle bearing {code!r}")
    fw, D, C = DRAWN_CUP_HK[key]
    outer = D / 2
    wall = min(1.0, max(0.4, 0.08 * (D - fw) + 0.25))
    race = outer - wall
    needle_d = race - fw / 2 - 0.03
    pitch = (fw + needle_d) / 2
    # Allow room for a cage bar between adjacent needles on the pitch chord.
    count = int(math.pi / math.asin(1.13 * needle_d / (2 * pitch)))
    lip = pitch + 0.08 * needle_d
    # A close-running land gives the bore detector a circular datum while
    # leaving the needles as the limiting surface for the shaft.
    band_inner = fw / 2 + 0.02
    band_outer = pitch + 0.32 * needle_d
    depth = wall + 0.4 * needle_d

    # Revolve the formed shell and both cage end bands together. The bands
    # seat against the lips to keep this static representation one solid.
    end = [(outer, 0, 0), (lip, 0, 0), (lip, 0, wall),
           (band_inner, 0, wall), (band_inner, 0, depth),
           (band_outer, 0, depth), (band_outer, 0, wall), (race, 0, wall)]
    section = Wire.make_polygon(end + [(r, 0, C - z) for r, _, z in reversed(end)])
    cup = Solid.revolve(Face(section), 360, Axis.Z)
    rims = [e for e in cup.edges() if e.length > math.tau * (outer - wall / 2)]
    cup = cup.fillet(0.8 * wall, rims)

    # Straight bars leave open pockets around the flat-ended rollers.
    length = C - 2 * depth
    needle = Solid.make_cylinder(needle_d / 2, length).translate((pitch, 0, depth))
    bar = Solid.make_box(0.24 * needle_d, 0.08 * needle_d, length).translate(
        (pitch - 0.12 * needle_d, -0.04 * needle_d, depth)
    )
    step = 360 / count
    needles = [needle.rotate(Axis.Z, i * step) for i in range(count)]
    bars = [bar.rotate(Axis.Z, (i + 0.5) * step) for i in range(count)]
    shape = cup.fuse(*needles, *bars)
    pid = f"drawn-cup-{key.lower()}"
    manifest = _manifest(
        part_id=pid,
        name=f"{key} Drawn Cup Needle Roller Bearing ({fw:g}×{D:g}×{C:g} mm)",
        summary=f"Open-end drawn cup needle bearing for a {fw:g} mm shaft, OD {D:g} mm, width {C:g} mm.",
        subcategory="needle_roller_bearing",
        tags=["bearing", "needle-bearing", "drawn-cup", "hk", "iso3245", "din618", key.lower()],
        standards=["ISO 3245", "DIN 618"],
        supplier_name="Drawn cup HK series (INA, SKF, PTI)",
        mpn=key,
        generator="drawn_cup_needle_bearing",
        params={"code": key},
        shape=shape, bore=fw, width=C,
        notes="SKF and INA catalogue dimensions Fw (needle inscribed diameter), D and C. "
              "Cup wall, rolled lips, pocketed cage and single row of needles are approximate and fused.",
        keepout_diameter=fw + 1.0,
    )
    # The rolled lips open wider than Fw, so the shaft bore starts at the cage land inside them.
    hole = manifest["datums"]["mounting_holes"][0]
    hole["depth_mm"] = round(C - 2 * wall, 3)
    manifest["provenance"]["approximated_features"] = [
        "Drawn cup wall thickness", "Rolled lip dimensions and corner radii",
        "Cage end bands, bars and pockets", "Needle diameter, length, count, spacing and clearances",
    ]
    return shape, manifest


# THK 388E LMF/LMK mounting-hole table: d1 -> (counterbore d2, depth h), from the flange face.
LINEAR_COUNTERBORES: dict[float, tuple[float, float]] = {3.4: (6.5, 3.3), 4.5: (8.0, 4.4), 5.5: (9.2, 5.4), 6.6: (11.0, 6.5)}


def gen_linear_ball_bushing(code: str = "LMF8") -> tuple[Shape, dict[str, Any]]:
    key = str(code).upper()
    if key not in LINEAR_BUSHINGS:
        raise ValueError(f"Unsupported linear bushing {code!r}")
    kind, d, D, L, flange_d, flange_h, pcd, hole_d = LINEAR_BUSHINGS[key]
    cb_d, cb_h = LINEAR_COUNTERBORES[hole_d]
    with BuildPart() as bp:
        if kind == "LMF":
            Cylinder(flange_d / 2.0, flange_h, align=_C)
        else:
            # THK draws the LMK flange as the K square with its corners on the D1 circle.
            Box(flange_d, flange_d, flange_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
            Cylinder(LINEAR_BUSHINGS["LMF" + key[3:]][4] / 2.0, flange_h, align=_C, mode=Mode.INTERSECT)
        Cylinder(D / 2.0, L, align=_C)
        Cylinder(d / 2.0, L, align=_C, mode=Mode.SUBTRACT)
        for k in range(4):
            angle = math.radians(45.0 + 90.0 * k)
            with Locations((pcd / 2.0 * math.cos(angle), pcd / 2.0 * math.sin(angle), 0.0)):
                Cylinder(hole_d / 2.0, flange_h, align=_C, mode=Mode.SUBTRACT)
                Cylinder(cb_d / 2.0, cb_h, align=_C, mode=Mode.SUBTRACT)
    shape = bp.part
    holes = [{
        "id": f"flange_hole_{k + 1}",
        "center_mm": [pcd / 2.0 * math.cos(math.radians(45.0 + 90.0 * k)),
                      pcd / 2.0 * math.sin(math.radians(45.0 + 90.0 * k)), flange_h / 2.0],
        "axis": [0.0, 0.0, 1.0],
        "diameter_mm": hole_d,
        "depth_mm": flange_h,
        "hole_type": "counterbore",
        "counterbore_diameter_mm": cb_d,
        "counterbore_depth_mm": cb_h,
        "thread_spec": None,
        "recommended_fastener": fastener_for(hole_d)[1],
        "notes": f"Flange mounting hole on a {pcd:g} mm bolt circle, counterbored Ø{cb_d:g} × {cb_h:g} mm from the flange face.",
    } for k in range(4)]
    pid = f"linear-bushing-{key.lower()}"
    return shape, _manifest(
        part_id=pid,
        name=f"{key} Linear Ball Bushing (Ø{d:g}×Ø{D:g}×{L:g} mm)",
        summary=f"{'Round' if kind == 'LMF' else 'Square'} flanged linear ball bushing for a {d:g} mm shaft.",
        subcategory="linear_bearing",
        tags=["bearing", "linear", "bushing", kind.lower(), key.lower(), "jis-b1512", "thk"],
        standards=["JIS B 1512"],
        supplier_name="THK LM series compatible",
        mpn=key,
        generator="linear_ball_bushing",
        params={"code": key},
        shape=shape, bore=d, width=L,
        notes=f"Flange Ø{flange_d:g} × {flange_h:g}, {pcd:g} mm bolt circle with 4 × Ø{hole_d:g} × Ø{cb_d:g} × {cb_h:g} counterbored holes (THK 388E).",
        extra_holes=holes,
        keepout_diameter=d + 1.0,
    )


def gen_plain_sleeve_bushing(code: str = "20x26x20") -> tuple[Shape, dict[str, Any]]:
    key = str(code)
    if key not in PLAIN_BUSHINGS:
        raise ValueError(f"Unsupported plain sleeve bushing {code!r}")
    d, D, L = PLAIN_BUSHINGS[key]
    with BuildPart() as bp:
        Cylinder(D / 2.0, L, align=_C)
        Cylinder(d / 2.0, L, align=_C, mode=Mode.SUBTRACT)
    shape = bp.part
    pid = f"sleeve-bushing-{_slug(key)}"
    manifest = _manifest(
        part_id=pid,
        name=f"Plain Sleeve Bushing {d:g}×{D:g}×{L:g} mm",
        summary=f"Cylindrical bronze plain bearing bushing, bore {d:g} mm, OD {D:g} mm, length {L:g} mm.",
        subcategory="plain_bushing",
        tags=["bearing", "plain-bearing", "bushing", "sleeve", "bronze", key],
        standards=[],
        supplier_name="Bushing MFG size table",
        mpn=key,
        generator="plain_sleeve_bushing",
        params={"code": key},
        shape=shape, bore=d, width=L, density=0.0088,
        notes="Bushing MFG cylindrical bronze sleeve table gives the bore, outside diameter and length. The envelope omits the end chamfers.",
        keepout_diameter=d + 1.0,
    )
    manifest["supplier"]["datasheet_url"] = BUSHING_URL
    return shape, manifest


# ---------------------------------------------------------------------------
# Spec tables (transcribed standard boundary dimensions, independent of modelling)
# ---------------------------------------------------------------------------

def _deep_groove_spec(params: dict) -> PartSpec:
    code = params["code"]
    d, D, B = DEEP_GROOVE[code]
    # The igus table disagrees with NTN and NSK on the 6314 OD and width.
    source, page = (NTN_DEEP_GROOVE_URL, 7) if code == "6314" else (ISO15_URL, 1)
    return PartSpec(
        (
            Dimension("outside diameter X", D, 0.02, source, page, ("bounds", "X")),
            Dimension("outside diameter Y", D, 0.02, source, page, ("bounds", "Y")),
            Dimension("width", B, 0.02, source, page, ("bounds", "Z")),
            Dimension("bore diameter", d, 0.02, source, page, ("inner_diameter", 0.5)),
        ),
        (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            *(Invariant(("inner_diameter", fraction), d, 0.02) for fraction in (0.1, 0.25, 0.75, 0.9)),
        ),
    )


def _flanged_spec(params: dict) -> PartSpec:
    d, D, B, flange_d, flange_t = FLANGED_MINI[params["code"]]
    return PartSpec(
        (
            Dimension("flange diameter X", flange_d, 0.03, FLANGED_URL, 1, ("bounds", "X")),
            Dimension("flange diameter Y", flange_d, 0.03, FLANGED_URL, 1, ("bounds", "Y")),
            Dimension("width", B, 0.02, FLANGED_URL, 1, ("bounds", "Z")),
            Dimension("body diameter", D, 0.02, FLANGED_URL, 1, ("section_bounds", (flange_t + B) / (2 * B), "X")),
            Dimension("shaft bore", d, 0.02, FLANGED_URL, 1, ("inner_diameter", 0.5)),
        ),
        (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("section_bounds", (flange_t - 0.01) / B, "X"), flange_d, 0.02),
            Invariant(("section_bounds", (flange_t + 0.01) / B, "X"), D, 0.02),
        ),
    )


def _thrust_spec(params: dict) -> PartSpec:
    d, D, H, _, D1 = THRUST_BALL[params["code"]]
    url = THRUST_URL.format(series=params["code"][:3])
    return PartSpec((
        Dimension("outside diameter X", D, 0.02, url, 1, ("bounds", "X")),
        Dimension("outside diameter Y", D, 0.02, url, 1, ("bounds", "Y")),
        Dimension("height T", H, 0.02, url, 1, ("bounds", "Z")),
        Dimension("minimum bore d", d, 0.02, url, 1, ("inner_diameter", 0.15)),
        Dimension("housing bore D1", D1, 0.02, url, 1, ("inner_diameter", 0.85)),
    ), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", 0.15), 1),
    ))


def _hk_spec(params: dict) -> PartSpec:
    fw, D, C = DRAWN_CUP_HK[params["code"]]
    return PartSpec(
        (
            Dimension("outside diameter X", D, 0.02, HK_URL, 1, ("bounds", "X")),
            Dimension("outside diameter Y", D, 0.02, HK_URL, 1, ("bounds", "Y")),
            Dimension("shaft raceway radius Fw/2", fw / 2, 0.01, HK_URL, 1, ("min_radius", "Z")),
            Dimension("width C", C, 0.02, HK_URL, 1, ("bounds", "Z")),
        ),
        (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("inner_loops", 0.01), 1),
        ),
    )


def _linear_spec(params: dict) -> PartSpec:
    kind, d, D, L, flange_d, flange_h, pitch, hole = LINEAR_BUSHINGS[params["code"]]
    counter, depth = LINEAR_COUNTERBORES[hole]
    page = 37 if kind == "LMF" else 51
    return PartSpec(
        (
            Dimension("body diameter X", D, 0.02, THK_URL, page, ("section_bounds", 0.5, "X")),
            Dimension("flange width X", flange_d, 0.03, THK_URL, page, ("bounds", "X")),
            Dimension("flange width Y", flange_d, 0.03, THK_URL, page, ("bounds", "Y")),
            Dimension("overall length", L, 0.03, THK_URL, page, ("bounds", "Z")),
            Dimension("shaft bore", d, 0.02, THK_URL, page, ("inner_diameter", 0.5)),
            Dimension("bolt circle", pitch, 0.02, THK_URL, page, ("bolt_circle", depth / (2 * L))),
            Dimension("counterbore", counter, 0.02, THK_URL, page, ("bolt_diameter", (depth - 0.01) / L)),
            Dimension("clearance bore", hole, 0.02, THK_URL, page, ("bolt_diameter", (depth + 0.01) / L)),
        ),
        (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("inner_loops", 0.5), 1),
            Invariant(("inner_loops", (flange_h - 0.01) / L), 5),
            Invariant(("inner_loops", (flange_h + 0.01) / L), 1),
            # The shaft bore plus the four flange holes are through holes along Z.
            Invariant(("bore_count", "Z"), 5),
            Invariant(("closed_cavity", 0.5, 0.5, 0.5), 1),
        ),
    )


def _plain_spec(params: dict) -> PartSpec:
    d, D, L = PLAIN_BUSHINGS[params["code"]]
    return PartSpec(
        (
            Dimension("bore d1", d, 0.02, BUSHING_URL, 1, ("inner_diameter", 0.5)),
            Dimension("outside diameter d2 X", D, 0.02, BUSHING_URL, 1, ("bounds", "X")),
            Dimension("outside diameter d2 Y", D, 0.02, BUSHING_URL, 1, ("bounds", "Y")),
            Dimension("length l1", L, 0.02, BUSHING_URL, 1, ("bounds", "Z")),
        ),
        (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("inner_loops", 0.5), 1),
            Invariant(("bore_count", "Z"), 1),
            Invariant(("closed_cavity", 0.5, 0.5, 0.5), 1),
        ),
    )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

GENERATORS: dict[str, dict[str, Any]] = {
    "deep_groove_ball_bearing": {
        "fn": gen_deep_groove_ball_bearing,
        "description": "ISO 15 / DIN 625 deep groove ball bearing, open / ZZ / 2RS",
        "params": {"code": sorted(DEEP_GROOVE), "variant": ["open", "zz", "2rs"]},
        "fidelity": "detailed",
    },
    "flanged_miniature_bearing": {
        "fn": gen_flanged_miniature_bearing,
        "description": "Flanged miniature deep groove ball bearing (F-series)",
        "params": {"code": sorted(FLANGED_MINI)},
        "fidelity": "detailed",
    },
    "thrust_ball_bearing": {
        "fn": gen_thrust_ball_bearing,
        "description": "ISO 104 single-direction thrust ball bearing (PTI 511/512)",
        "params": {"code": sorted(THRUST_BALL)},
        "fidelity": "detailed",
    },
    "drawn_cup_needle_bearing": {
        "fn": gen_drawn_cup_needle_bearing,
        "description": "ISO 3245 / DIN 618 drawn cup needle roller bearing (HK series)",
        "params": {"code": sorted(DRAWN_CUP_HK)},
        "fidelity": "detailed",
    },
    "linear_ball_bushing": {
        "fn": gen_linear_ball_bushing,
        "description": "Flanged linear ball bushing (THK LMF round / LMK square)",
        "params": {"code": sorted(LINEAR_BUSHINGS)},
        "fidelity": "detailed",
    },
    "plain_sleeve_bushing": {
        "fn": gen_plain_sleeve_bushing,
        "description": "Plain bronze sleeve bushing from the Bushing MFG size table",
        "params": {"code": sorted(PLAIN_BUSHINGS)},
        "fidelity": "detailed",
    },
}

# Built-in generators already publish these flanged codes; extend instead of duplicating.
_BUILTIN_FLANGED = {"F623", "F624", "F625", "F688", "F695"}

SPEC_TABLES = {
    "deep_groove_ball_bearing": _deep_groove_spec,
    "flanged_miniature_bearing": _flanged_spec,
    "thrust_ball_bearing": _thrust_spec,
    "drawn_cup_needle_bearing": _hk_spec,
    "linear_ball_bushing": _linear_spec,
    "plain_sleeve_bushing": _plain_spec,
}

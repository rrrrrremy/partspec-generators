import math

import pytest

from partspec_generators import generate, generate_with_manifest


@pytest.mark.parametrize("params,pitch,root,tip,width", [
    ({}, 61.083626, 52.573626, 63.918960, 7.2075),
    ({"chain": "#40", "teeth": 20}, 81.184156, 73.264156, 84.948156, 7.3005),
    ({"chain": "05B", "teeth": 9}, 23.390435, 18.390435, 24.968213, 2.79),
    ({"chain": "#60", "teeth": 60}, 363.994496, 352.084496, 370.626496, 11.9415),
])
def test_iso606_minimum_form(params, pitch, root, tip, width):
    # ISO 606:2004 Table 1, 5.3.2, 5.5.2 and 5.6.2.1. Measure the actual
    # lands and seat midpoints even where opposing teeth do not exist.
    solid, manifest = generate_with_manifest("sprocket_iso606", **params)
    assert solid.is_valid
    assert solid.bounding_box().size.Z == pytest.approx(width)
    face = max(solid.faces(), key=lambda f: f.area)
    edges = face.outer_wire().edges()
    seat = min(edges, key=lambda e: e.radius)
    point = seat.position_at(0.5)
    measured = 2 * math.hypot(point.X, point.Y)
    assert measured == pytest.approx(root, abs=1e-5)
    assert measured + 2 * seat.radius / 1.01 == pytest.approx(pitch, abs=1e-5)
    assert 2 * max(e.radius for e in edges) == pytest.approx(tip, abs=1e-5)
    assert manifest["datums"]["ports_and_shafts"][0]["diameter_mm"] == 10


@pytest.mark.parametrize("bad", [{"teeth": 8}, {"teeth": 61}, {"teeth": 15.5},
                                 {"bore_mm": float("nan")}, {"bore_mm": 51}, {"chain": "04B"}])
def test_invalid_sprocket(bad):
    with pytest.raises(ValueError):
        generate("sprocket_iso606", **bad)

import pytest
from build123d import GeomType

from partspec_generators import generate, generate_with_manifest


@pytest.mark.parametrize("params,d,od,width", [
    ({}, 6, 10, 12), ({"size": "HF0406"}, 4, 8, 6), ({"size": "HF3520"}, 35, 42, 20),
    ({"size": "HFL0615"}, 6, 10, 15), ({"size": "HFL0822"}, 8, 12, 22),
    ({"size": "HFL3530"}, 35, 42, 30),
    ({"size": "CSK8"}, 8, 22, 9), ({"size": "CSK12"}, 12, 32, 10),
    ({"size": "CSK40"}, 40, 80, 22),
])
def test_freewheel_catalog(params, d, od, width):
    shape, manifest = generate_with_manifest("one_way_bearing", **params)
    assert shape.is_valid
    assert tuple(shape.bounding_box().size) == pytest.approx((od, od, width), abs=.01)
    walls = sorted(2 * f.radius for f in shape.faces() if f.geom_type == GeomType.CYLINDER)
    assert walls == pytest.approx([d, od], abs=.01)
    datums = manifest["datums"]
    assert [p["diameter_mm"] for p in datums["ports_and_shafts"]] == [d, od]
    assert [f["origin_mm"][2] for f in datums["mating_faces"]] == [0, width]
    assert datums["free_rotation"]["axis"] == datums["shaft_axis"]["axis"]
    assert datums["free_rotation"]["direction"] == "CCW viewed from +Z"
    assert "↺" in datums["free_rotation"]["notes"]
    assert datums["catalog"]["page"] == (15 if params.get("size", "").startswith("CSK") else 1)


@pytest.mark.parametrize("size", [float("nan"), "HF9999", "CSK12P", "CSK12-2RS"])
def test_invalid_freewheel(size):
    with pytest.raises(ValueError):
        generate("one_way_bearing", size=size)

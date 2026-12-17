import pytest

from partspec_generators import generate, generate_with_manifest


@pytest.mark.parametrize("params,od,oal,ltb,diameter,width", [
    ({}, 1.36, 1.98, .75, 1.38, .42),
    ({"size": "L035"}, .63, .81, .27, .62, .27),
    ({"size": "L075"}, 1.75, 2.13, .82, 1.75, .44),
    ({"size": "L110", "bore_a_mm": 16, "bore_b_mm": 42}, 3.32, 4.22, 1.68, 3.31, .75),
])
def test_lovejoy_jw24_jw25(params, od, oal, ltb, diameter, width):
    shape, manifest = generate_with_manifest("jaw_coupling", **params)
    assert shape.is_valid
    a, spider, b = sorted((s.bounding_box() for s in shape.solids()), key=lambda box: box.min.Z)
    assert shape.bounding_box().size.Z == pytest.approx(oal * 25.4, abs=.01)
    for hub in (a, b):
        assert hub.size.X == pytest.approx(od * 25.4, abs=.01)
        assert hub.size.Z == pytest.approx(ltb * 25.4, abs=.01)
    assert spider.size.X == pytest.approx(diameter * 25.4, abs=.01)
    assert spider.size.Z == pytest.approx(width * 25.4, abs=.01)
    assert a.max.Z <= spider.min.Z + 1e-6 and spider.max.Z <= b.min.Z + 1e-6
    ports = manifest["datums"]["ports_and_shafts"]
    assert [p["axis"] for p in ports] == [[0, 0, 1], [0, 0, -1]]
    faces = {f["id"]: f for f in manifest["datums"]["mating_faces"]}
    for side, port in zip("ab", ports):
        assert faces[f"bore_{side}_wall"]["origin_mm"][0] == port["diameter_mm"] / 2
    assert faces["end_a"]["origin_mm"][2] == 0
    assert faces["end_b"]["origin_mm"][2] == pytest.approx(oal * 25.4)


@pytest.mark.parametrize("bad", [{"size": "L999"}, {"bore_a_mm": float("nan")},
                                 {"bore_b_mm": 19.01}, {"bore_a_mm": 5.99}])
def test_invalid_jaw(bad):
    with pytest.raises(ValueError):
        generate("jaw_coupling", **bad)

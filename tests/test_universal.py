import pytest
from build123d import GeomType

from partspec_generators import generate, generate_with_manifest


@pytest.mark.parametrize("params,od,length,bore,depth,centers", [
    ({}, 22, 48, 10, 12, [24]),
    ({"size": "16-B6"}, 16, 34, 6, 8, [17]),
    ({"size": "70-B35"}, 70, 140, 35, 35, [70]),
    ({"size": "45-B22", "form": "D"}, 45, 145, 22, 22, [47.5, 97.5]),
])
def test_din808_steel_friction_table(params, od, length, bore, depth, centers):
    shape, manifest = generate_with_manifest("universal_joint", **params)
    assert shape.is_valid
    assert tuple(shape.bounding_box().size) == pytest.approx((od, od, length), abs=.01)
    walls = [f for f in shape.faces() if f.geom_type == GeomType.CYLINDER and f.radius < od / 2]
    assert len(walls) == 2
    for wall in walls:
        assert (2 * wall.radius, wall.bounding_box().size.Z) == pytest.approx((bore, depth), abs=.01)
    datums = manifest["datums"]
    assert datums["joint_centers_mm"] == [[0, 0, z] for z in centers]
    assert [face["origin_mm"][2] for face in datums["mating_faces"]] == [0, length]
    for port, sign in zip(datums["ports_and_shafts"], (1, -1), strict=True):
        assert port["axis"] == [0, 0, sign]
        assert port["length_mm"] == depth and port["diameter_mm"] == bore


@pytest.mark.parametrize("bad", [{"size": "X"}, {"form": "K"}, {"bore_mm": float("nan")},
                                 {"bore_mm": 9.99}, {"bore_mm": 10.01}])
def test_invalid_joint(bad):
    with pytest.raises(ValueError):
        generate("universal_joint", **bad)

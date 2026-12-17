import pytest
from build123d import GeomType

from partspec_generators import generate, generate_with_manifest


@pytest.mark.parametrize("series,params,n,d,od,b", [
    ("light", {}, 6, 23, 26, 6),
    ("light", {"size": "8x46x50"}, 8, 46, 50, 9),
    ("light", {"size": "10x112x120"}, 10, 112, 120, 18),
    ("medium", {"size": "6x13x16"}, 6, 13, 16, 3.5),
    ("medium", {"size": "6x23x28"}, 6, 23, 28, 6),
    ("medium", {"size": "8x56x65"}, 8, 56, 65, 10),
    ("medium", {"size": "10x112x125", "length_mm": 6000}, 10, 112, 125, 18),
])
def test_iso14_table_1(series, params, n, d, od, b):
    shape, manifest = generate_with_manifest("spline_shaft", **params)
    assert shape.is_valid
    walls = sorted(2 * f.radius for f in shape.faces() if f.geom_type == GeomType.CYLINDER)
    assert walls == pytest.approx([d] * n + [od] * n, abs=.001)
    flanks = [f for f in shape.faces() if f.geom_type == GeomType.PLANE and abs(f.normal_at().Z) < .001]
    assert len(flanks) == 2 * n
    first = sorted((f for f in flanks if f.center().X > 0 and abs(f.normal_at().Y) > .999),
                   key=lambda f: f.center().Y)
    assert len(first) == 2
    assert first[1].center().Y - first[0].center().Y == pytest.approx(b, abs=.001)
    length = params.get("length_mm", 100)
    assert shape.bounding_box().size.Z == pytest.approx(length)
    datums = manifest["datums"]
    assert datums["catalog"]["series"] == series
    assert datums["ports_and_shafts"][0]["diameter_mm"] == od
    assert len(datums["mating_faces"]) == 2 * n + 2
    assert [f["origin_mm"][2] for f in datums["mating_faces"][:2]] == [0, length]


@pytest.mark.parametrize("params", [
    {"size": "6x23x27"}, {"size": float("nan")}, {"length_mm": float("nan")},
    {"length_mm": 0}, {"length_mm": -1}, {"length_mm": 6000.1},
])
def test_invalid_spline(params):
    with pytest.raises(ValueError):
        generate("spline_shaft", **params)

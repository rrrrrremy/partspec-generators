"""Geometry measured before extraction with build123d 0.13.0, in mm and mm³."""

import json
from pathlib import Path

import pytest
from build123d import Shape, import_step

from partspec_generators import export_step, generate, generate_with_manifest, list_generators

BASELINE = json.loads(Path(__file__).with_name("default_geometry.json").read_text())


def test_listing_matches_the_measured_set():
    listing = list_generators()
    assert set(listing) == set(BASELINE)
    assert json.loads(json.dumps(listing))
    for name, entry in listing.items():
        assert entry["name"] == name
        assert entry["description"] and entry["source"]
        assert set(entry["defaults"]) == set(entry["params"])
        assert entry["offered"]
    listing["iso4762_shcs"]["params"]["size"].clear()
    assert "M4" in list_generators()["iso4762_shcs"]["params"]["size"]


@pytest.mark.parametrize("name", BASELINE)
def test_default_geometry(name):
    shape = generate(name)
    assert isinstance(shape, Shape)
    assert shape.is_valid
    solids = shape.solids()
    assert solids and all(s.is_valid and s.volume > 0 for s in solids)
    assert len(solids) == {"drag_chain": 10, "jaw_coupling": 3}.get(name, 1)
    bounds = shape.bounding_box()
    expected = BASELINE[name]
    assert [*bounds.min, *bounds.max] == pytest.approx(expected["bbox"], rel=1e-6, abs=1e-12)
    assert shape.volume == pytest.approx(expected["volume"], rel=1e-6)


def test_manifest_and_step_round_trip(tmp_path):
    shape, manifest = generate_with_manifest("anderson_sb50")
    assert manifest["frame"]["units"] == "mm"
    assert len(manifest["frame"]["matrix"]) == 4
    holes = manifest["datums"]["mounting_holes"]
    assert len(holes) == 2
    assert all(len(h["matrix"]) == 4 for h in holes)
    json.dumps(manifest)
    path = tmp_path / "housing.step"
    assert export_step(shape, path)
    assert import_step(path).volume == pytest.approx(shape.volume, rel=1e-6)


def test_custom_size_and_invalid_inputs():
    assert generate("linear_rod", length_mm=125).bounding_box().size.Z == pytest.approx(125)
    with pytest.raises(ValueError, match="Unknown generator"):
        generate("no_such_part")
    with pytest.raises(ValueError, match="finite"):
        generate("linear_rod", length_mm=float("nan"))

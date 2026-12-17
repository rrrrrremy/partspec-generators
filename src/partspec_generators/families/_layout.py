"""Clean-room placement envelopes with explicit limits on dimensional coverage."""

from ..metadata import utc_now_iso


def layout_manifest(generator, params, part_id, name, maker, url, tags, origin, notes):
    return {
        "part_id": part_id, "name": name, "summary": notes,
        "category": "machine_parts", "subcategory": generator, "tags": tags,
        "supplier": {"name": maker, "datasheet_url": url, "tier": "clean_room_envelope"},
        "license": {"spdx": "CC0-1.0", "redistributable": True, "commercial_use": True,
                    "ai_training_allowed": True, "attribution": "PartSpec parametric geometry"},
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": f"PartSpec {generator}", "geometry_fidelity": "envelope",
                       "notes": notes, "approximated_features": [notes]},
        "frame": {"units": "mm", "handedness": "right", "primary_axis": "+Z",
                  "mating_axis": "-Z", "origin_feature": origin},
        "envelope": {},
        "datums": {"mating_faces": [], "mounting_patterns": [], "mounting_holes": [],
                   "ports_and_shafts": []},
        "parametric": {"generator": generator, "params": params},
    }

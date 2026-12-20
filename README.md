# partspec-generators

Build 78 kinds of mechanical parts locally with Python 3.11+ and build123d. The package contains the dimensions and drawing references it needs. Generation works offline.

Install in a fresh virtual environment with `python -m pip install partspec-generators`.

```python
from build123d import Pos
from partspec_generators import list_generators, generate, generate_with_manifest, export_step
parts = list_generators()
print(parts["iso4762_shcs"]["defaults"])
screw = generate("iso4762_shcs", size="M4", length_mm=20)
washer = generate("iso7089_washer", size="M4")
print(screw.volume, washer.volume)
housing, manifest = generate_with_manifest("anderson_sb50")
print(manifest["frame"], manifest["datums"]["mounting_holes"])
export_step(Pos(10, 0, 0) * screw, "screw.step")
```

## Choosing a part

`list_generators()` returns a dictionary keyed by name. Each entry includes a description, parameter choices or ranges in `params`, `defaults`, stock combinations in `offered`, model `fidelity`, a dimension or stock `source` and drawing URLs in `citations` where a table is available for the default variant. Each offered case combines its axes independently. Some generators also accept custom lengths. The generator checks the requested combination.

The four families that require a model number use the first listed drawing when omitted. The defaults are `BN8Nut-Tr8*8` for `t8_flange_nut`, `S6BHASNM3` for `hammer_nut`, `8HS11-0204S` for `stepperonline_stepper` and `17HS08-1004S-H` for `nema17_stepper`.

`generate()` returns a build123d shape in millimetres. A drag chain is a compound of individual links. `generate_with_manifest()` returns the same shape plus declared datums, mounting holes, keepouts where available, and model simplifications. The 4×4 matrices map local column vectors to the original STEP coordinates. If you move the shape, apply the same transform to the datums.

Envelopes approximate external dimensions and placement. Details such as threads, rolling elements or contact cavities may be simplified or omitted. Check the cited drawing for the selected variant before relying on a fit.

## Full catalog, BOM checks, and MCP server

This package builds 78 parametric generator families offline. The hosted [PartSpec](https://partspec.dev) hub serves those 78 generators plus 2 additional generators, `axial_fan` and `hex_standoff`, for 80 in total. It also hosts 13,635 STEP models, 1,419 default trusted CC0-1.0 parts, BOM fit checks, and `place_part` placement code.

Connect an AI agent over Streamable HTTP with no API key:

- Hosted MCP endpoint: `https://mcp.partspec.dev/mcp`
- Claude Code: `claude mcp add --transport http partspec https://mcp.partspec.dev/mcp`
- Codex: `codex mcp add partspec --url https://mcp.partspec.dev/mcp`
- Companion MCP repository and agent skill: `https://github.com/rrrrrremy/partspec-mcp`

## Disambiguation

PartSpec CAD, published across `partspec.dev`, `partspec-generators`, and `partspec-mcp`, is a STEP parts catalog and parametric generator suite. It is unaffiliated with `heibench/partspec`, the CAD-as-code verification tool published on PyPI as `partspec`.

## Testing

Run `python -m pip install '.[test]'` and `python -m pytest tests` from this directory. The tests build every default sequentially and compare its bounds and volume to the original implementation on the pinned CAD stack.

The Python package is distributed under the [MIT license](LICENSE). See [PROVENANCE.md](PROVENANCE.md) for sources and prior notices.

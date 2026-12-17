# Provenance

This audit covers version 0.1.0. We traced each moved module through PartSpec's Git history, inspected dependencies, source headers, construction methods and table references, and checked the history for external code or attribution markers. The source history for these files lists one PartSpec author. We found no evidence of implementation code taken from bd_warehouse, cq_warehouse, FreeCAD libraries, Library of Everything or other third-party projects. This is a repository-based review. It cannot prove the absence of unattributed copying outside the recorded history.

“Ours” means PartSpec implementation. Six files marked CC0 below retain their original [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) notices. The package as a whole is distributed under [MIT](LICENSE). Model output metadata is separate from the software license. The cited standards, drawings and vendor CAD files are references only. No rights in those documents or assets are granted here.

Paths are relative to `src/partspec_generators/` except where noted. Dimension records include URLs, page numbers and derivations where available. Some models use only nominal sizes or simplify features. A reference for a dimension does not establish every detail of a model.

| Module | Code origin | Dimension data and other inputs |
|---|---|---|
| `__init__.py` | Ours, new local API | Function signatures, registry metadata and default dimension records |
| `dimensions.py` | Ours, extracted record types | No dimensions, stores citations, tolerances and measurements |
| `domains.py` | Ours | Preferred sizes and model combinations from the standards and vendor tables below, with a source per entry |
| `frames.py` | Ours | Matrix math on declared axes, positions and depths |
| `generators.py` | Ours | ISO 4762, 273, 4032 and 15, DIN 912 and 625, Fasteners.eu, Ruthex RX, Motedis B-type, Anderson SB50 drawing 111923S1 |
| `generators_extended.py` | Ours | ISO 7380-1, 10642, 7089, 4026–4029, 2904, h6 shafts, DIN 985, THK LM, HIWIN G99TE24, Marco AS568, WAGO 221, NLHB F series, GT2 drawing hosted by Adafruit |
| `metadata.py` | Ours | UTC timestamps only |
| `metric.py` | Ours | ISO metric nominal sizes, tap drills and ISO 273 clearance diameters |
| `spec_tables.py` | Ours | ISO 7089 Table 1, Ruthex RX drawings and Anderson SB50 housing drawing |
| `families/__init__.py` | Ours | Module discovery and registration only |
| `families/_heat_set_insert.py` | Ours, CC0 | Ruthex RX product drawings, installation dimensions and PartSpec flute approximation |
| `families/_layout.py` | Ours | Placement fields supplied by the caller |
| `families/_rails_multicore.py` | Ours | Motedis 20×40 and 40×40 slot 6 product dimensions and section measurements |
| `families/_tslot_metric.py` | Ours | End-section dimensions and areas measured on Motedis B-type stock, with archive URLs in SECTIONS |
| `families/anderson.py` | Ours | Anderson Power Products SB, SBS, Powerpole and Pak dimensional drawings |
| `families/bearings.py` | Ours | ISO 15, 104, 3245 and 4379, DIN 625, 711, 618 and 1850, JIS B 1512, igus, NTN, PTI, SKF, NLHB, THK and Bushing MFG tables |
| `families/drag_chain.py` | Ours | igus E-Z Chain E06, E08 and E14 section, pitch and bend radius tables |
| `families/electrical.py` | Ours | EN/IEC 60715 and Phoenix Contact rail drawings, ISO 8820-3 and Littelfuse, IEC 60127-2 and Schurter cartridge drawings |
| `families/linear_motion.py` | Ours | RobotDigg 667 Tr8×8, Motedis slot 6 hammer nuts, HIWIN MGN carriage drawings |
| `families/motor_mounts.py` | Ours, CC0 | Pololu 2257, 2266, 2258 bracket dimension diagrams |
| `families/motors.py` | Ours | StepperOnline model drawings and product pages, including archived copies of drawings |
| `families/nuts_washers.py` | Ours | ISO 4032/4033/4035, 10511, 4161 and 7089–7094, DIN 985, 6923, 557, 562, 1587, 127 B and 6798, fastener supplier tables cited by row |
| `families/pins.py` | Ours, CC0 | ISO 8734 and 2338 dimensions from Fasten.it |
| `families/pololu_n20.py` | Ours, CC0 | Pololu Micro Metal Gearmotors Rev 6.2, pages 4, 7 and 8 |
| `families/profiles.py` | Ours | MISUMI and DF stock, OpenBeam, Motedis sections, EN and DIN 1026-1 steel profiles, Montanstahl and Eurometals tables |
| `families/rails_2020.py` | Ours | OpenBuilds and BulkMan3D rail drawings, Motedis 20×20 slot 6 section measurements |
| `families/screws.py` | Ours | ISO 4762, 7380-1, 10642, 4017, 7045, 14580, 4026–4029, 888 and 10664, Fasten.it, Fasteners.eu and Wermac |
| `families/shaft_collars.py` | Ours, CC0 | DIN 705 Form A, Fasten.it and Fuller Fasteners |
| `families/shaft_supports.py` | Ours, CC0 | MISUMI SK and SHF support drawings |
| `families/transmission.py` | Ours | ISO 53/54 gears, ISO 5294 pulley forms, RoyMech, York, Grob, Pfeifer and Ruland coupler drawings |
| `families/vslot_hardware.py` | Ours | OpenBuilds hardware drawings archived with MIT 2.12 robot course materials, corroborated by BulkMan3D |
| `tests/test_generators.py` (project root) | Ours, new tests | Local model measurements and STEP round trip |

## Other files and exclusions

- `tests/default_geometry.json` contains only six bounding coordinates and a volume per default model. We measured them before extraction at PartSpec revision `8182849f9e3e02779aa03fd683638abc0d9648f4` with build123d 0.13.0 and cadquery-ocp-novtk 8.0.1.1.0. The four required model choices are listed in the README.
- The README, this audit, packaging configuration and source manifest are ours. LICENSE contains the standard MIT text with the PartSpec copyright notice.
- No generator required exclusion for incompatible or unknown code licensing. The package excludes the 40 withdrawn generators and unregistered drafts. No vendor STEP, drawing, photo, third-party model library, executable dependency or external source document is bundled. In particular the Motedis profiles are PartSpec constructions from measurements, with no vendor B-rep files included. The V-slot and motor references on GitHub point to drawings, not code dependencies.

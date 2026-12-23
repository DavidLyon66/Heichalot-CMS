# Verify Building Layers

The `verify-structure-layers.py` utility checks whether a structure asset contains the six basic SVG layer files before structure generation begins.

## Directory structure

Building assets are stored in the local `cms` directory. Each building asset has a `layers` subdirectory containing its individual SVG layers.

```text
cms/
└── asset-000001/
    ├── story.md
    └── layers/
        ├── floorplan.svg
        ├── front.svg
        ├── rear.svg
        ├── left.svg
        ├── right.svg
        └── roof.svg
```

## Required layers

| File | Purpose |
| --- | --- |
| `floorplan.svg` | Building footprint, walls and internal layout. |
| `front.svg` | Front façade geometry. |
| `rear.svg` | Rear façade geometry. |
| `left.svg` | Left-side elevation geometry. |
| `right.svg` | Right-side elevation geometry. |
| `roof.svg` | Roof outline, ridges and other roof geometry. |

All six files are required to pass this basic completeness check. This does not mean that every building model must use all six layers. Optional architectural components, such as `dome-profile.svg`, are not checked.

## Usage

The utility requires Python 3 and Rich. If necessary, install Rich:

```bash
python -m pip install rich
```

Run the utility from the project root, supplying the asset number:

```bash
python verify-structure-layers.py 000001
```

Alternatively, supply the full asset directory name:

```bash
python verify-structure-layers.py asset-000001
```

The asset number is used as supplied; leading zeroes are not added automatically. The `cms` path is relative to the current working directory.

## Example output

```text
Building layers: cms/asset-000001/layers
┏━━━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ Layer         ┃ Status  ┃
┡━━━━━━━━━━━━━━━╇━━━━━━━━━┩
│ floorplan.svg │ Found   │
│ front.svg     │ Found   │
│ rear.svg      │ Missing │
│ left.svg      │ Found   │
│ right.svg     │ Missing │
│ roof.svg      │ Found   │
└───────────────┴─────────┘
4/6 layers found.
```

Rich displays **Found** in green and **Missing** in red.

## Exit status

| Exit code | Meaning |
| --- | --- |
| `0` | All six layer files exist. |
| `1` | One or more layer files are missing. |
| `2` | Invalid command-line arguments (standard argparse behaviour). |

The exit status allows the utility to be used in automated tests and as a preliminary check before running a future building generation utility.

## Scope

The checker is deliberately simple and read-only. It checks for the presence of regular files with the required names. It does not create missing layers, parse SVG contents, validate architectural metadata, check dimensions or verify alignment between building faces. It does not check for `building.json` or `building.glb`. Those checks may be introduced separately as the building pipeline develops.

## Related documentation

- [Structure setup](structure-setup.md)
- [Architectural geometry](architecture-geometry.md)
- [Structure GLB assets](structure-glb.md)
- [File storage](file-storage.md)
- [Verify town layers](verify-town-layers.md)

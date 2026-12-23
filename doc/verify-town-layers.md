# Verify Town Layers

The `verify-town-layers.py` utility checks whether a town asset contains all seven required SVG layer files before town generation begins.

## Directory structure

Town assets are stored in the local `cms` directory. Each town asset has a `layers` subdirectory containing its individual SVG layers.

```text
cms/
└── asset-000001/
    ├── story.md
    └── layers/
        ├── terrain.svg
        ├── ground.svg
        ├── water.svg
        ├── roads.svg
        ├── streets.svg
        ├── blocks.svg
        └── buildings.svg
```

## Required layers

| File | Purpose |
| --- | --- |
| `terrain.svg` | Topography and elevation information. |
| `ground.svg` | Ground surfaces and land areas. |
| `water.svg` | Rivers, lakes and other bodies of water. |
| `roads.svg` | Main roads and transport routes. |
| `streets.svg` | Local streets and lanes. |
| `blocks.svg` | Town blocks and parcels. |
| `buildings.svg` | Building footprints and asset placement. |

All seven files are required by the checker, even where a particular layer contains no geographical features.

## Usage

The utility requires Python 3 and Rich. If necessary, install Rich:

```bash
python -m pip install rich
```

Run the utility from the project root, supplying the asset number:

```bash
python verify-town-layers.py 000001
```

Alternatively, supply the full asset directory name:

```bash
python verify-town-layers.py asset-000001
```

The asset number is used as supplied; leading zeroes are not added automatically. The `cms` path is relative to the current working directory.

## Example output

```text
Town layers: cms/asset-000001/layers
┏━━━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ Layer         ┃ Status  ┃
┡━━━━━━━━━━━━━━━╇━━━━━━━━━┩
│ terrain.svg   │ Found   │
│ ground.svg    │ Found   │
│ water.svg     │ Missing │
│ roads.svg     │ Found   │
│ streets.svg   │ Found   │
│ blocks.svg    │ Missing │
│ buildings.svg │ Found   │
└───────────────┴─────────┘
5/7 layers found.
```

Rich displays **Found** in green and **Missing** in red.

## Exit status

| Exit code | Meaning |
| --- | --- |
| `0` | All seven layer files exist. |
| `1` | One or more layer files are missing. |
| `2` | Invalid command-line arguments (standard argparse behaviour). |

The exit status allows the utility to be used in automated tests and as a preliminary check before running a future town assembly utility.

## Scope

The checker is deliberately simple and read-only. It checks for the presence of regular files with the required names. It does not create missing layers, parse SVG contents, validate geographical metadata or verify coordinate alignment. Those checks may be introduced separately as the town-building pipeline develops.

## Related documentation

- [Layer setup](layer-setup.md)
- [Town map setup](map-setup.md)
- [File storage](file-storage.md)

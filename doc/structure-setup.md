# Building setup

**Status: individual building reconstruction is experimental and implemented in part; town integration is proposed.**

The building modeller reconstructs individual historical buildings from photographs, traced architectural geometry and known measurements. The town map establishes where those buildings belong.

![Building footprints and extruded geometry](../images/building-layers.svg)

## Existing workflow

1. Select a photograph and trace named faces and architectural features using `trace-structure.py`.
2. Supply known measurements and rectify the façade where possible.
3. Save the architectural geometry as JSON.
4. Use `exportblender.py` to generate a Blender Python script and construct the building shell.

For example, from the repository root:

```bash
python trace-structure.py examples/2026-09-18-082930.png
python exportblender.py examples/2026-09-18-082930.json examples/building.py
```

The generated script can be run in Blender. See the [README](README.md) for the existing controls and installation instructions.

## Building data

The basic representation is named faces and polylines containing points. A simple building may contain a front wall, rear wall, left and right walls, floor and two roof slopes. Doors, windows and arches can be recorded as named features.

Original image points are retained separately from rectified or metric coordinates. Known measurements are independent constraints, not replacements for photographic observations. For example:

```json
{
  "knowns": [
    {"feature": "synagogue-face", "dimension": "width", "value": 8.42, "unit": "m"},
    {"feature": "building", "dimension": "depth", "value": 25.0, "unit": "m"}
  ]
}
```

Estimated dimensions should be distinguished from verified measurements. Perspective rectification and metric scaling are separate operations.

## Matching buildings to the town map

The proposed SVG map assigns each building footprint a unique ID. A footprint can initially be extruded to a simple building shell, or linked to an existing architectural JSON model:

```xml
<g id="buildings">
  <polygon id="building-01"
           data-height="8.5"
           data-model="examples/2026-09-18-082930.json"
           points="600,400 620,400 620,440 600,440"/>
</g>
```

The path is relative to the town SVG file (this example assumes the map is in the repository root). The footprint and dimensions above are illustrative, not a surveyed placement of the example building.

A future importer must align the model's base, orientation and metric dimensions with its footprint. It should report mismatches rather than silently stretch a measured architectural model. Buildings without a detailed model can remain simple extruded footprints.

## Proposed building setup utility

A future `building-setup.py` could provide the connection between the town map and individual building models. Its initial responsibilities would be to read building footprints, associate model files with building IDs, determine placement and orientation, and provide simple placeholder geometry where a model is unavailable.

This utility is a design proposal, not an existing program or command-line interface. It should reuse the current architectural JSON and Blender exporter rather than introduce a second building geometry format.

Later development may add photographic façade textures, UV texture atlases, roof and wall materials, and repeated architectural features. These improvements can be made independently of the town map.

See [Town map setup](map-setup.md) for the shared geographical coordinate system and SVG layer design.

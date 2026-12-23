# Building assets — GLB

GLB (binary glTF 2.0) is the standard renderable building asset format for Old Jewish Town Modeller. It packages the exterior geometry and its visual appearance into a single portable file, independent of Blender's native project format.

![Building GLB structure](../images/building-glb-structure.svg)

## File responsibilities

| Format | Responsibility |
| --- | --- |
| SVG | Town layout, building footprints, geographical positioning and dated layers. |
| JSON | Architectural control points, known measurements, historical metadata and reconstruction parameters. |
| GLB | Renderable building geometry, UV coordinates, materials and embedded textures. |

A GLB can contain multiple named meshes, object hierarchies and optional custom metadata. It does not replace the architectural JSON or preserve the full Blender editing history, procedural modifiers or original construction curves.

## Building files

```text
buildings/
├── building-0001.json
├── building-0001.glb
├── building-0002.json
└── building-0002.glb
```

The JSON and GLB share a stable building identifier. The JSON preserves the architectural information and source provenance; the GLB represents the resulting exterior model. Original photographs and editable source files may be retained separately.

A human modeller can also supply a GLB directly, without using the photographic geometry tracer. Its accompanying JSON may initially contain only identification, known dimensions, historical dates and source information. Unknown measurements must not be invented.

## Integration with the town map

```xml
<polygon id="building-0001"
         data-model="buildings/building-0001.glb"
         data-geometry="buildings/building-0001.json"
         points="100,100 120,100 120,140 100,140"/>
```

Paths are relative to the town SVG. For GLB assets, `data-model` identifies the renderable model and `data-geometry` identifies the architectural JSON. Existing JSON-only `data-model` references described in the [layer specification](layer-setup.md) remain valid; the file extension distinguishes the two cases.

The footprint establishes the building's location and orientation. Each asset uses metres, a documented ground-level anchor and a consistent forward direction. The importer handles glTF's Y-up coordinate convention and Blender's Z-up convention. A measured model must not be silently stretched to fit its footprint; discrepancies should be reported. Without a detailed asset, the footprint and known height can define a simple extruded shell.

Historical versions of a building may reference different GLB and JSON files. Earlier versions must remain available rather than being overwritten by modern reconstructions.

## Creating a building asset

1. Model the exterior in Blender or another compatible modelling application.
2. Set the dimensions, ground-level origin and orientation.
3. Assign materials and UV-map the exterior textures, including photographic façades where available.
4. Export the selected building as binary glTF (`.glb`), with textures embedded.
5. Reimport the exported asset to check scale, orientation, geometry and appearance.
6. Save the architectural JSON and reference the asset from the town SVG.

GLB supports standard glTF materials; Blender-specific procedural materials may need baking to image textures before export.

## STL and Blender files

STL is useful for 3D printing and exchanging basic geometry with CAD applications, but it does not provide standard UV coordinates, textures or metric unit metadata. The town modeller does not require native STL support. Blender can perform conversion when needed.

A `.blend` file may be retained as an editable working source, but it is not a required town asset. GLB is the portable representation for both Blender assembly and Three.js visualisation.

## Implementation boundary

This document defines the building asset convention. The existing Blender script exporter remains usable; automatic GLB placement from town SVG files is not yet implemented.

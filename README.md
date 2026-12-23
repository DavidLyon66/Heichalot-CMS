# Old Jewish Town Modeller

![Old Jewish Town Modeller — from archival photograph to digital reconstruction](images/jewish-lost-town-modeller.png)

*Illustrative historical townscape and architectural reconstruction workflow.*

An open-source project for reconstructing and analysing historical Jewish architecture, buildings, streets and towns from archival photographs, architectural geometry and known measurements.

The project uses Python, OpenCV and Blender to turn historical photographs into measurable, editable three-dimensional architectural models.

## Motivation

Many historical Jewish buildings and towns have been destroyed, altered, repurposed or lost through war, displacement and redevelopment. In many cases, photographs, postcards, drawings and historical records remain.

Old Jewish Town Modeller aims to provide practical tools for reconstructing these environments and studying their architectural characteristics. Beyond visual reconstruction, the project seeks to identify recurring geometric patterns, proportions, construction methods and architectural features across different regions and historical periods.

## How it works

![Town modelling data layers](images/data-layers.svg)

The town is described by a single SVG map containing named layers for terrain, ground, water, roads, streets, blocks and building footprints. All layers share a common metric scale and geographical reference. Individual architectural models are linked to their footprints.

See [Layer setup](doc/layer-setup.md) for the technical SVG specification.
See [File storage](doc/file-storage.md) for how Assets are stored in their own structured directory. 

The basic geometric representation is deliberately simple [Architectural geometry](doc/architecture-geometry.md) — layered extrusions, solids and holes, floorplans, roof geometry and rotary extrusions.

Original image coordinates are retained alongside derived metric coordinates. Independently supplied measurements, referred to as *knowns*, provide constraints for reconstructing the building.

The JSON representation is independent of Blender, allowing the same architectural data to be used by other modelling, analysis and visualisation tools.

## Current capabilities

- Interactive tracing of named architectural faces and polylines over photographs.
- Image zooming, panning and editing of previously saved geometry.
- Tracing of arch-topped doors and windows using the project's `torah-gate` and `torah-window` primitives.
- Perspective correction of five-point gabled façades.
- Metric calibration using A4, A3 or custom rectangular references on the architectural plane.
- Recording independent known measurements, including façade width, wall height and building depth.
- Derivation of metric façade coordinates and simple rear-wall geometry.
- Saving and reloading architectural data in JSON format.
- Generation of Blender Python scripts for constructing simple building shells.

The software is currently experimental. Reconstruction accuracy depends on the quality of the photographs, the supplied measurements and the geometric assumptions used.

## Programs

| Program | Description |
| --- | --- |
| `trace-structure.py` | Interactive OpenCV architectural geometry tracer. |
| `exportblender.py`   | Converts architectural JSON into a Blender Python script. |
| `examples/` | Sample photograph, architectural JSON and generated Blender scripts. |

## Getting started

### Requirements

- Python 3
- NumPy
- OpenCV with desktop GUI support
- Blender Python API (`bpy`), for standalone Blender scripting
- Blender desktop application, for interactive viewing and editing of 3D models

Install the Python dependencies from the repository root using a Python version supported by `bpy`:

```bash
python -m pip install -r requirements.txt
```

### 1. Trace a building

```bash
python trace-structure.py examples/2026-09-18-082930.png
```

Create a named polyline, such as `synagogue-face`, and trace the building outline. For a simple gabled façade, select the five points in this order:

```text
                  3
                 / \
                /   \
               4-----2
               |     |
               |     |
               0-----1
```

| Point | Description |
| --- | --- |
| 0 | Lower left corner |
| 1 | Lower right corner |
| 2 | Upper right wall corner |
| 3 | Roof apex |
| 4 | Upper left wall corner |

### 2. Supply known measurements

| Key | Action |
| --- | --- |
| N | Create a named polyline |
| Enter | Finish the polyline |
| I | Add a known measurement |
| H | Enter façade width and wall height |
| Z | Enter building depth |
| K | Calibrate using a rectangular reference |
| R | Rectify a five-point façade |
| G / W | Trace an arch-topped gate or window |
| M | Display metric façade dimensions |
| S | Save architectural JSON |
| Q | Quit |

The JSON file is saved beside the photograph by default and can be reopened for further editing.

### 3. Generate a Blender model

```bash
python exportblender.py examples/2026-09-18-082930.json examples/building.py
```

Open Blender, switch to the Scripting workspace, open the generated `examples/building.py` in the Text Editor and select **Run Script**.

The generated geometry is placed in a collection named `TraceGeometry`. Re-running the generated script rebuilds that collection.

## Architectural data

A known measurement is stored independently of the traced image points. For example:

```json
{
  "knowns": [
    {
      "feature": "synagogue-face",
      "dimension": "width",
      "value": 8.42,
      "unit": "m"
    },
    {
      "feature": "building",
      "dimension": "depth",
      "value": 25.0,
      "unit": "m"
    }
  ]
}
```

The principal data fields include:

| Field | Purpose |
| --- | --- |
| `image_points` | Original traced photographic coordinates |
| `knowns` | Independently supplied dimensions and constraints |
| `plane_points_mm` | Coordinates on a calibrated measurement plane |
| `architecture_points` | Derived architectural coordinates in metres |
| `rear_faces` | Derived rear-wall geometry |

These distinctions allow measurements and reconstructions to be revised without discarding the original photographic observations. Estimated dimensions should be distinguished from independently verified measurements in research records.

## Development direction

The longer-term objective is to move from individual building reconstruction towards streetscapes and complete historical towns.

Planned and experimental areas include:

- Automatic generation of UV texture atlases using rectified historical façades and supplementary brick, stone and roof textures.
- Parametric reconstruction of repeated doors, windows, arches and other architectural features.
- Multiple photographs contributing to a shared building model.
- DXF interchange with architectural modelling tools.
- Architectural drawings and dimensioned documentation in Blender.
- Three.js visualisation of reconstructed buildings and towns.
- Comparison of arch geometry, façade proportions, recurring dimensions and possible historical construction modules.
- Reconstruction of historical streets, marketplaces and town layouts.

## Design documentation

The following documents describe the town-modelling architecture and building integration. The SVG layer specification defines the design; the current software capabilities are listed above.

- [Layer setup](doc/layer-setup.md) — technical SVG layer specification, metadata and coordinate matching.
- [Town map setup](doc/map-setup.md) — SVG layers, geographical metadata and town geometry.
- [Structure GLB assets](doc/structure-glb.md) — portable textured structure models and integration with SVG and JSON.
- [Structure setup](doc/structure-setup.md) — individual structure geometry and integration into the town map.
- [Temporal setup](doc/temporal-setup.md) — dated town snapshots, historical feature lifespans and preservation of earlier states.

## Design principles

1. Keep the underlying geometric representation simple and human-readable.
2. Preserve original photographic observations.
3. Store known measurements independently of calculated geometry.
4. Keep the architectural data independent of any particular rendering application.
5. Distinguish observed features from reconstructed or estimated features.
6. Prefer reproducible geometric methods, with computer vision and machine learning added where useful.

## Project status

Early experimental development. The current focus is the reconstruction of individual buildings from photographs, establishing a reliable architectural data format and improving the Blender export pipeline.

Contributions, historical photographs with appropriate reuse permissions, architectural measurements and documented building plans are welcome.

## Licence

A software licence has not yet been selected. Historical photographs and other source materials may have separate copyright or reuse conditions.

# Architectural Geometry

![Layered architectural façade](../images/geometry-layered-facade.svg)

## Overview

The Old Jewish Town Modeller uses simple geometric descriptions to reconstruct historical buildings from photographs, architectural drawings, floorplans and known measurements.

Rather than manually defining thousands of individual mesh vertices, buildings can be described using a relatively small number of architectural shapes and geometric operations.

SVG provides the two-dimensional geometry, JSON provides architectural measurements and construction parameters, and GLB stores the resulting three-dimensional building.

This approach allows architectural geometry to remain accessible for measurement, modification, historical comparison and mathematical analysis.

## 1. Layered architectural faces

An architectural face can be represented as a series of two-dimensional layers, each having an offset and extrusion depth.

A simple modern glass façade, for example, can be constructed from two layers:

- A continuous glass surface.
- A structural framing layer containing openings.

![Glass façade](../images/geometry-glass-facade.svg)

Historical buildings can be represented using the same principles, with additional layers for masonry, glazing, window surrounds, decorative mouldings, balconies and other architectural features.

![Layered historical façade](../images/geometry-layered-facade.svg)

A single SVG file can contain multiple named groups representing the different architectural layers.

Each layer shares a common two-dimensional coordinate system.

The associated JSON defines the position, extrusion depth and material of each layer.

```json
{
  "name": "front-wall",
  "svg": "front.svg",
  "layers": [
    {
      "name": "glazing",
      "offset": -0.15,
      "depth": 0.02,
      "material": "glass"
    },
    {
      "name": "masonry",
      "offset": 0.0,
      "depth": 0.35,
      "material": "brick"
    },
    {
      "name": "window-surrounds",
      "offset": 0.35,
      "depth": 0.08,
      "material": "sandstone"
    },
    {
      "name": "balconies",
      "offset": 0.35,
      "depth": 0.90,
      "material": "stone"
    }
  ]
}
```

All architectural measurements are expressed in metres.

## 2. Solids and holes

Architectural geometry frequently consists of solid surfaces containing openings.

Examples include:

- Windows and doors.
- Arches and arcades.
- Decorative screens.
- Structural frames.
- Floor and ceiling openings.

SVG compound paths allow solid regions and holes to be represented within the same geometric definition.

![Solid geometry and openings](../images/geometry-solid-holes.svg)

When extruded, these two-dimensional regions become three-dimensional solids containing the corresponding openings.

This reduces the complexity of both the source drawings and the generated geometry.

### Three-dimensional Boolean cuts

Openings are not restricted to flat architectural faces. The same two-dimensional cutting profile can be extruded into a solid, positioned and rotated in three-dimensional space before being subtracted from the target geometry.

For example, arched windows can be cut into a cylindrical dome drum by positioning the cutting solids around its circumference and orienting them radially.

```json
{
  "name": "arched-window-01",
  "operation": "subtract",
  "profile": "arched-window.svg",
  "origin": [6.0, 4.0, 8.5],
  "rotation": [0, 0, 45],
  "depth": 0.8,
  "target": "dome-drum"
}
```

The origin specifies the position in metres, and the rotation specifies the orientation about the X, Y and Z axes in degrees. The cutting profile is extruded along its local normal and transformed into the building coordinate system. The cutting solid must extend through the intended wall thickness.

For a circular arrangement, the repetition operation can calculate the individual positions and rotations. The same method applies to curved façades, angled walls, octagonal towers and sloping roofs.

Blender's Boolean operations can perform these cuts without requiring a separate cylindrical cutting algorithm. Position and rotation are general geometric parameters rather than a new modelling operation.

## 3. Floorplans and vertical extrusions

A floorplan uses the same layered approach as an architectural face, but with extrusion occurring vertically.

![Layered floorplan](../images/geometry-floorplan.svg)

Typical floorplan layers include:

| Layer | Description |
|---|---|
| Floors | Floor slabs and platforms |
| External walls | Building perimeter walls |
| Internal walls | Interior partitions |
| Columns | Structural and decorative columns |
| Voids | Vertical openings |
| Stairs | Staircase footprints |

Walls may be represented as lines, polylines or closed polygons.

Where lines are used, the SVG stroke width can represent the physical thickness of the wall.

```xml
<g id="external-walls">
  <polyline
    points="0,0 12,0 12,8 0,8 0,0"
    stroke-width="0.35"
    fill="none"/>
</g>
```

In this example, one SVG coordinate unit represents one metre, and the external walls have a thickness of 350 mm.

The geometry generator converts the wall lines into solid regions before performing vertical extrusion.

Multiple storeys may use individual floorplans or reuse an existing floorplan at different elevations.

## 4. Vertical voids

Vertical openings can be represented as closed polygons extending between specified elevations.

![Vertical architectural voids](../images/geometry-vertical-voids.svg)

Applications include:

- Stairwells.
- Lift shafts.
- Chimney shafts.
- Courtyards.
- Atriums.

A single void definition may create openings through multiple floors.

```json
{
  "name": "stairwell",
  "operation": "subtract",
  "svg": "floorplan.svg",
  "group": "stairwell",
  "z_start": 0.3,
  "z_end": 9.0,
  "targets": ["floors"]
}
```

The subtraction applies only to the specified architectural solids.

## 5. Roof geometry

Roof geometry can be described using significant architectural lines rather than explicitly defining every roof surface.

![Roof geometry generation](../images/geometry-roof.svg)

A roof drawing may contain:

- Eaves and outer perimeter lines.
- Ridge lines.
- Hip lines.
- Valley lines.

The elevations of these lines are defined using known architectural measurements or JSON metadata.

For a simple gabled roof, the perimeter, ridge line and their respective heights provide sufficient information to generate the roof surfaces.

```json
{
  "roof": {
    "svg": "roof.svg",
    "type": "gable",
    "eaves_height": 5.87,
    "ridge_height": 7.47,
    "thickness": 0.15,
    "material": "terracotta"
  }
}
```

More complex roofs may require additional lines, heights or explicit surface definitions.

## 6. Rotary extrusions

Domes and other rotational architectural features can be represented using a two-dimensional cross-sectional profile rotated around an axis.

![Rotary extrusion](../images/geometry-revolve.svg)

The profile may contain any combination of standard SVG geometric elements, including:

- Straight lines.
- Polylines.
- Circular and elliptical arcs.
- Quadratic Bézier curves.
- Cubic Bézier curves.

The profile defines the radial distance from the rotational axis and the height relative to the component origin.

The same geometric operation can generate a wide variety of historical dome styles.

![Architectural dome profiles](../images/geometry-dome-profiles.svg)

A rotary extrusion is defined by its profile, three-dimensional origin, rotational axis and angular extent.

```json
{
  "name": "central-dome",
  "operation": "revolve",
  "profile": "dome-profile.svg",
  "origin": [6.0, 4.0, 8.5],
  "axis": [0, 0, 1],
  "angle": 360,
  "segments": 32,
  "thickness": 0.15,
  "material": "copper"
}
```

The number of rotational segments determines the angular resolution of the generated geometry.

Rotary extrusions can also be used to generate:

- Spires and cupolas.
- Circular towers.
- Ornamental columns.
- Balusters.
- Finials.
- Circular architectural mouldings.

Non-rotational features can be added as separate architectural components.

## 7. Repeated architectural geometry

Historical buildings frequently contain repeated geometric features.

Windows, arches, columns, balconies and decorative elements may share the same underlying geometry while occupying different positions.

A geometric component can therefore be defined once and reused multiple times.

This reduces the amount of source data and preserves the mathematical relationships between repeated architectural features.

## 8. Fundamental geometric operations

A substantial proportion of architectural geometry can be represented using a small collection of geometric operations.

![Architectural geometric operations](../images/geometry-operations.svg)

| Operation | Application |
|---|---|
| Extrusion | Walls, floors, façades and structural elements |
| Subtraction | Windows, doors, arches and vertical openings |
| Offset | Layered architectural surfaces |
| Surface joining | Roofs and sloping surfaces |
| Rotary extrusion | Domes, spires and ornamental features |
| Repetition | Recurring architectural components |
| Texturing | Photographic and material surface detail |

These operations form the basis of a lightweight architectural geometry system.

## 9. Building asset structure

A building may be represented by a collection of SVG drawings, architectural metadata and a generated GLB asset.

```text
building-0001/
├── building.json
├── building.glb
├── floorplan.svg
├── front.svg
├── rear.svg
├── left.svg
├── right.svg
├── roof.svg
└── dome-profile.svg
```

Not every building requires every file.

A simple building may require only a floorplan, known heights and a roof definition.

A more elaborate building may contain additional architectural faces, floorplans, profiles and individually modelled components.

## 10. Geometry generation

The SVG and JSON files collectively describe the source geometry of a building.

A geometry generation program interprets these files and constructs the corresponding three-dimensional meshes using Blender or another suitable geometry engine.

The resulting building is exported as a GLB asset containing geometry, materials, UV coordinates and textures.

The GLB asset can subsequently be incorporated into a larger town model.

See [Structure GLB assets](structure-glb.md).

The source architectural drawings remain independent of the generated mesh, allowing the building to be modified and regenerated at different levels of geometric detail.

## 11. Architectural analysis

Retaining the underlying geometric definitions provides opportunities for architectural research beyond visual reconstruction.

Buildings can be compared using:

- Physical dimensions.
- Geometric proportions.
- Arch and dome profiles.
- Wall thicknesses.
- Repeated architectural patterns.
- Construction geometry.
- Common mathematical relationships.

The objective is to preserve the architectural information underlying the building rather than merely its visual appearance.

## 12. Scope

The architectural geometry system is intended to provide an economical method of reconstructing historical buildings and towns.

It is not intended to replace a comprehensive CAD or building information modelling system.

Complex architectural components may still be modelled manually and incorporated into the resulting GLB asset.

The geometric operations described in this document establish the design specification. Implementation can proceed incrementally as required by actual building reconstruction projects.

## Related documentation

- [Structure setup](structure-setup.md)
- [Structure GLB assets](structure-glb.md)
- [Town map setup](map-setup.md)
- [Town data layers](layer-setup.md)

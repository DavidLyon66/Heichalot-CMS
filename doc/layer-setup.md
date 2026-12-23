# Layer setup

The town map is a single SVG document containing named groups of geographical and architectural geometry. Each group shares the same coordinate system, geographical reference and metric scale.

![Town data layers](../images/data-layers.svg)

This document defines the SVG interchange format and its interpretation by the town modeller. It is a design specification, not a claim that the importer is already available.

## Layer structure

| Group ID | Geometry | Purpose |
| --- | --- | --- |
| `terrain` | Points and contour polylines | Elevation and topography |
| `ground` | Closed polygons | Land and ground cover |
| `water` | Closed polygons or paths | Rivers, lakes and sea |
| `roads` | Polylines with widths | Main transport routes |
| `streets` | Polylines with widths | Local streets, lanes and paths |
| `blocks` | Closed polygons | Housing blocks, parcels and town squares |
| `buildings` | Closed polygons | Building footprints and model references |

The groups are logical layers, not physically separated elevations. The water group contains all water features, distinguished by `data-type` (`river`, `lake`, `sea`).

## SVG document

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
  <metadata id="map-metadata">
    {
      "name": "Example town",
      "centre": {"latitude": 52.1234, "longitude": 21.1234},
      "origin": [500, 500],
      "metres_per_unit": 1.0,
      "rotation_degrees": 0,
      "gps_crs": "EPSG:4326",
      "year": 1890
    }
  </metadata>
  <g id="terrain"/>
  <g id="ground">
    <polygon id="land-01" points="0,0 1000,0 1000,1000 0,1000"
             fill="#b8c99d"/>
  </g>
  <g id="water">
    <polygon id="river-01" data-type="river"
             points="200,0 250,0 300,1000 250,1000" fill="#79aeca"/>
  </g>
  <g id="roads">
    <polyline id="road-01" points="400,0 400,1000"
              fill="none" stroke="#999999" stroke-width="12"/>
  </g>
  <g id="streets">
    <polyline id="street-01" points="400,350 1000,350"
              fill="none" stroke="#b7ab98" stroke-width="6"/>
  </g>
  <g id="blocks">
    <polygon id="block-01" data-type="housing"
             points="450,400 750,400 750,600 450,600" fill="#d9bb91"/>
  </g>
  <g id="buildings">
    <polygon id="building-01" data-height="8.5"
             data-model="models/building-01.json"
             points="600,420 620,420 620,460 600,460" fill="#a57b61"/>
  </g>
</svg>
```

The coordinates and model reference are illustrative. The example is not a historical survey or a supplied building model.

## Geographical metadata and matching

![Geographical centre and scale](../images/example-town.svg)

- `centre`: WGS84 latitude and longitude of the reference point.
- `origin`: SVG coordinates corresponding to that GPS reference point.
- `metres_per_unit`: real-world metres represented by one SVG coordinate unit.
- `rotation_degrees`: clockwise angle from geographical north to the upward direction of the map.
- `gps_crs`: coordinate reference system of the GPS reference, not of the SVG drawing itself.
- `year`: historical date represented by the map.

At zero rotation, north is up. SVG Y increases downwards. For SVG coordinates `(u, v)` and scale `s`, local Blender coordinates are:

```text
X = (u - origin_x) * s
Y = (origin_y - v) * s
Z = elevation in metres
```

For nonzero rotation, rotate the local X/Y vector clockwise by the specified angle to obtain east/north coordinates. A suitable local geographical projection is required for accurate matching to other maps or GPS positions; the SVG coordinates are not latitude and longitude degrees. Maps of different dates can be aligned using their geographical references and scale.

Resizing the displayed SVG does not alter the metric geometry as long as its viewBox and internal coordinates remain unchanged.

## Geometry conventions

Use unique object IDs and simple polygons and polylines. Widths are expressed in SVG coordinate units (`stroke-width`); building heights and terrain elevations are expressed in metres (`data-height`, `data-elevation`). Use flat terrain at elevation zero where elevation data is unavailable. Curved paths and transforms require conversion to common map coordinates before mesh generation; a minimal importer can reject unsupported geometry explicitly.

Roads and streets form surfaces from their centre lines and widths. Intersections should be joined. Blocks describe land parcels rather than building meshes. Buildings sit on the terrain within their footprints. Water is represented by area geometry, with bridges treated as intentional crossings. Avoid unintended overlaps and coplanar rendering surfaces.

## Building matching

Each footprint has a stable ID. The optional `data-model` attribute references an architectural JSON file relative to the SVG document. The footprint determines the location and orientation; the linked model supplies detailed architectural geometry. Model placement requires a consistent local anchor and orientation; do not silently distort a measured building to fit a footprint. Without a linked model, the footprint and `data-height` define a simple extruded building shell.

See [Structure setup](structure-setup.md) for the architectural model and [Town map setup](map-setup.md) for the overall map workflow.

## Blender conversion

The town exporter reads the named SVG groups using Python XML parsing, converts coordinates to metres and creates corresponding Blender collections. Terrain and ground provide the base, water and transport layers provide surfaces, blocks define parcels, and building polygons are extruded or replaced by linked architectural models. All geometry uses a common origin.

The supplied SVG illustrations explain the layer system; they are not themselves input maps conforming to this specification.

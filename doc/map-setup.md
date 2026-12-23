# Town map setup

**Status: proposed design — SVG town import is not yet implemented.**

The objective is to reconstruct a historical town from a single, editable SVG map. The map describes the location of buildings, streets, land parcels, waterways and terrain independently of the detailed architectural models.

![Proposed town data layers](../images/data-layers.svg)

## Map layers

Each layer is a named SVG group. All groups share the same coordinate system; they are logical layers, not physically elevated sheets.

| Group ID | Purpose |
| --- | --- |
| `terrain` | Elevation contours and topography; initially flat. |
| `ground` | Land surfaces, grass and other ground cover. |
| `water` | Rivers, lakes, sea and other bodies of water. |
| `roads` | Main transport routes. |
| `streets` | Local streets, lanes and pedestrian paths. |
| `blocks` | Housing blocks, land parcels and town squares. |
| `buildings` | Individual building footprints. |

Water features can be distinguished using `data-type` attributes rather than separate layers for every type of waterway.

## Geographical reference and scale

![Map centre and metric scale](../images/example-town.svg)

The SVG contains a metadata element describing its geographical reference. A proposed minimal example follows. Coordinates and names are illustrative, not historical survey data.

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
  <g id="ground"/>
  <g id="water">
    <path id="river-01" data-type="river"
          d="M 200,0 L 250,0 L 300,1000 L 250,1000 Z"
          fill="#79aeca"/>
  </g>
  <g id="roads"/>
  <g id="streets"/>
  <g id="blocks"/>
  <g id="buildings">
    <polygon id="building-01" data-height="8.5"
             points="600,400 620,400 620,440 600,440"
             fill="#a57b61"/>
  </g>
</svg>
```

The GPS centre uses WGS84 latitude and longitude. The drawing itself uses local planar coordinates, not degrees. At zero rotation, north is up and SVG Y increases southwards. For an SVG point `(u, v)`, the local Blender coordinates are `X = (u - origin_x) * metres_per_unit` and `Y = (origin_y - v) * metres_per_unit`, with Z representing elevation in metres. Nonzero rotation is reserved for future support (clockwise from north for the map's upward direction).

Changing the displayed SVG width or height does not change the geographical scale if the viewBox and geometry remain unchanged. A future geographical importer can use a suitable local projection to match maps and GPS coordinates more precisely.

## Geometry and initial implementation

Use closed polygons for blocks, water areas and building footprints. Roads and streets may use polylines with explicit widths in SVG units. The initial exporter should support simple geometry first, with curves and SVG transforms added as needed. The first test should use flat terrain, a river, a bridge, roads, streets, housing blocks and simple extruded buildings.

A proposed `exporttown.py` would read the named groups using Python's XML parser and create corresponding Blender collections. Road surfaces should meet at intersections, blocks should not overlap streets or water unintentionally, and buildings should sit on the ground. Bridges are an intentional exception to water overlap. Avoid coplanar overlapping surfaces in the rendered model.

The earlier raster-based building-footprint experiment provides a starting point for polygon extrusion. No image recognition is required for the SVG import itself.

The supplied SVG illustrations are explanatory diagrams, not yet machine-readable town maps following this proposed schema.

See [Structure setup](structure-setup.md) for linking footprints to individual architectural models.

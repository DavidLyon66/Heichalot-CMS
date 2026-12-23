# Temporal setup

The town modeller represents geographical space and historical time. A medieval town, a town following an invasion or rebuilding programme, and a modern town derived from online maps can all be represented without overwriting earlier historical states.

![Illustrative town snapshots across four historical periods](../images/temporal-layers.svg)

## Historical snapshots

Each SVG map can represent a particular date or period. All snapshots use a common geographical reference, orientation and metric scale, as defined in [Layer setup](layer-setup.md). Where source maps use different coordinate systems, they are aligned to that common reference.

```text
town/
├── town-1450.svg
├── town-1650.svg
├── town-1890.svg
├── town-1939.svg
├── town-2026.svg
└── buildings/
```

These dates are examples, not a reconstruction of a specific town.

## Dating at three levels

| Level | Metadata | Purpose |
| --- | --- | --- |
| SVG file | `year` in map metadata | Default historical date of the snapshot |
| Layer | `data-year` | Date represented by a particular survey or layer |
| Individual element | `data-valid-from`, `data-valid-to` | Period during which a particular feature or version exists |

The file date is the default for undated layers. A layer date can override that default, but does not establish the lifespan of every feature within it. Explicit feature dates take precedence when selecting feature versions. Mixed-date source material must remain identifiable rather than being silently treated as contemporary.

```xml
<g id="buildings" data-year="1650">
  <polygon id="building-0042-v1"
           data-feature-id="building-0042"
           data-valid-from="1480"
           data-valid-to="1655"
           data-date-confidence="estimated"
           data-model="buildings/building-0042-v1.json"
           points="100,100 120,100 120,140 100,140"/>
</g>
```

Validity intervals use an inclusive start and exclusive end. An omitted boundary means unknown unless separately documented; it must not be interpreted as proof that a feature existed indefinitely. Dates may be approximate, and their precision and confidence should be retained.

## Historical evidence and preservation

- Preserve earlier snapshots when buildings, streets, blocks or water features change.
- Keep the historical date represented separate from the source date and the date of digital reconstruction.
- Retain source references and distinguish documented geometry from estimated or reconstructed geometry.
- Use stable feature identifiers for the same identifiable feature across versions, with unique SVG element IDs for each version. A replacement building may have a new feature identity.
- Record destruction, rebuilding, repurposing and other changes where supported by evidence. Do not infer an exact date or cause from missing map features alone.
- Modern online mapping provides a useful geographical baseline, but does not establish medieval street layouts or building positions.
- Dating applies to all layers, including terrain, ground, water, roads, streets, blocks and buildings.

## Historical comparison

A selected date determines the appropriate map snapshot and feature versions. The same geographical reference allows historical maps to be compared or overlaid and supports a timeline control in a Blender or Three.js viewer. Unknown intervals should remain distinguishable from confirmed absence.

Start with separate dated SVG snapshots; shared layers and finer-grained feature histories can be introduced when useful. This document records the temporal design rules; timeline selection is not yet implemented.

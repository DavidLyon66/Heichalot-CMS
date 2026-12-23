# File Storage

The Old Jewish Town Modeller stores architectural assets separately from the software repository. The default data directory is `~/Documents/Old Jewish Town Modeller/`.

## Directory structure

```text
~/Documents/Old Jewish Town Modeller/
├── assets/
│   ├── asset-000001/
│   │   ├── story.md
│   │   ├── building.json
│   │   ├── building.glb
│   │   └── front.svg
│   └── asset-000002/
│       ├── story.md
│       └── town-1890.svg
└── content.db
```

## Asset storage

The storage design is based on the existing Heichalot-CMS infrastructure, using the `asset-` directory prefix instead of `entry-`.

Each asset has its own directory containing a `story.md` file with a YAML metadata header and descriptive documentation, together with any associated photographs, drawings, SVG geometry, JSON data and GLB models. The files required depend on the type of asset.

The existing date, location and metadata conventions are retained. Historical dates are recorded separately from asset creation and modification dates.

The `content.db` SQLite database provides an index of the asset collection for listing and searching.

Existing Heichalot-CMS utilities, including `updatecms.py`, are intended to be adapted for asset management, publication, distribution and updates. Keeping the asset collection separate from the software repository allows each to be maintained and distributed independently.

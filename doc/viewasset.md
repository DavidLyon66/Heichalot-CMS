# Asset Viewer — `viewasset.py`

## Purpose

Provide a simple command-line utility to open a browser tab displaying a completed structure or town. The viewer is independent of the construction engine: assets produced by Blender, Python, Bob or other tools can be inspected through the same interface.

The existing town and structure storage architecture remains unchanged. The viewer consumes exported assets rather than constructing or modifying them.

## Usage

From the repository root:

```bash
python3 viewasset.py structures/synagogue-0001.glb
python3 viewasset.py towns/town-0001.glb
```

The paths above are illustrative; supply the path to an existing GLB file. The utility starts a temporary local HTTP server, prints its URL and opens the default browser. Press Ctrl+C in the terminal to stop the server.

## First-cut implementation

- Python 3 standard library only; no Flask or additional Python packages.
- Static HTML and JavaScript embedded in `viewasset.py`.
- Three.js, GLTFLoader and OrbitControls loaded from a version-pinned CDN.
- Single self-contained GLB file as input.
- Automatic camera framing, orbit, pan, zoom and camera reset.
- Basic lighting and ground grid.
- Temporary HTTP server bound to `127.0.0.1` on an automatically assigned port.
- Only the viewer page and selected asset are served; the repository is not exposed as a directory tree.

HTTP is used instead of opening a `file://` URL to avoid browser restrictions on module and asset loading. The server is not an application backend and does not modify assets.

## Requirements and limitations

A modern browser with WebGL support and an internet connection to load the Three.js modules are required for this first version. No asset is intentionally uploaded to the CDN; the GLB is served locally. The initial viewer expects embedded GLB resources and does not support external textures, compressed geometry requiring additional decoders, SVG layers, town manifests or multiple separate GLB files.

## Future development

Possible additions, only as required:

- Store Three.js modules locally for offline operation.
- Move the embedded HTML and JavaScript into `viewer/index.html` and `viewer/viewer.js`.
- Accept a town directory and load its manifest and individual structures.
- Toggle terrain, water, roads and structures independently.
- Add orthographic views, axis indicators, measurements and geometry statistics.
- Add historical date selection using the existing temporal metadata.

## Repository layout

```text
jewish-lost-town-modeller/
├── viewasset.py
├── doc/
│   └── viewasset.md
└── ... existing files ...
```

## Design principle

Keep viewing separate from construction and storage. A common browser viewer allows different construction methodologies to be evaluated without changing the town data architecture or launching a full modelling application.

#!/usr/bin/env python3
"""Open a GLB asset in a temporary browser-based Three.js viewer."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import webbrowser

HTML = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Asset Viewer</title>
<style>
body { margin:0; background:#25282c; color:#eee; font:14px sans-serif; }
canvas { display:block; }
#toolbar { position:absolute; top:12px; left:12px; z-index:1; background:#202328dd; padding:10px; border-radius:6px; }
button { margin-left:10px; }
</style>
<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"}}
</script>
</head>
<body>
<div id="toolbar"><span id="status">Loading asset...</span><button id="reset">Reset camera</button></div>
<script type="module">
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x25282c);
const camera = new THREE.PerspectiveCamera(45, innerWidth/innerHeight, 0.01, 10000);
camera.position.set(5, 4, 5);
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x777777, 2));
const sun = new THREE.DirectionalLight(0xffffff, 2);
sun.position.set(5, 10, 7);
scene.add(sun);
let bounds;
function fit() {
  if (!bounds || bounds.isEmpty()) return;
  const center = bounds.getCenter(new THREE.Vector3());
  const size = bounds.getSize(new THREE.Vector3());
  const radius = Math.max(size.length()/2, 0.001);
  const vfov = THREE.MathUtils.degToRad(camera.fov)/2;
  const hfov = Math.atan(Math.tan(vfov)*camera.aspect);
  const distance = radius / Math.sin(Math.min(vfov,hfov)) * 1.2;
  camera.position.copy(center).add(new THREE.Vector3(1,0.75,1).normalize().multiplyScalar(distance));
  camera.near = Math.max(radius/10000, 0.000001);
  camera.far = distance + radius*100;
  camera.updateProjectionMatrix();
  controls.target.copy(center);
  controls.update();
}
document.getElementById('reset').onclick = fit;
new GLTFLoader().load('/asset.glb', gltf => {
  scene.add(gltf.scene);
  bounds = new THREE.Box3().setFromObject(gltf.scene);
  if (bounds.isEmpty()) { document.getElementById('status').textContent='Asset has no visible geometry'; return; }
  const size = bounds.getSize(new THREE.Vector3());
  const center = bounds.getCenter(new THREE.Vector3());
  const gridSize = Math.max(size.x,size.z,size.y,0.01)*2;
  const grid = new THREE.GridHelper(gridSize,20,0x777777,0x444444);
  grid.position.set(center.x,bounds.min.y-gridSize*0.0001,center.z);
  scene.add(grid);
  fit();
  document.getElementById('status').textContent = new URLSearchParams(location.search).get('name') || 'Asset loaded';
}, undefined, error => {
  console.error(error);
  document.getElementById('status').textContent = 'Unable to load GLB; see browser console.';
});
window.addEventListener('resize', () => {
  camera.aspect = innerWidth/innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth,innerHeight);
});
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene,camera); });
</script>
</body>
</html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asset', type=Path, help='Structure or town GLB file')
    args = parser.parse_args()
    asset = args.asset.expanduser().resolve()
    if not asset.is_file() or asset.suffix.lower() != '.glb':
        parser.error('Please specify an existing .glb file')

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route = self.path.split('?', 1)[0]
            if route == '/':
                data = HTML.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            elif route == '/asset.glb':
                try:
                    stream = asset.open('rb')
                except OSError:
                    self.send_error(404)
                    return
                with stream:
                    self.send_response(200)
                    self.send_header('Content-Type', 'model/gltf-binary')
                    self.send_header('Content-Length', str(asset.stat().st_size))
                    self.end_headers()
                    shutil.copyfileobj(stream, self.wfile)
            else:
                self.send_error(404)

    from urllib.parse import urlencode
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        url = f'http://127.0.0.1:{server.server_port}/?' + urlencode({'name': asset.name})
        print(f'Viewing: {asset}\nURL: {url}\nPress Ctrl+C to stop.', flush=True)
        webbrowser.open_new_tab(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('\nViewer stopped.')


if __name__ == '__main__':
    main()

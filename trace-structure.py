#!/usr/bin/env python3
"""trace-structure v0.1 - interactive OpenCV tool for tracing architectural
geometry (named polylines/faces) from a photograph, with optional metric
calibration against a known rectangular reference (A4/A3/custom paper).

Usage:
    python trace-structure.py <image> [--json out.json]

Image points are always retained as evidence.  All metric data is
derived, recomputed on save, and never replaces the raw image points:
    plane_points_mm         points on the calibrated paper plane (mm)
    architecture_points     THE FINAL OUTPUT: the full-size building
                            face in metres (origin = lhs floor corner,
                            x = width, y = up); this is what the 3d
                            model is built from
    "3d"                    architecture_points as XYZ with z = 0

architecture_points need a metric scale, taken from known dimensions
("V") and/or the calibration plane ("K"); without either they are
honestly omitted rather than guessed.

When a building-depth known (dimension "depth" / "building-depth")
exists, the tracer also derives a rear-face for every 5-point front
gable with architecture_points: the identical poly-shape, same size,
placed at the back (z = -depth).  If a rear/back face is explicitly
traced instead, the tracer leaves it alone.

Controls:
    Left-click        add point to active polyline / calibration corner
    Right-click, U    undo last point (or last calibration corner)
    Enter             finish current polyline, closed back to first point
    N                 new named polyline (existing name -> continue it)
    E                 select an existing polyline to continue it
    D                 delete a polyline
    G / W             trace a torah-gate / torah-window
                      (3 straight sides + a semi-circular arch; click
                       L-top, bottom-L, bottom-R, R-top, arch apex)
    R                 rectify current/last 5-point face: write a
                      transparent derived/<stem>-<name>-rectified.png and
                      print the final architecture_points (metres)
    I                 add a known measurement: name it (feature + dimension),
                      click its two endpoints on the photo, then type the
                      real-world value; drawn on the image and saved with it
                      (e.g. front-door-01 width = 1.63 m)
    Z                 set the building depth directly (e.g. 25 m); saved as
                      a "building.depth" known and used to derive the
                      identical rear-faces at z = -depth on save
    H                 set a face's known width + wall-height (lhs/rhs) in
                      metres, typed only; the centre/total height is then
                      CALCULATED from the traced apex, no need to measure it
    M                 show final 5-point face dimensions in metres
    K                 calibrate measurement plane (A4 / A3 / custom)
    X                 clear calibration
    L                 list polylines
    S                 save JSON
    F                 fit view
    Wheel             zoom      Middle-drag / A S D   pan
    Q                 quit (prompts to save if dirty)

If <image>.json exists it is loaded automatically so you can resume editing.
"""

import argparse
import json
import math
import os
import sys

import numpy as np
import cv2

WIN = "trace-structure"
CANVAS_MAX_W = 1400
CANVAS_MAX_H = 1000
MAX_FIT = 6.0
C_ACTIVE = (0, 255, 255)
C_STORED = (0, 165, 255)
C_CALIB = (255, 0, 255)
C_TORAH = (0, 200, 0)
C_KNOWN = (255, 200, 0)
C_PREVIEW = (200, 200, 200)
C_BG = (48, 48, 48)

A4_PORTRAIT = ("A4-portrait", 210.0, 297.0)
A4_LANDSCAPE = ("A4-landscape", 297.0, 210.0)
A3_PORTRAIT = ("A3-portrait", 297.0, 420.0)
A3_LANDSCAPE = ("A3-landscape", 420.0, 297.0)

PAPER_SIZES = [A4_PORTRAIT, A4_LANDSCAPE, A3_PORTRAIT, A3_LANDSCAPE]

ARC_TYPES = ("semicircle",)


def circumcircle(pa, pb, pc):
    ax, ay = pa
    bx, by = pb
    cx, cy = pc
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    a2 = ax * ax + ay * ay
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    if r < 1e-6:
        return None
    return ux, uy, r


def build_arc_geometry(start, apex, end):
    res = circumcircle(start, apex, end)
    if res is None:
        return None
    cx, cy, r = res

    def deg(p):
        return (math.degrees(math.atan2(p[1] - cy, p[0] - cx)) + 360.0) % 360.0

    s0, m0, e0 = deg(start), deg(apex), deg(end)
    span = (e0 - s0) % 360.0
    to_mid = (m0 - s0) % 360.0
    direction = "ccw" if to_mid <= span else "cw"
    return {
        "type": "semicircle",
        "start": list(start),
        "apex": list(apex),
        "end": list(end),
        "center": [round(cx, 2), round(cy, 2)],
        "radius": round(r, 2),
        "start_deg": round(s0, 2),
        "end_deg": round(e0, 2),
        "direction": direction,
        "span_deg": round(span if direction == "ccw" else 360.0 - span, 2),
    }


def sample_arc(arc, step=1.0):
    cx, cy = arc["center"]
    r = arc["radius"]
    s = arc["start_deg"]
    e = arc["end_deg"]
    if arc["direction"] == "ccw":
        span = (e - s) % 360.0
        sign = 1.0
    else:
        span = (s - e) % 360.0
        sign = -1.0
    if span <= 1e-9:
        return [list(arc["start"])]
    n = max(1, int(round(span / step)))
    pts = []
    for i in range(n + 1):
        t = math.radians(s + sign * (span * i / n))
        pts.append([cx + r * math.cos(t), cy + r * math.sin(t)])
    pts[-1] = list(arc["end"])
    return pts


def pt_dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pt_line_dist(p, a, b):
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    ln = math.hypot(vx, vy)
    if ln < 1e-9:
        return pt_dist(p, a)
    return abs((p[0] - a[0]) * vy - (p[1] - a[1]) * vx) / ln


UNIT_M = {"m": 1.0, "cm": 0.01, "mm": 0.001, "ft": 0.3048, "feet": 0.3048,
          "in": 0.0254, "inch": 0.0254, "inches": 0.0254}


def normalize_dim(d):
    return str(d or "").strip().lower().replace("-", "_").replace(" ", "_")


def unit_metres(u):
    return UNIT_M.get(str(u or "m").strip().lower(), 1.0)


FACE_ORDER = "5-point face: 0=lhs-floor 1=rhs-floor 2=top-rhs-wall " \
             "3=roofline-apex 4=top-lhs-wall (closed)"

HELP = """\
TRACEGEOMETRY v0.1
  image : {image}
  json  : {json}

  Left-click        add point              N   new named polyline
  Right-click, U    undo last point        E   select polyline to edit
  Enter             finish (closes back    D   delete polyline
                    to first point)        L   list polylines
  G / W             trace torah-gate /
                    torah-window (3 sides + arch)
  R                 rectify face -> derived/...-rectified.png
  I                 add a known measurement (click 2 pts + value)
  Z                 set building depth (metres)
  H                 set face width + wall-height (total height calculated)
  M                 show final face dimensions (metres)
  K                 calibrate (A4/A3/custom)
  X                 clear calibration      S   save JSON
  F                 fit view               Q   quit
  Wheel             zoom                   Middle-drag / A S D  pan
"""


class View:
    def __init__(self, fit):
        self.fit = fit
        self.zoom = 1.0
        self.offx = 0.0
        self.offy = 0.0

    def scale(self):
        return self.fit * self.zoom

    def to_canvas(self, x, y):
        s = self.scale()
        return (x * s + self.offx, y * s + self.offy)

    def to_image(self, x, y):
        s = self.scale()
        return ((x - self.offx) / s, (y - self.offy) / s)

    def clamp_zoom(self):
        self.zoom = min(40.0, max(0.2, self.zoom))

    def zoom_at(self, x, y, factor):
        sx, sy = self.to_image(x, y)
        self.zoom *= factor
        self.clamp_zoom()
        s = self.scale()
        self.offx = x - sx * s
        self.offy = y - sy * s

    def reset(self):
        self.zoom = 1.0
        self.offx = 0.0
        self.offy = 0.0


class App:
    def __init__(self, image_path, json_path=None):
        self.image_path = os.path.abspath(image_path)
        self.img = cv2.imread(self.image_path)
        if self.img is None:
            sys.exit(f"error: cannot read image file: {image_path}")
        self.img_h, self.img_w = self.img.shape[:2]

        if json_path:
            self.json_path = os.path.abspath(json_path)
        else:
            self.json_path = os.path.splitext(self.image_path)[0] + ".json"

        fit = min(CANVAS_MAX_W / self.img_w, CANVAS_MAX_H / self.img_h, MAX_FIT)
        self.canvas_w = max(1, int(round(self.img_w * fit)))
        self.canvas_h = max(1, int(round(self.img_h * fit)))
        self.view = View(fit)

        self.polylines = {}
        self.active = None
        self.calib = None
        self.calib_pts = []
        self.H = None
        self.calib_capture = False
        self.torah_shapes = {}
        self.torah_capture = False
        self.torah_role = None
        self.torah_name = None
        self.torah_pts = []
        self.knowns = []
        self.last_finished = None
        self.known_capture = False
        self.known_feature = None
        self.known_dimension = None
        self.known_pts = []
        self.rear_faces = {}
        self.dirty = False

        self._cursor = None
        self._pan = None
        self._quit = False

        self.load()
        self.print_help()

    def print_help(self):
        print(HELP.format(image=os.path.basename(self.image_path), json=self.json_path))

    def update_title(self):
        active = self.active or "-"
        n = len(self.polylines.get(self.active, {"pts": []})["pts"]) if self.active else 0
        if self.calib_capture:
            state = f"calibrating corner {len(self.calib_pts)+1}/4"
        elif self.torah_capture:
            state = f"torah {self.torah_role} point {len(self.torah_pts)+1}/5"
        elif self.known_capture:
            state = f"known {self.known_feature}.{self.known_dimension} point {len(self.known_pts)+1}/2"
        else:
            state = f"active {active} ({n} pts)"
        title = f"{WIN} | {os.path.basename(self.image_path)} | zoom {self.view.zoom:.2f}x | {state} | calib {'on' if self.H is not None else 'off'}"
        cv2.setWindowTitle(WIN, title)

    def load(self):
        if not os.path.exists(self.json_path):
            print(f"[load] no existing save at {self.json_path}; starting fresh")
            return
        try:
            with open(self.json_path) as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            print(f"[load] warning: could not read {self.json_path}: {e}")
            return
        if data.get("version") != 1:
            print(f"[load] warning: unknown version {data.get('version')}; trying anyway")
        for name, pl in data.get("polylines", {}).items():
            pts = [[float(p[0]), float(p[1])] for p in pl.get("image_points", [])]
            self.polylines[name] = {"closed": True, "pts": pts}
        c = data.get("calibration")
        if c and len(c.get("image_points", [])) == 4:
            pts = [[float(p[0]), float(p[1])] for p in c["image_points"]]
            self.calib = {
                "type": c.get("type", "custom"),
                "width_mm": float(c.get("width_mm", 0.0)),
                "height_mm": float(c.get("height_mm", 0.0)),
                "image_points": pts,
            }
            self.H = self.compute_homography()
            if self.H is None:
                print("[load] warning: stored calibration is degenerate; ignored")
                self.calib = None
            else:
                print(f"[load] calibration restored: {self.calib['type']} "
                      f"{self.calib['width_mm']}x{self.calib['height_mm']} mm")
        for name, sh in data.get("torah_shapes", {}).items():
            im = sh.get("image", {})
            start = [float(v) for v in im.get("arc", {}).get("start", [])]
            apex = [float(v) for v in im.get("arc", {}).get("apex", [])]
            end = [float(v) for v in im.get("arc", {}).get("end", [])]
            if not (len(start) == len(apex) == len(end) == 2):
                continue
            geom = build_arc_geometry(start, apex, end)
            if geom is None:
                continue
            side = lambda key: [[float(v[0]), float(v[1])] for v in im.get(key, [])]
            self.torah_shapes[name] = {
                "role": sh.get("role", "window"),
                "image": {
                    "sideL": side("sideL"),
                    "sideB": side("sideB"),
                    "sideR": side("sideR"),
                    "arc": geom,
                },
            }
        for k in data.get("knowns", []):
            if k.get("feature") and k.get("dimension"):
                try:
                    v = float(k.get("value", 0.0))
                except (TypeError, ValueError):
                    continue
                kn = {
                    "feature": str(k["feature"]),
                    "dimension": str(k["dimension"]),
                    "value": v,
                    "unit": str(k.get("unit", "m") or "m"),
                }
                ip = k.get("image_points")
                if ip and len(ip) == 2:
                    try:
                        kn["image_points"] = [[float(p[0]), float(p[1])] for p in ip]
                    except (TypeError, ValueError):
                        pass
                self.knowns.append(kn)
        for src, rf in data.get("rear_faces", {}).items():
            arch = rf.get("architecture_points")
            v3 = rf.get("3d", {}).get("vertices_m")
            if not arch or len(arch) != 5:
                continue
            arch2 = []
            for x, y in arch:
                try:
                    arch2.append([float(x), float(y)])
                except (TypeError, ValueError):
                    arch2 = []
                    break
            if len(arch2) != 5:
                continue
            xyz = None
            if v3 and len(v3) == 5:
                xyz = []
                for x, y, z in v3:
                    try:
                        xyz.append([float(x), float(y), float(z)])
                    except (TypeError, ValueError):
                        xyz = None
                        break
            self.rear_faces[str(src)] = {
                "derived_from": str(rf.get("derived_from", src)),
                "depth_m": float(rf.get("depth_m", 0.0)),
                "architecture_points": arch2,
                "3d": {"type": "gabled-wall", "vertices_m": xyz},
            }
        print(f"[load] {len(self.polylines)} polylines, {len(self.torah_shapes)} torah-shapes, "
              f"{len(self.knowns)} knowns, {len(self.rear_faces)} rear-faces "
              f"from {os.path.basename(self.json_path)}")

    def compute_homography(self):
        if not self.calib or len(self.calib["image_points"]) != 4:
            return None
        pts = self.calib["image_points"]
        s = 0.0
        for i in range(4):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % 4]
            s += x1 * y2 - x2 * y1
        if abs(s) < 1e-6:
            return None
        src = np.array(pts, np.float32)
        w = self.calib["width_mm"]
        h = self.calib["height_mm"]
        dst = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        try:
            return cv2.getPerspectiveTransform(src.reshape(4, 2), dst.reshape(4, 2))
        except cv2.error:
            return None

    def map_points(self, pts):
        if self.H is None or not pts:
            return []
        arr = np.array(pts, np.float32).reshape(1, -1, 2)
        out = cv2.perspectiveTransform(arr, self.H)[0]
        return [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in out]

    def plane_points(self, pts):
        return self.map_points(pts)

    def ask(self, prompt):
        print(prompt, end=" ", flush=True)
        try:
            return input().strip()
        except EOFError:
            return ""

    def new_polyline(self, name=None):
        if name is None:
            name = self.ask("New polyline name (blank to cancel):")
        if not name:
            return
        if name in self.polylines:
            print(f"[polyline] '{name}' exists -> selecting it to continue")
        else:
            self.polylines[name] = {"closed": False, "pts": []}
            print(f"[polyline] created '{name}'")
        self.active = name
        self.dirty = True

    def select_polyline(self, name=None):
        if not self.polylines:
            print("[polyline] no polylines yet")
            return
        if name is None:
            self.list_polylines()
            name = self.ask("Select to edit (blank to cancel):")
        if not name:
            return
        self.active = name
        print(f"[polyline] now editing '{name}'")
        self.dirty = True

    def delete_polyline(self, name=None):
        if not self.polylines and not self.torah_shapes and not self.knowns:
            print("[delete] nothing to delete")
            return
        if name is None:
            self.list_polylines()
            name = self.ask("Delete (blank to cancel):")
        if not name:
            return
        if name in self.polylines:
            del self.polylines[name]
            if self.active == name:
                self.active = None
            print(f"[delete] removed polyline '{name}'")
            self.dirty = True
        if name in self.torah_shapes:
            del self.torah_shapes[name]
            print(f"[delete] removed torah-shape '{name}'")
            self.dirty = True
        removed = [k for k in self.knowns if k.get("feature") == name]
        if removed:
            self.knowns = [k for k in self.knowns if k.get("feature") != name]
            print(f"[delete] removed {len(removed)} known(s) for '{name}'")
            self.dirty = True
        if (name not in self.polylines and name not in self.torah_shapes and not removed):
            print(f"[delete] no such shape '{name}'")

    def list_polylines(self):
        print(f"[polylines] {len(self.polylines)}  torah-shapes: {len(self.torah_shapes)}  "
              f"knowns: {len(self.knowns)}")
        for name, pl in self.polylines.items():
            tag = " *" if name == self.active else ""
            print(f"  {name}: {len(pl['pts'])} pts{tag}")
        for name, shape in self.torah_shapes.items():
            im = shape["image"]
            arc = im["arc"]
            print(f"  {name} ({shape['role']}): r={arc['radius']}px "
                  f"span={arc['span_deg']}deg [arc {arc['start_deg']}-{arc['end_deg']} {arc['direction']}]")
        for k in self.knowns:
            ip = k.get("image_points")
            tag = f"  [{ip[0][0]:.0f},{ip[0][1]:.0f}->{ip[1][0]:.0f},{ip[1][1]:.0f}]" if ip else ""
            print(f"  {k['feature']}.{k['dimension']} = {k['value']} {k['unit']}{tag}")

    def known_value(self, feature, dimension):
        if not feature:
            return None
        target = normalize_dim(dimension)
        for k in self.knowns:
            if k.get("feature") == feature and normalize_dim(k.get("dimension")) == target:
                try:
                    return float(k.get("value", 0.0)) * unit_metres(k.get("unit"))
                except (TypeError, ValueError):
                    return None
        return None

    def add_known(self):
        if self.calib_capture:
            print("[known] finish calibration first")
            return
        if self.torah_capture:
            print("[known] finish the torah capture first")
            return
        if self.known_capture:
            print("[known] already capturing; press Enter to cancel")
            return
        feature = self.ask("Known feature (blank to cancel):")
        if not feature:
            return
        dimension = self.ask("Dimension (width / height / distance / depth ...):")
        if not dimension:
            return
        self.known_feature = feature
        self.known_dimension = dimension
        dim = normalize_dim(dimension)
        if dim in ("depth", "building_depth", "z"):
            vu = self.ask_known_value_unit()
            if vu is None:
                return
            self.store_known(feature, dimension, vu[0], vu[1])
            print(f"[known] stored {feature}.{dimension} = {vu[0]} {vu[1]} "
                  f"(no photo points - it is a through-the-page depth)")
            print(f"[known] note: saving (S) will derive identical rear-faces "
                  f"at z = -{vu[0] * unit_metres(vu[1]):g}m")
            return
        self.known_pts = []
        self.known_capture = True
        print(f"[known] '{feature}.{dimension}': click the TWO endpoints of the "
              f"measurement on the photo")
        print("[known] U / right-click undoes a click, Enter cancels")

    def ask_known_value_unit(self):
        try:
            value = float(self.ask(
                f"Known distance ({self.known_feature}.{self.known_dimension}) metres:"))
        except (TypeError, ValueError):
            print("[known] bad numeric value; cancelled")
            return None
        unit = self.ask("Unit (m / mm, default m):") or "m"
        return value, unit

    def set_face_size(self):
        default = self.last_finished or self.active
        if not default:
            print("[size] hint: finish a face first (e.g. 'synagogue-face')")
        feature = self.ask(f"Face (default {default or 'cancel'}):") or default
        if not feature:
            return
        try:
            width = float(self.ask("Face width (metres, e.g. 8.42):"))
            wall = float(self.ask("Wall height lhs/rhs, metres (e.g. 5.87):"))
        except (TypeError, ValueError):
            print("[size] bad numeric value; cancelled")
            return
        if width <= 0 or wall <= 0:
            print("[size] values must be positive; cancelled")
            return
        self.store_known(feature, "width", width, "m")
        self.store_known(feature, "wall-height", wall, "m")
        print(f"[size] {feature}: width {width}m, wall-height {wall}m "
              f"(total height at the centre/apex is CALCULATED from the trace)")
        pl = self.polylines.get(feature)
        if pl:
            self.report_face_metrics(feature, pl)

    def set_building_depth(self):
        try:
            value = float(self.ask("Building depth (metres, e.g. 25):"))
        except (TypeError, ValueError):
            print("[depth] bad numeric value; cancelled")
            return
        if value <= 0:
            print("[depth] depth must be positive; cancelled")
            return
        unit = self.ask("Unit (m / mm, default m):") or "m"
        self.store_known("building", "depth", value, unit)
        print(f"[depth] building depth = {value} {unit}; saving (S) will derive "
              f"identical rear-faces at z = -{value * unit_metres(unit):g}m")

    def cancel_known(self):
        self.known_capture = False
        self.known_pts = []
        print("[known] cancelled")

    def finish_known(self):
        vu = self.ask_known_value_unit()
        if vu is None:
            self.cancel_known()
            return
        value, unit = vu
        px = pt_dist(self.known_pts[0], self.known_pts[1])
        self.store_known(self.known_feature, self.known_dimension, value, unit,
                         image_points=self.known_pts)
        print(f"[known] stored {self.known_feature}.{self.known_dimension} = "
              f"{value} {unit} over {px:.1f}px on the photo")
        self.known_capture = False
        self.known_pts = []
        face = self.polylines.get(self.known_feature)
        if face:
            self.report_face_metrics(self.known_feature, face)

    def store_known(self, feature, dimension, value, unit, image_points=None):
        self.knowns = [k for k in self.knowns if not (
            k.get("feature") == feature
            and normalize_dim(k.get("dimension")) == normalize_dim(dimension))]
        k = {"feature": feature, "dimension": dimension,
             "value": float(value), "unit": unit or "m"}
        if image_points and len(image_points) == 2:
            k["image_points"] = [[round(p[0], 2), round(p[1], 2)] for p in image_points]
        self.knowns.append(k)
        self.dirty = True

    def building_depth(self):
        for k in self.knowns:
            if normalize_dim(k.get("dimension")) in ("depth", "building_depth"):
                try:
                    return float(k.get("value", 0.0)) * unit_metres(k.get("unit"))
                except (TypeError, ValueError):
                    return None
        return None

    def explicit_rear_face(self):
        for name, pl in self.polylines.items():
            nm = normalize_dim(name)
            if not (nm.startswith("rear") or nm.startswith("back")):
                continue
            if not (pl.get("closed") and len(pl.get("pts", [])) == 5):
                continue
            r = self.face_rectify(name, pl)
            if r and r["final_m"] is not None:
                return name
        return None

    def derive_rear_faces(self, image_points):
        rear_faces = {}
        depth = self.building_depth()
        if not depth or depth <= 0:
            return rear_faces
        if self.explicit_rear_face():
            return rear_faces
        for name, entry in image_points.items():
            arch = entry.get("architecture_points")
            if not (entry.get("closed") and arch and len(arch) == 5):
                continue
            rear_faces[name] = {
                "derived_from": name,
                "depth_m": round(depth, 4),
                "architecture_points": [[round(x, 4), round(y, 4)] for x, y in arch],
                "3d": {"type": "gabled-wall",
                       "vertices_m": [[round(x, 4), round(y, 4), round(-depth, 4)]
                                      for x, y in arch]},
            }
        return rear_faces

    def target_five_face(self):
        for cand in (self.active, self.last_finished):
            pl = self.polylines.get(cand)
            if pl and pl.get("closed") and len(pl["pts"]) == 5:
                return cand
        name = self.ask("Face name to rectify (5-point closed face):")
        pl = self.polylines.get(name)
        if pl and pl.get("closed") and len(pl["pts"]) == 5:
            return name
        print(f"[rectify] '{name or '(none)'}' is not a closed 5-point face")
        return None

    def face_rectify(self, name, pl, write_png=False):
        if not (pl.get("closed") and len(pl["pts"]) == 5):
            return None
        pts = pl["pts"][:5]
        p0, p1, p2, p3, p4 = pts
        w_known = self.known_value(name, "width")
        h_known = self.known_value(name, "wall_height")
        cal_w = cal_h = None
        if self.H is not None:
            plane = self.plane_points(pts)
            cal_w = pt_dist(plane[0], plane[1]) / 1000.0
            cal_h = pt_line_dist(plane[2], plane[0], plane[1]) / 1000.0
        if w_known and h_known:
            aspect = w_known / h_known
            scale_source = "knowns"
        elif cal_w and cal_h:
            aspect = cal_w / cal_h
            scale_source = "calibration"
        elif w_known and cal_h:
            aspect = w_known / cal_h
            scale_source = "known-width + calibration-height"
        elif h_known and cal_w:
            aspect = cal_w / h_known
            scale_source = "calibration-width + known-height"
        else:
            aspect = 1.0
            scale_source = None
        out_h = 1000
        out_w = max(1, int(round(out_h * aspect)))
        src = np.float32([p0, p1, p2, p4])
        s = 0.0
        for i in range(4):
            x1, y1 = src[i]
            x2, y2 = src[(i + 1) % 4]
            s += x1 * y2 - x2 * y1
        if abs(s) < 1e-6:
            return None
        dst = np.float32([[0, out_h], [out_w, out_h], [out_w, 0], [0, 0]])
        try:
            H = cv2.getPerspectiveTransform(src.reshape(4, 2), dst.reshape(4, 2))
        except cv2.error:
            return None
        arr = np.array(pts, np.float32).reshape(1, 5, 2)
        out = cv2.perspectiveTransform(arr, H)[0].tolist()
        rect = [[float(x), out_h - float(y)] for x, y in out]
        final = None
        if scale_source is not None:
            scale = (w_known if w_known else cal_w) / out_w
            final = []
            for x, y in rect:
                mx = x * scale
                my = y * scale
                final.append([0.0 if abs(mx) < 1e-9 else mx,
                              0.0 if abs(my) < 1e-9 else my])
        if write_png:
            self.write_rectified_png(name, H, pts, (out_w, out_h))
        return {"final_m": final, "scale_source": scale_source,
                "rect_frame": rect, "frame_size": (out_w, out_h)}

    def rectified_png_path(self, name):
        d = os.path.join(os.path.dirname(self.image_path), "derived")
        stem = os.path.splitext(os.path.basename(self.image_path))[0]
        return os.path.join(d, f"{stem}-{name}-rectified.png")

    def write_rectified_png(self, name, H, pts, size):
        out_w, out_h = size
        rgb = np.zeros((out_h, out_w, 3), np.uint8)
        cv2.warpPerspective(self.img, H, (out_w, out_h), dst=rgb)
        mask = np.zeros((out_h, out_w), np.uint8)
        poly = np.array([[int(x), int(y)] for x, y in pts], np.int32)
        cv2.fillPoly(mask, [poly], 255)
        out = np.dstack([rgb, mask])
        path = self.rectified_png_path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        cv2.imwrite(path, out)

    def rectify_ui(self):
        name = self.target_five_face()
        if not name:
            print("[rectify] no closed 5-point face available (hint: 'synagogue-face')")
            return
        pl = self.polylines[name]
        print(f"[rectify] '{name}' ...")
        r = self.face_rectify(name, pl, write_png=True)
        if r is None:
            print("[rectify] failed - the face corners are degenerate")
            return
        out = self.rectified_png_path(name)
        if r["final_m"] is None:
            print(f"[rectify] wrote {out}")
            print("[rectify] but there is NO metric scale yet:")
            print("[rectify]   set a known dimension (V) or calibrate (K) first")
            print("[rectify]   architecture_points not calculated")
        else:
            print(f"[rectify] wrote {out}  (scale: {r['scale_source']})")
            print("[rectify] architecture_points (final, full-size building, metres):")
            for i, p in enumerate(r["final_m"]):
                print(f"    {i}: {p}")
            print("[rectify]   (p0=lhs-floor, x=width, y=up; POC '3d' = same as XYZ z=0)")

    def report_face_metrics(self, name, pl, silent_if_nocalib=True):
        if not pl.get("closed") or len(pl["pts"]) != 5:
            return
        r = self.face_rectify(name, pl)
        if r is None or r["final_m"] is None:
            if not silent_if_nocalib:
                print(f"[measure] '{name}': no metric scale yet - "
                      "set a known dimension (V) or calibrate (K)")
            return
        m = r["final_m"]
        width = m[1][0]
        wall = (m[2][1] + m[4][1]) / 2.0
        gable = m[3][1] - wall
        total = m[3][1]
        print(f"[measure] '{name}' {FACE_ORDER}")
        print(f"[measure]   width {width:.2f}m | wall-height {wall:.2f}m | "
              f"gable {gable:.2f}m | total-height {total:.2f}m")
        print(f"[measure]   architecture_points (final, metres): {m}")

    def report_all_face_metrics(self):
        if self.knowns:
            print(f"[knowns] {len(self.knowns)}:")
            for k in self.knowns:
                print(f"  {k['feature']}.{k['dimension']} = {k['value']} {k['unit']}")
        for name, pl in self.polylines.items():
            self.report_face_metrics(name, pl, silent_if_nocalib=False)

    def finish_polyline(self):
        pl = self.polylines.get(self.active)
        if not pl:
            return
        if len(pl["pts"]) < 2:
            print(f"[polyline] '{self.active}' has <2 points; discarding")
            del self.polylines[self.active]
            self.active = None
            self.dirty = True
            return
        if len(pl["pts"]) >= 3:
            pl["closed"] = True
        self.last_finished = finished
        print(f"[polyline] finished '{finished}' ({len(pl['pts'])} pts"
              f"{', closed' if pl['closed'] else ''})")
        if len(pl["pts"]) == 5:
            self.report_face_metrics(finished, pl, silent_if_nocalib=False)
        self.active = None

    def start_torah(self, role):
        if self.calib_capture:
            print("[torah] finish calibration first")
            return
        if role not in ("gate", "window"):
            return
        if self.torah_capture:
            print("[torah] already capturing a torah shape; press Enter to cancel first")
            return
        prefix = f"torah-{role}"
        n = 1
        while f"{prefix}-{n:03d}" in self.torah_shapes:
            n += 1
        default = f"{prefix}-{n:03d}"
        name = self.ask(f"Name (default {default}, blank = use default):")
        if not name:
            name = default
        self.torah_role = role
        self.torah_name = name
        self.torah_pts = []
        self.torah_capture = True
        self.dirty = True
        print(f"[torah] trace {role}: 1 = top of left pillar (arch start)")
        print("                 2 = bottom-left   3 = bottom-right")
        print("                 4 = top of right pillar (arch end)  5 = arch apex")
        print("[torah] U / right-click undoes, Enter cancels")

    def cancel_torah(self):
        self.torah_capture = False
        self.torah_pts = []
        print("[torah] cancelled")

    def finish_torah(self):
        start, bl, br, end, apex = [list(p) for p in self.torah_pts]
        geom = build_arc_geometry(start, apex, end)
        if geom is None:
            print("[torah] apex is collinear with the pillar tops - last click removed, click the apex again")
            self.torah_pts.pop()
            return
        shape = {
            "role": self.torah_role,
            "image": {
                "sideL": [start, bl],
                "sideB": [bl, br],
                "sideR": [br, end],
                "arc": geom,
            },
        }
        self.torah_shapes[self.torah_name] = shape
        msg = (f"[torah] saved '{self.torah_name}' ({self.torah_role}) "
               f"radius {geom['radius']}px, span {geom['span_deg']}deg")
        if self.H is not None:
            plane = self.torah_plane(shape)

            def dist(a, b):
                return math.hypot(a[0] - b[0], a[1] - b[1])

            p = plane
            if len(p["sideL"]) == 2 and len(p["sideB"]) == 2:
                msg += (f" | plane: pillar {dist(p['sideL'][0], p['sideL'][1]):.1f}mm "
                        f"x opening {dist(p['sideB'][0], p['sideB'][1]):.1f}mm")
        print(msg)
        self.torah_capture = False
        self.torah_pts = []
        self.dirty = True

    def torah_plane(self, shape):
        if self.H is None:
            return {"sideL": [], "sideB": [], "sideR": [], "arc": []}
        im = shape["image"]
        plane = {s: self.map_points(im[s]) for s in ("sideL", "sideB", "sideR")}
        plane["arc"] = self.map_points(sample_arc(im["arc"]))
        return plane

    def draw_torah(self, canvas, name, shape):
        color = C_TORAH
        im = shape["image"]
        for side in ("sideL", "sideB", "sideR"):
            a = self.view.to_canvas(*im[side][0])
            b = self.view.to_canvas(*im[side][1])
            cv2.line(canvas, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])),
                     color, 2, cv2.LINE_AA)
            cv2.circle(canvas, (int(a[0]), int(a[1])), 3, color, -1)
            cv2.circle(canvas, (int(b[0]), int(b[1])), 3, color, -1)
        prev = None
        for x, y in sample_arc(im["arc"]):
            p = self.view.to_canvas(x, y)
            if prev is not None:
                cv2.line(canvas, (int(prev[0]), int(prev[1])),
                         (int(p[0]), int(p[1])), color, 2, cv2.LINE_AA)
            prev = p
        ax, ay = self.view.to_canvas(*im["arc"]["apex"])
        self.label(canvas, f"{name} ({shape['role']})", ax + 8, ay - 8, size=0.4)

    def draw_knowns(self, canvas):
        for k in self.knowns:
            pts = k.get("image_points")
            if not pts or len(pts) != 2:
                continue
            a = self.view.to_canvas(*pts[0])
            b = self.view.to_canvas(*pts[1])
            cv2.line(canvas, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])),
                     C_KNOWN, 2, cv2.LINE_AA)
            for p in (a, b):
                cv2.circle(canvas, (int(p[0]), int(p[1])), 4, C_KNOWN, -1)
            mx = (a[0] + b[0]) / 2 + 6
            my = (a[1] + b[1]) / 2 - 6
            self.label(canvas, f"{k['feature']}.{k['dimension']} = {k['value']}{k['unit']}",
                       mx, my, size=0.4)

    def add_point(self, x, y):
        if self.calib_capture:
            self.calib_pts.append([float(x), float(y)])
            print(f"[calib] corner {len(self.calib_pts)}/4 at ({x:.1f}, {y:.1f})")
            self.dirty = True
            if len(self.calib_pts) == 4:
                self.finish_calibration()
            return
        if self.torah_capture:
            self.torah_pts.append([float(x), float(y)])
            print(f"[torah] '{self.torah_name}' point {len(self.torah_pts)}/5 at ({x:.1f}, {y:.1f})")
            self.dirty = True
            if len(self.torah_pts) == 5:
                self.finish_torah()
            return
        if self.known_capture:
            self.known_pts.append([float(x), float(y)])
            print(f"[known] '{self.known_feature}.{self.known_dimension}' "
                  f"point {len(self.known_pts)}/2 at ({x:.1f}, {y:.1f})")
            self.dirty = True
            if len(self.known_pts) == 2:
                self.finish_known()
            return
        pl = self.polylines.get(self.active)
        if not pl:
            print("[point] no active polyline - press N to start one")
            return
        pl["pts"].append([float(x), float(y)])
        self.dirty = True
        print(f"[point] '{self.active}' +({x:.1f}, {y:.1f}) = {len(pl['pts'])} pts")

    def undo(self):
        if self.calib_capture:
            if not self.calib_pts:
                print("[calib] nothing to undo")
                return
            self.calib_pts.pop()
            print(f"[calib] undid corner {len(self.calib_pts) + 1}/4")
            return
        if self.torah_capture:
            if not self.torah_pts:
                print("[torah] nothing to undo")
                return
            self.torah_pts.pop()
            print(f"[torah] undid point {len(self.torah_pts) + 1}/5")
            return
        if self.known_capture:
            if not self.known_pts:
                print("[known] nothing to undo")
                return
            self.known_pts.pop()
            print(f"[known] undid point {len(self.known_pts) + 1}/2")
            return
        pl = self.polylines.get(self.active)
        if not pl:
            print("[point] no active polyline - press N to start one")
            return
        if not pl["pts"]:
            print("[point] nothing to undo")
            return
        removed = pl["pts"].pop()
        self.dirty = True
        print(f"[point] '{self.active}' -{removed} = {len(pl['pts'])} pts")

    def start_calibrate(self, choice=None):
        if choice is None:
            print("[calib] paper size:  1) A4 portrait 210x297   3) A3 portrait 297x420")
            print("                   2) A4 landscape 297x210   4) A3 landscape 420x297   5) custom")
            choice = self.ask("Choice (blank to cancel):")
        if not choice:
            return
        self.calib_capture = True
        self.calib_pts = []
        if choice in ("1", "2", "3", "4"):
            _, w, h = PAPER_SIZES[int(choice) - 1]
            self._calib_pending = ("A4" if choice in ("1", "2") else "A3")
            self._calib_pending += "-portrait" if choice in ("1", "3") else "-landscape"
            self._calib_wh = (w, h)
        else:
            try:
                w = float(self.ask("Width mm (landscape axis, e.g. 420):"))
                h = float(self.ask("Height mm (e.g. 297):"))
            except ValueError:
                print("[calib] bad number; cancelled")
                self.calib_capture = False
                return
            if w <= 0 or h <= 0:
                print("[calib] bad size; cancelled")
                self.calib_capture = False
                return
            self._calib_pending = "custom"
            self._calib_wh = (w, h)
        print("[calib] click the paper corners 1->2->3->4 in order around the sheet")
        print("        (start at the top-left corner of the sheet, then clockwise)")
        print("        U / right-click undoes, Enter cancels")

    def cancel_calibrate(self):
        self.calib_capture = False
        self.calib_pts = []
        print("[calib] cancelled")

    def finish_calibration(self):
        w, h = self._calib_wh
        self.calib = {
            "type": self._calib_pending,
            "width_mm": w,
            "height_mm": h,
            "image_points": [list(p) for p in self.calib_pts],
        }
        self.H = self.compute_homography()
        self.calib_capture = False
        self.calib_pts = []
        self.dirty = True
        if self.H is None:
            self.calib = None
            print("[calib] failed - corners are degenerate; try again (K)")
        else:
            print(f"[calib] done: {self._calib_pending} {w}x{h} mm, homography ready")
            self.report_all_face_metrics()

    def clear_calibration(self):
        self.calib = None
        self.H = None
        self.calib_pts = []
        self.calib_capture = False
        self.dirty = True
        print("[calib] cleared")

    def save(self):
        image_points = {}
        for name, pl in self.polylines.items():
            pts = [[round(p[0], 2), round(p[1], 2)] for p in pl["pts"]]
            entry = {
                "closed": pl["closed"],
                "image_points": pts,
                "plane_points_mm": self.plane_points(pts),
            }
            if pl["closed"] and len(pts) == 5:
                r = self.face_rectify(name, pl)
                if r and r["final_m"] is not None and r["scale_source"] is not None:
                    fin = [[round(x, 4), round(y, 4)] for x, y in r["final_m"]]
                    entry["architecture_points"] = fin
                    entry["3d"] = {"type": "gabled-wall",
                                   "vertices_m": [[x, y, 0.0] for x, y in fin]}
            image_points[name] = entry
        rear_faces = self.derive_rear_faces(image_points)
        torah_shapes = {}
        for name, shape in self.torah_shapes.items():
            torah_shapes[name] = {
                "role": shape["role"],
                "image": shape["image"],
                "plane_mm": self.torah_plane(shape),
            }
        data = {
            "version": 1,
            "image": os.path.basename(self.image_path),
            "width": self.img_w,
            "height": self.img_h,
            "calibration": self.calib,
            "knowns": self.knowns,
            "polylines": image_points,
            "rear_faces": rear_faces,
            "torah_shapes": torah_shapes,
        }
        tmp = self.json_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.json_path)
        self.dirty = False
        print(f"[save] {self.json_path}  ({len(self.polylines)} polylines, "
              f"{len(self.torah_shapes)} torah-shapes, {len(self.knowns)} knowns, "
              f"{len(rear_faces)} rear-faces)")
        n_arch = sum(1 for e in image_points.values() if "architecture_points" in e)
        print(f"[save] derived across {len(self.polylines)} polylines: "
              f"plane_points_mm {len(image_points)}, architecture_points {n_arch}")

    def on_mouse(self, evt, x, y, flags, param):
        if evt == cv2.EVENT_MOUSEWHEEL:
            try:
                delta = cv2.getMouseWheelDelta(flags)
            except AttributeError:
                delta = flags >> 16 or -1
            self.view.zoom_at(x, y, 1.25 if delta > 0 else 0.8)
            return
        if evt == cv2.EVENT_MBUTTONDOWN:
            self._pan = (x, y)
            return
        if evt == cv2.EVENT_MBUTTONUP:
            self._pan = None
            return
        if evt == cv2.EVENT_MOUSEMOVE:
            self._cursor = (x, y)
            if self._pan:
                dx = x - self._pan[0]
                dy = y - self._pan[1]
                self.view.offx += dx
                self.view.offy += dy
                self._pan = (x, y)
            return
        if evt == cv2.EVENT_LBUTTONDOWN:
            ix, iy = self.view.to_image(x, y)
            if 0 <= ix <= self.img_w and 0 <= iy <= self.img_h:
                self.add_point(ix, iy)
            return
        if evt == cv2.EVENT_RBUTTONDOWN:
            self.undo()
            return

    def after_key(self, k):
        if k in (13, 10):
            if self.calib_capture:
                self.cancel_calibrate()
            elif self.torah_capture:
                self.cancel_torah()
            elif self.known_capture:
                self.cancel_known()
            else:
                self.finish_polyline()
        elif k == 27:
            if self.calib_capture:
                self.cancel_calibrate()
            elif self.torah_capture:
                self.cancel_torah()
            elif self.known_capture:
                self.cancel_known()
        elif k in (110, 78):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.new_polyline()
        elif k in (101, 69):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.select_polyline()
        elif k in (100, 68):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.delete_polyline()
        elif k in (103, 71):
            self.start_torah("gate")
        elif k in (119, 87):
            self.start_torah("window")
        elif k in (107, 75):
            self.start_calibrate()
        elif k in (120, 88):
            self.clear_calibration()
        elif k in (108, 76):
            self.list_polylines()
        elif k in (114, 82):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.rectify_ui()
        elif k in (105, 73, 118, 86):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.add_known()
        elif k in (122, 90):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.set_building_depth()
        elif k in (104, 72):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.set_face_size()
        elif k in (117, 85):
            if not self.calib_capture and not self.torah_capture and not self.known_capture:
                self.undo()
        elif k in (115, 83):
            self.save()
        elif k in (102, 70):
            self.view.reset()
        elif k in (109, 77):
            self.report_all_face_metrics()
        elif k in (113, 81):
            if self.dirty:
                ans = self.ask("Save before quitting? (y/n):").lower()
                if ans.startswith("y"):
                    self.save()
            self._quit = True
        elif k == ord("s"):
            self.view.offy -= 60
        elif k == ord("a"):
            self.view.offx += 60
        elif k == ord("d"):
            self.view.offx -= 60

    def render_view(self):
        canvas = np.full((self.canvas_h, self.canvas_w, 3), C_BG, np.uint8)
        s = self.view.scale()
        ix0 = -self.view.offx / s
        iy0 = -self.view.offy / s
        ix1 = (self.canvas_w - self.view.offx) / s
        iy1 = (self.canvas_h - self.view.offy) / s
        x0 = max(0, int(math.floor(ix0)))
        y0 = max(0, int(math.floor(iy0)))
        x1 = min(self.img_w, int(math.ceil(ix1)))
        y1 = min(self.img_h, int(math.ceil(iy1)))
        if x0 < x1 and y0 < y1:
            crop = self.img[y0:y1, x0:x1]
            view = cv2.resize(crop, (self.canvas_w, self.canvas_h), interpolation=cv2.INTER_LINEAR)
            canvas[:] = view
        return canvas

    def label(self, canvas, text, x, y, size=0.38):
        x = max(2, min(canvas.shape[1] - 1, int(round(x))))
        y = max(12, min(canvas.shape[0] - 2, int(round(y))))
        cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, (0, 0, 0), 2, cv2.LINE_AA)
        cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, (255, 255, 255), 1, cv2.LINE_AA)

    def draw_polyline(self, canvas, name, pl):
        color = C_ACTIVE if name == self.active else C_STORED
        pts = [self.view.to_canvas(px, py) for px, py in pl["pts"]]
        thick = 2 if name == self.active else 1
        for i, (x, y) in enumerate(pts):
            cv2.circle(canvas, (int(x), int(y)), 3, color, -1)
            cv2.circle(canvas, (int(x), int(y)), 5, color, 1)
            if i > 0:
                cv2.line(canvas, (int(pts[i - 1][0]), int(pts[i - 1][1])),
                         (int(x), int(y)), color, thick, cv2.LINE_AA)
        if pl["closed"] and len(pts) >= 3:
            cv2.line(canvas, (int(pts[-1][0]), int(pts[-1][1])),
                     (int(pts[0][0]), int(pts[0][1])), color, thick, cv2.LINE_AA)
        if pts:
            px, py = pts[0]
            self.label(canvas, name, px + 6, py - 6)

    def draw(self):
        canvas = self.render_view()
        if self.calib_capture:
            for i, (x, y) in enumerate(self.calib_pts):
                cx, cy = self.view.to_canvas(x, y)
                cv2.circle(canvas, (int(cx), int(cy)), 6, C_CALIB, -1)
                self.label(canvas, str(i + 1), cx + 4, cy - 4, size=0.5)
            self.label(canvas, f"CALIBRATE: click corners {len(self.calib_pts) + 1}/4 (clockwise, U=undo, Enter=cancel)",
                       int(self.canvas_w / 2) - 230, 15, size=0.42)
        elif self.torah_capture:
            for i, (x, y) in enumerate(self.torah_pts):
                cx, cy = self.view.to_canvas(x, y)
                cv2.circle(canvas, (int(cx), int(cy)), 6, C_TORAH, -1)
                cv2.circle(canvas, (int(cx), int(cy)), 10, C_TORAH, 1)
                self.label(canvas, str(i + 1), cx + 6, cy - 6, size=0.5)
            self.label(canvas, f"{self.torah_role.upper()}: "
                       f"click {len(self.torah_pts)+1}/5  (1=L-top 2=bottom-L 3=bottom-R 4=R-top 5=apex"
                       f"; U=undo, Enter=cancel)", int(self.canvas_w / 2) - 300, 15, size=0.42)
        elif self.known_capture:
            for i, (x, y) in enumerate(self.known_pts):
                cx, cy = self.view.to_canvas(x, y)
                cv2.circle(canvas, (int(cx), int(cy)), 6, C_KNOWN, -1)
                cv2.circle(canvas, (int(cx), int(cy)), 10, C_KNOWN, 1)
                self.label(canvas, str(i + 1), cx + 6, cy - 6, size=0.5)
            self.label(canvas, f"KNOWN {self.known_feature}.{self.known_dimension}: "
                       f"click endpoints {len(self.known_pts)+1}/2 (U=undo, Enter=cancel)",
                       int(self.canvas_w / 2) - 240, 15, size=0.42)
        elif self.calib and self.H is not None:
            for i, (x, y) in enumerate(self.calib["image_points"]):
                cx, cy = self.view.to_canvas(x, y)
                cv2.circle(canvas, (int(cx), int(cy)), 6, C_CALIB, -1)
                self.label(canvas, str(i + 1), cx + 4, cy - 4, size=0.5)
        for name, pl in self.polylines.items():
            self.draw_polyline(canvas, name, pl)
        for name, shape in self.torah_shapes.items():
            self.draw_torah(canvas, name, shape)
        self.draw_knowns(canvas)
        if self.active and self._cursor:
            pl = self.polylines.get(self.active)
            if pl and pl["pts"]:
                lx, ly = self.view.to_canvas(*pl["pts"][-1])
                cv2.line(canvas, (int(lx), int(ly)), (int(self._cursor[0]), int(self._cursor[1])),
                         C_PREVIEW, 1, cv2.LINE_AA)
        return canvas

    def redraw(self):
        if not hasattr(self, "_win_ok"):
            cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(WIN, self.canvas_w, self.canvas_h)
            cv2.setMouseCallback(WIN, self.on_mouse)
            self._win_ok = True
        cv2.imshow(WIN, self.draw())
        self.update_title()

    def run(self):
        self.redraw()
        while not self._quit:
            k = cv2.waitKey(30) & 0xFF
            if k != 0xFF:
                self.after_key(k)
                if self._quit:
                    break
                self.redraw()
        cv2.destroyAllWindows()
        print("bye")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Trace architectural geometry from a photograph.")
    ap.add_argument("image", help="path to the photograph")
    ap.add_argument("--json", "-j", help="JSON save file (default: image stem + .json)")
    args = ap.parse_args(argv)
    if not os.path.exists(args.image):
        sys.exit(f"error: no such image file: {args.image}")
    App(args.image, args.json).run()


if __name__ == "__main__":
    main()
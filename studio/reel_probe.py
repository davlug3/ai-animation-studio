"""Measure projected on-screen bounds of shot objects inside Blender.

Runs headless against a built shot scene.blend and reports, per object, the
normalized screen-space extents (0..1, origin bottom-left) across the shot's
frames. Used by studio.reel to check text against Reels safe areas.
"""
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

cfg_path, out_path = sys.argv[sys.argv.index("--") + 1:]
cfg = json.loads(Path(cfg_path).read_text())
scene = bpy.context.scene
camera = scene.camera
if camera is None:
    raise ValueError("Shot has no camera")

first, last = int(cfg["frames"][0]), int(cfg["frames"][1])
cam_local = camera.matrix_world.inverted()

result = {"camera": camera.name, "frames": [first, last], "objects": {}}
for name in cfg["objects"]:
    root = scene.objects.get(name)
    if root is None:
        result["objects"][name] = {"missing": True}
        continue
    extents = {"x_min": 1.0, "x_max": 0.0, "y_min": 1.0, "y_max": 0.0, "visible_frames": []}
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        deps = bpy.context.evaluated_depsgraph_get()
        meshes = [o.evaluated_get(deps) for o in (root, *root.children_recursive) if o.type == "MESH"]
        points = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
        if not points:
            continue
        projected = []
        in_front = False
        for p in points:
            if (cam_local @ p).z < 0:
                in_front = True
            v = world_to_camera_view(scene, camera, p)
            projected.append(v)
        if not in_front or not projected:
            continue
        xs = [v.x for v in projected]
        ys = [v.y for v in projected]
        extents["x_min"] = min(extents["x_min"], min(xs))
        extents["x_max"] = max(extents["x_max"], max(xs))
        extents["y_min"] = min(extents["y_min"], min(ys))
        extents["y_max"] = max(extents["y_max"], max(ys))
        extents["visible_frames"].append(frame)
    if extents["visible_frames"]:
        extents["height_fraction"] = round(extents["y_max"] - extents["y_min"], 4)
        extents["width_fraction"] = round(extents["x_max"] - extents["x_min"], 4)
    result["objects"][name] = extents

Path(out_path).write_text(json.dumps(result, indent=2))

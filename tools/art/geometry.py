"""Blender-side geometry vocabulary for the cinema. Units are metres, Z is up."""
from functools import lru_cache
from math import cos, sin, tau, radians
from pathlib import Path
import math
import random
import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

BASE = Path(__file__).resolve().parents[2] / ".flax-stage"
OUT = BASE / "bake"
MODELS = OUT / "Models"
IDENTITY = (0, 0, 0)
WHITE = (1, 1, 1, 1)
SCALE = {
    "floor": 3.2, "blue": 3.8, "plaster": 2.45, "concrete": 2.65,
    "brick": 1.94, "wood": 2.4, "steel": 1.26, "ply": 1.05, "cloth": 2.2,
    "dark": 1.5, "aluminium": 1.37, "moss": 2.6, "screen": 3.5,
}


def rotation(angles):
    if isinstance(angles, Quaternion):
        return angles
    return Euler(tuple(radians(v) for v in angles), "XYZ").to_quaternion()


def world(point):
    x, y, z = point
    return [x * 100, z * 100, y * 100]


def pose(position, angles, scale):
    # glTF uses -Z forward. Flax's Assimp conversion reflects that axis again.
    q = rotation(angles)
    return [*world(position), -q.x, -q.z, -q.y, q.w, scale[0], scale[2], scale[1]]


def tint(value):
    return (value, value, value, 1) if isinstance(value, (int, float)) else value


@lru_cache(maxsize=512)
def box_template(size, radius, segments):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for vertex in bm.verts:
        vertex.co = Vector(tuple(a * b for a, b in zip(vertex.co, size)))
    if radius > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(radius, min(size) * .44),
                        segments=segments, affect="EDGES", clamp_overlap=True)
    bm.verts.index_update()
    points = tuple(v.co.copy() for v in bm.verts)
    faces = tuple(tuple(v.index for v in f.verts) for f in bm.faces)
    bm.free()
    return points, faces


def material(key):
    existing = bpy.data.materials.get(key)
    if existing:
        return existing
    mat = bpy.data.materials.new(key)
    # Distinct fallback colours preserve slots when optimising the glTF primitives.
    rng = random.Random(key)
    mat.diffuse_color = (.25 + rng.uniform(-.12, .12), .24 + rng.uniform(-.08, .08), .20, 1)
    return mat


class Batch:
    """One draw mesh per material within an architectural section or instanced prop."""
    def __init__(self, name):
        self.name = name
        self.points = []
        self.faces = []
        self.materials = []
        self.uv = []
        self.colors = []
        self.smooth = []

    def mesh(self, points, faces, mat, color=WHITE, uvs=None, smooth=False, uv_offset=(0, 0)):
        start = len(self.points)
        points = [Vector(v) for v in points]
        self.points.extend(points)
        size = SCALE.get(mat, 1.5)
        colors = color if isinstance(color, list) else [tint(color)] * len(points)
        self.colors.extend(colors)
        for i, face in enumerate(faces):
            self.faces.append(tuple(v + start for v in face))
            self.materials.append(mat)
            self.smooth.append(smooth)
            if uvs is not None:
                self.uv.extend(uvs[i])
                continue
            normal = (points[face[1]] - points[face[0]]).cross(points[face[2]] - points[face[0]])
            axis = max(range(3), key=lambda a: abs(normal[a]))
            u, v = ((1, 2), (0, 2), (0, 1))[axis]
            for j in face:
                self.uv.append((points[j][u] / size + uv_offset[0], points[j][v] / size + uv_offset[1]))

    def box(self, pos, size, mat, bevel=0, angle=IDENTITY, color=WHITE, segments=2, offset=(0, 0)):
        coords, faces = box_template(tuple(size), bevel, segments)
        center, q = Vector(pos), rotation(angle)
        self.mesh([center + q @ v for v in coords], faces, mat, color, uv_offset=offset)

    def panel(self, corners, mat, color=WHITE, uv=None, smooth=False):
        self.mesh(corners, [tuple(range(len(corners)))], mat, color, [uv] if uv else None, smooth)

    def tube(self, a, b, r, mat="steel", n=12, color=WHITE, end=None):
        a, b = Vector(a), Vector(b)
        if (b - a).length < 1e-5:
            return
        end = r if end is None else end
        q = (b - a).to_track_quat("Z", "Y")
        circle = [q @ Vector((cos(i*tau/n), sin(i*tau/n), 0)) for i in range(n)]
        verts = [a + p * r for p in circle] + [b + p * end for p in circle]
        sides = [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
        length = (b - a).length
        uvs = [[(i/n, 0), ((i+1)/n, 0), ((i+1)/n, length), (i/n, length)] for i in range(n)]
        self.mesh(verts, sides, mat, color, uvs, True)
        self.panel(verts[:n][::-1], mat, color)
        self.panel(verts[n:], mat, color)

    def ring(self, center, axis, radius, wire, mat="steel", color=WHITE, n=48, sections=8):
        q = Vector(axis).to_track_quat("Z", "Y")
        verts, faces = [], []
        for i in range(n):
            angle = tau * i / n
            for j in range(sections):
                t = tau * j / sections
                local = ((radius + wire*cos(t))*cos(angle), (radius + wire*cos(t))*sin(angle), wire*sin(t))
                verts.append(Vector(center) + q @ Vector(local))
                a, b = i*sections, ((i+1) % n)*sections
                k = (j+1) % sections
                faces.append((a+j, b+j, b+k, a+k))
        self.mesh(verts, faces, mat, color, smooth=True)

    def cable(self, points, radius=.008, mat="dark", color=WHITE):
        for a, b in zip(points, points[1:]):
            self.tube(a, b, radius, mat, 7, color)

    def art(self, corners, key, index=0, cols=1, rows=8):
        x, y = index % cols, index // cols
        left, right = (x + .006) / cols, (x + .994) / cols
        bottom, top = 1 - (y + .99) / rows, 1 - (y + .01) / rows
        self.panel(corners, key, uv=[(left, bottom), (right, bottom), (right, top), (left, top)])

    def build(self):
        data = bpy.data.meshes.new(self.name)
        data.from_pydata(self.points, [], self.faces)
        names = list(dict.fromkeys(self.materials))
        for key in names:
            data.materials.append(material(key))
        indices = {k: i for i, k in enumerate(names)}
        data.polygons.foreach_set("material_index", np.array([indices[k] for k in self.materials], dtype=np.int32))
        data.polygons.foreach_set("use_smooth", np.array(self.smooth, dtype=bool))
        uv = data.uv_layers.new(name="Metres")
        uv.data.foreach_set("uv", np.asarray(self.uv, dtype=np.float32).ravel())
        color = data.color_attributes.new(name="Weathering", type="BYTE_COLOR", domain="POINT")
        color.data.foreach_set("color", np.asarray(self.colors, dtype=np.float32).ravel())
        data.color_attributes.active_color = color
        data.update()
        obj = bpy.data.objects.new(self.name, data)
        bpy.context.collection.objects.link(obj)
        return obj


class Site:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        MODELS.mkdir(parents=True, exist_ok=True)
        self.batches = {}
        self.levels = {}
        self.instances = []
        self.shapes = []
        self.props = {}
        self.names = []

    def batch(self, name):
        if name not in self.batches:
            self.batches[name] = Batch(name)
        return self.batches[name]

    def lod(self, original):
        # Authored glTF siblings are only exported. Keep the .blend full resolution.
        levels = self.levels.setdefault(original.name, [])
        levels.append(Batch(f"{original.name}_LOD{len(levels)+1}"))
        return levels[-1]

    def solid(self, batch, pos, size, mat="concrete", bevel=0, angle=IDENTITY, surface="Concrete", color=WHITE):
        batch.box(pos, size, mat, bevel, angle, color)
        self.collider(pos, size, surface, angle)

    def collider(self, pos, size, surface="Concrete", angle=IDENTITY):
        self.shapes.append((surface, *pose(pos, angle, size)))

    def put(self, key, pos, angle=IDENTITY, scale=1, distance=35):
        if isinstance(scale, (int, float)):
            scale = (scale, scale, scale)
        self.instances.append(("Prop_" + key, pos, angle, scale, distance))

    def rest(self, key, pos, angle=IDENTITY, scale=1, distance=35):
        """Ground a rotated prop at its lowest vertex. pos.z is the support height."""
        q = rotation(angle)
        down = q.inverted() @ Vector((0, 0, -1))
        offset = max(down.dot(p) for p in self.batches["Prop_" + key].points) * scale
        x, y, z = pos
        self.put(key, (x, y, z+offset), q, scale, distance)

    def export(self, obj, key):
        siblings = [batch.build() for batch in self.levels.get(key, ())]
        for level in siblings:
            level.select_set(True)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        dest = MODELS / (key + ".glb")
        previous = dest.read_bytes() if dest.exists() else None
        old_time = dest.stat().st_mtime_ns if previous else None
        result = bpy.ops.export_scene.gltf(
            filepath=str(dest), export_format="GLB", use_selection=True,
            export_yup=True, export_animations=False, export_materials="EXPORT",
            export_vertex_color="ACTIVE", export_normals=True, export_apply=True,
            export_texcoords=True, export_cameras=False, export_lights=False)
        if "FINISHED" not in result:
            raise RuntimeError(f"Failed to write {dest}")
        if previous == dest.read_bytes():
            # Avoid rebuilding unchanged signed-distance fields every time debris is moved.
            import os
            os.utime(dest, ns=(old_time, old_time))
        obj.select_set(False)
        for level in siblings:
            bpy.data.objects.remove(level, do_unlink=True)
        self.names.append(key)
        if key.startswith("Prop_"):
            self.props[key] = obj

    def finish(self):
        bpy.ops.object.select_all(action="DESELECT")
        for key, batch in self.batches.items():
            obj = batch.build()
            self.export(obj, key)
        placements = []
        for key, pos, angle, scale, distance in self.instances:
            obj = bpy.data.objects.new(key, self.props[key].data)
            bpy.context.collection.objects.link(obj)
            obj.location = pos
            obj.rotation_mode = "QUATERNION"
            obj.rotation_quaternion = rotation(angle)
            obj.scale = scale
            placements.append((key, distance * 100, *pose(pos, angle, scale)))
        for original in self.props.values():
            bpy.data.objects.remove(original, do_unlink=True)
        for name, rows in (("colliders", self.shapes), ("instances", placements)):
            with (OUT / (name + ".tsv")).open("w") as file:
                for row in rows:
                    file.write("\t".join(str(round(x, 6)) if isinstance(x, float) else str(x) for x in row) + "\n")
        (OUT / "lod_models.txt").write_text("".join(f"{key}\n" for key in sorted(self.levels)))
        (OUT / "models.txt").write_text("\n".join(self.names) + "\n")
        bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "Prometheus.blend"), compress=True)
        print(f"Prometheus: {len(self.names)} meshes, {len(placements)} instances, {len(self.shapes)} colliders")

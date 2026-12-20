"""Non-planar, chipped wall skins backed by structural masonry."""
from math import sin, cos, tau, radians
from random import Random
import bpy
import bmesh
from mathutils import Vector
from geometry import rotation, box_template

chips = Random(260486)


def _object(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def _fracture(x, z, w, h):
    # Break the perimeter into facets. Short alternating edges give the torn lip thickness.
    steps = 39
    rim = []
    for i in range(steps):
        t = i * tau / steps
        r = (1 + .13 * sin(3*t) + .11 * cos(5*t) + .06 * sin(11*t)) * chips.uniform(.86, 1.07)
        rim.append((x + w*r*cos(t), z + h*r*sin(t)))
    verts = [(a, y, b) for y in (-.22, .21) for a, b in rim]
    faces = [list(range(steps)), list(range(steps, steps*2))[::-1]]
    for i in range(steps):
        j = (i+1) % steps
        faces.append((i, i+steps, j+steps, j))
    return _object("Break", verts, faces), rim


def _remove(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def wall(site, batch, center, width, height, paint, yaw=0, wounds=(), depth=.38, physical=True):
    """The centre is on the nominal front face. A positive local Y points into the wall."""
    origin, q = Vector(center), rotation((0, 0, yaw))

    def point(x, y, z):
        return origin + q @ Vector((x, y, z))

    batch.box(point(0, depth/2 + .052, 0), (width, depth, height), "brick" if wounds else "concrete",
              .008, q, .78, offset=(chips.random(), chips.random()))
    if physical:
        site.collider(point(0, depth/2, 0), (width, depth+.12, height), "Concrete", q)
    if not wounds:
        batch.box(point(0, .018, 0), (width, .076, height), paint, .009, q,
                  chips.uniform(.68, .99), offset=(chips.random(), chips.random()))
        return

    vertices, faces = box_template((width, .087, height), 0, 1)
    skin = _object("Delaminated plaster", vertices, faces)
    for x, z, w, h in wounds:
        cutter, rim = _fracture(x, z, w, h)
        boolean = skin.modifiers.new("Spalled masonry", "BOOLEAN")
        boolean.operation, boolean.solver, boolean.object = "DIFFERENCE", "EXACT", cutter
        bpy.context.view_layer.objects.active = skin
        bpy.ops.object.modifier_apply(modifier=boolean.name)
        _remove(cutter)
        for k in range(0, len(rim), 2):
            u, v = rim[k]
            if abs(u) >= width/2 or abs(v) >= height/2:
                continue
            nx, nz = rim[(k+1) % len(rim)]
            tooth = [point(u, -.05, v), point(nx, -.044, nz),
                     point((u+nx)*.46 + .08*x, .052, (v+nz)*.46 + .08*z)]
            batch.panel(tooth, "concrete", chips.uniform(.4, .72))
        for row in range(-int(h/.088), int(h/.088)+1):
            v = z + row*.088
            for col in range(-int(w/.266)-1, int(w/.266)+2):
                u = x + (col+.5*(row % 2))*.266
                if ((u-x)/w)**2 + ((v-z)/h)**2 > .66 or abs(u)+.14 > width/2 or abs(v)+.05 > height/2:
                    continue
                if chips.random() < .13:
                    continue
                angle = q @ rotation((chips.uniform(-3, 3), chips.uniform(-2, 2), 0))
                site.put("BrickFace", point(u, chips.uniform(.013, .040), v), angle, (1, 1, 1), 22)
        if w > 1:
            for j in range(2):
                t = x + chips.uniform(-.6, .6)*w
                pts = [point(t, -.002, z-h*.63), point(t-.04, -.12, z-h*.31),
                       point(t+.025, -.09, z+.08*h), point(t-.02, .014, z+h*.60)]
                batch.cable(pts, .009, "steel", .43)
    # Subdivide before the displacement so the broken surface picks up the underlying mortar.
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, use_grid_fill=True)
    bm.to_mesh(skin.data)
    bm.free()
    texture = bpy.data.textures.get("Spall noise") or bpy.data.textures.new("Spall noise", type="CLOUDS")
    texture.noise_scale = .29
    disp = skin.modifiers.new("Warped render", "DISPLACE")
    disp.texture, disp.texture_coords, disp.strength = texture, "LOCAL", .028
    bevel = skin.modifiers.new("Crumbled edge", "BEVEL")
    bevel.width, bevel.segments, bevel.angle_limit = .008, 2, radians(43)
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(skin.evaluated_get(deps))
    points, weights = [], []
    for vertex in mesh.vertices:
        x, y, z = vertex.co
        points.append(point(x, .004+y, z))
        damp = max(0, 1 - (z + height/2) / 1.35) * (.64 + .3*sin(x*3.1))
        eroded = max(0, max(1.42-((x-u)**2/w**2 + (z-v)**2/h**2)**.5 for u, v, w, h in wounds))
        weights.append((min(1, .61 + .3*sin(x*.85 + z*.4)**2), min(1, eroded), min(1, damp), 1))
    batch.mesh(points, [tuple(p.vertices) for p in mesh.polygons], paint, weights, uv_offset=(chips.random(), chips.random()))
    bpy.data.meshes.remove(mesh)
    _remove(skin)

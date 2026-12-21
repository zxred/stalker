"""Instanced cast aluminium, plywood, masonry, and Poly Haven scan assets."""
import math
import random
import bpy
import bmesh
from math import sin, cos, tau, pi
from mathutils import Vector
from geometry import BASE, Batch, WHITE, rotation, tint
from fetch_sources import MODELS


def scanned(site):
    widths = dict(rock_07=.27, namaqualand_stones_01=.43, bark_debris_01=.39,
                  can_rusted=.117, power_box_01=.86)
    for name in MODELS:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(BASE / "art" / name / (name + ".gltf")))
        sources = set(bpy.data.objects) - before
        meshes = [obj for obj in sources if obj.type == "MESH"]
        # The source material names can equal the scan names. The Flax binding uses one unique slot.
        for obj in meshes:
            for mat in obj.data.materials:
                mat.name = "source_" + mat.name
        bpy.context.view_layer.update()
        coords = [obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
        low = Vector([min(p[k] for p in coords) for k in range(3)])
        high = Vector([max(p[k] for p in coords) for k in range(3)])
        mid = (low + high) / 2
        if name != "power_box_01":
            mid.z = low.z
        factor = widths[name] / max(high - low)
        batch = site.batch("Prop_" + name)
        for obj in sorted(meshes, key=lambda a: a.name):
            if len(obj.data.polygons) > 3700:
                mod = obj.modifiers.new("On-site scan retopology", "DECIMATE")
                mod.ratio = min(1.0, 3600 / len(obj.data.polygons))
                mod.use_collapse_triangulate = True
            graph = bpy.context.evaluated_depsgraph_get()
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
            points = [(obj.matrix_world @ v.co - mid) * factor for v in mesh.vertices]
            faces = [tuple(p.vertices) for p in mesh.polygons]
            layer = mesh.uv_layers.active.data
            uv = [[tuple(layer[i].uv) for i in p.loop_indices] for p in mesh.polygons]
            batch.mesh(points, faces, name, WHITE, uv, True)
            bpy.data.meshes.remove(mesh)
        for obj in sources:
            bpy.data.objects.remove(obj, do_unlink=True)


def chairs(site):
    # A bent plywood theatre seat is a shallow cylindrical shell, with its own rolled edge.
    for variant, label in enumerate([0, 1, 2, 3, 4, 5]):
        seat = site.batch("Prop_Seat" + str(variant))
        broken = variant == 4
        lowered = variant in (1, 3)
        tone = [.95, .82, .67, 1, .61, .85][variant]
        for side in (-1, 1):
            x = side*.267
            seat.box((x, .0, .028), (.07, .385, .042), "steel", .009, color=.62)
            seat.tube((x, .08, .045), (x, -.08, .602), .021, "steel", 10, .45)
            seat.tube((x, -.145, .025), (x, -.025, .41), .016, "steel", 10, .54)
            seat.box((x, .018, .607), (.052, .38, .042), "ply", .013, (-4, 0, 0), .54, 3)
            seat.tube((x, -.06, .425), (x, -.143, .782), .015, "steel", 10, .58)
            seat.tube((x-.027, -.04, .426), (x+.027, -.04, .426), .042, "steel", 16, .63)
        seat.tube((-.263, -.075, .32), (.263, -.075, .32), .023, "dark", 10)
        if not broken:
            base = (.0, .185, .421) if lowered else (.0, .009, .592)
            seat.box(base, (.468, .392, .031), "ply", .014, (3 if lowered else 78, 0, 0), tone, 3)
        points, faces = [], []
        for j in range(15):
            u = j/14
            x = (u-.5)*.49
            y = -.133 + .046*(2*u-1)**2
            top = .884 - .021*(2*u-1)**8
            if broken and j > 6:
                top -= .16 + .10 * sin(j*2.7)**2
            points.extend([(x,y,.45), (x,y+.025,.45), (x,y-.041,top), (x,y-.066,top)])
            if j:
                a = 4*(j-1)
                for k in range(4):
                    m = (k+1)%4
                    faces.append((a+k, a+k+4, a+m+4, a+m))
        faces.extend([(3, 2, 1, 0), (56, 57, 58, 59)])
        seat.mesh(points, faces, "ply", tone, smooth=True, uv_offset=(.14 * variant, .09*variant))
        for x in (-.208, .208):
            for z in (.514, .793):
                if not (broken and x > .1 and z > .6):
                    y = -.133 + .046*(x/.245)**2 - .066*(z-.45)/.434
                    seat.tube((x, y-.011, z), (x, y+.005, z), .008, "dark", 10)
        if not broken:
            seat.art([(-.047,-.173,.67), (.047,-.173,.67), (.047,-.188,.765), (-.047,-.188,.765)],
                     "numbers", label, 3, 2)


def projector(site):
    p = site.batch("Prop_Projector")
    p.box((0,0,.063), (.55,.81,.115), "dark", .045, segments=4)
    for z, dims in [(.39,(.43,.57,.63)), (.76,(.35,.49,.15)), (.862,(.54,.75,.084))]:
        p.box((0,0,z), dims, "machine", .024, segments=3)
    p.box((0,-.21,1.176), (.5,.61,.535), "machine", .045, segments=4)
    p.box((0,.241,1.185), (.32,.33,.406), "steel", .035, segments=3)
    for x in (-.252, .252):
        for j in range(12):
            p.box((x,-.385+j*.032,1.189), (.014,.019,.212), "dark", .004)
        for z in (.967, 1.382):
            p.tube((x,-.477,z),(x,.056,z),.015,"steel")
    for y, z, radius in [(.05, 1.713, .291), (-.452, 1.598, .195)]:
        p.tube((0, y, 1.096), (0,y,z), .021, "steel")
        p.tube((-.17,y,z), (.183,y,z), .04, "steel", 24)
        p.tube((-.063,y,z), (.063,y,z), radius*.71, "dark", 64)
        for x in (-.081,.081):
            p.ring((x,y,z),(1,0,0),radius,.012,"aluminium",.72,64)
            p.ring((x,y,z),(1,0,0),radius*.86,.007,"steel",.8)
            for j in range(7):
                t = j*tau/7
                p.tube((x,y,z),(x,y+radius*cos(t),z+radius*sin(t)),.012,"steel",10,.85)
    for y, r, d in [(.462,.112,.13), (.582,.093,.13), (.671,.11,.053), (.706,.081,.027)]:
        p.tube((0,y-d/2,1.257), (0,y+d/2,1.257), r, "dark" if r==.081 else "steel", 40)
    for x in (-.19,.19):
        for y in (-.27,.27):
            p.tube((x,y,.118), (x,y,.135), .025, "aluminium")
    for z in (.428,.548):
        for j in range(3):
            p.tube((-.018+j*.081,-.28,z),(-.018+j*.081,-.31,z),.024,"steel")
    p.cable([(-.16,-.33,1.35),(-.29,-.53,1.10),(-.31,-.51,.64),(-.23,-.33,.27)],.014)


def house(site):
    brick = site.batch("Prop_BrickFace")
    brick.box((0,0,0), (.254,.081,.078), "clay", .007, color=.8)
    site.lod(brick).box((0,0,0),(.254,.081,.078),"clay", color=.8)
    rubble = site.batch("Prop_Rubble")
    rng = random.Random(1430)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x*.173, y*.092, z*.078)) * rng.uniform(.86,1.09)
        v.co.x = min(.111, v.co.x)
        v.co.z = max(-.048, v.co.z)
    bm.verts.index_update()
    rubble.mesh([v.co.copy()+Vector((0,0,.048)) for v in bm.verts],
                [tuple(v.index for v in f.verts) for f in bm.faces], "plaster", .69)
    bm.free()

    for subdivisions in (2,1):
        sphere = bmesh.new()
        bmesh.ops.create_icosphere(sphere, subdivisions=subdivisions, radius=1)
        sphere.verts.index_update()
        points = [Vector((min(.111,v.co.x*.157), v.co.y*.092, max(0,v.co.z*.077+.048))) for v in sphere.verts]
        site.lod(rubble).mesh(points, [tuple(v.index for v in f.verts) for f in sphere.faces], "plaster", .69)
        sphere.free()

    panel = site.batch("Prop_Panel")
    panel.box((0,0,0), (.588, 1.17, .026), "aluminium", .006, color=.76)
    for x in (-.289,.289):
        panel.box((x,0,.034),(.011,1.161,.052),"steel",.003,color=.62)
    for y in (-.567,.567):
        panel.box((0,y,.034),(.553,.011,.05),"steel",.003)
    for j in range(7):
        x = -.204+j*.068
        panel.box((x,0,-.014),(.002,1.11,.002),"dark")
    # The long folds matter more than the subpixel perforations at 8 m and beyond.
    mid = site.lod(panel)
    mid.box((0,0,0),(.588,1.17,.026),"aluminium",color=.76)
    for x in (-.289,.289):
        mid.box((x,0,.034),(.011,1.161,.052),"steel",color=.62)
    site.lod(panel).box((0,0,.008),(.588,1.17,.042),"aluminium",color=.76)
    tube = site.batch("Prop_Lamp")
    tube.box((0,0,0), (1.29,.278,.068), "steel", .012)
    for y in (-.059, .059):
        tube.tube((-.579,y,-.066),(.579,y,-.066),.025,"porcelain",16,.65)
        for x in (-.592, .592):
            tube.box((x,y,-.051),(.028,.052,.09),"dark",.007)

    post = site.batch("Prop_Radiator")
    for j in range(13):
        post.box((-.48+j*.08,0,.30),(.069,.15,.551),"aluminium",.032,color=.45,segments=3)
    for z in (.103,.497):
        post.tube((-.6,0,z),(.6,0,z),.037,"steel",12,.51)
    for j in range(3):
        shard = site.batch("Prop_Glass" + str(j))
        points = [(rng.uniform(-.11,-.04),-.042,.001),(.073,-.032,.001),(.065,.024,.004),(.015,.09,.003)]
        if j == 1:
            points.pop(2)
        pigment = ((.34,.77,.89,1),(.64,.83,.68,1),(.93,.51,.23,1))[j]
        below = [(x,y,z-.0028) for x,y,z in points]
        shard.panel(points,"chip",pigment)
        shard.panel(below[::-1],"chip",pigment)
        for i,v in enumerate(points):
            k = (i+1) % len(points)
            shard.panel([v,below[i],below[k],points[k]],"chip",pigment)
        for a,b in zip(points,points[1:]+points[:1]):
            shard.tube(a,b,.0009,"aluminium",5,.79)
    for i in range(4):
        paper = site.batch("Prop_Notice" + str(i))
        for j in range(6):
            def corner(u,v):
                return ((u-.5)*.161, (v-.5)*.235, .003+.011*v**3+.003*sin(u*pi+v*7))
            u, v = j/6, (j+1)/6
            uv = [((i%2+a)/2, (1-i//2+b)/2) for a,b in [(0,u),(1,u),(1,v),(0,v)]]
            paper.panel([corner(0,u), corner(1,u), corner(1,v), corner(0,v)],"notice",.86,uv)
        flat = site.lod(paper)
        for lo,hi in ((0,.7),(.7,1)):
            uv = [((i%2+a)/2, (1-i//2+b)/2) for a,b in [(0,lo),(1,lo),(1,hi),(0,hi)]]
            flat.panel([corner(0,lo),corner(1,lo),corner(1,hi),corner(0,hi)],"notice",.86,uv)
    board = site.batch("Prop_Plank")
    board.box((0,0,0), (.129,1.43,.034), "wood", .006, color=.71)
    for y in (-.602, .607):
        board.tube((-.027,y,.011),(-.027,y,.029),.004,"dark",8)
    door = site.batch("Prop_Door")
    door.box((0,0,1.108), (.929,.065,2.214), "wood", .015, color=.61)
    for z in (.492,1.569):
        door.box((0,0,z), (.736,.079,.812), "ply", .01, color=.48)
    door.tube((.363,-.105,1.014),(.363,.105,1.014),.018)
    door.tube((.234,-.107,1.014),(.363,-.107,1.014),.017)
    door.tube((.234,.107,1.014),(.363,.107,1.014),.017)
    chairs(site)
    projector(site)
    scanned(site)

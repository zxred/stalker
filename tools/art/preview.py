"""Light and photograph the generated .blend offline with the same scans as the game."""
from pathlib import Path
import math
import os
import bpy
from mathutils import Vector

base = Path(__file__).resolve().parents[2] / ".flax-stage"
textures = base / "bake/Textures"
scene = bpy.context.scene
shot = os.getenv("SHOT", "foyer")
hall = shot == "hall"
high = bool(os.getenv("FINAL"))
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if high else 12
scene.cycles.max_bounces = 5 if high else 3
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 5
scene.cycles.volume_bounces = 0
scene.cycles.use_denoising = bpy.app.build_options.cycles and bool(os.getenv("OIDN"))
scene.cycles.sample_clamp_indirect = 5
scene.cycles.seed = 1986
scene.render.resolution_x = 1600 if high else 960
scene.render.resolution_y = 900 if high else 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(base / (shot + ("-large" if high else "") + ".png"))
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .14
swatches = {
    "dark": ("steel", (.18,.19,.2)), "aluminium": ("steel",(1.4,1.7,1.8)),
    "machine": ("steel",(.24,.33,.29)), "clay": ("brick",(1,.81,.69)),
    "porcelain": ("concrete",(1.22,1.18,1.14)), "brass": ("steel",(1.35,.97,.36)),
    "cloth": ("plaster",(.05,.042,.055)), "screen": ("plaster",(1.35,1.29,1.13)),
    "splinter": ("wood",(1.67,1.49,1.24)),
}


def texture(name, linear=False):
    tex = new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(textures/(name+".png")), check_existing=True)
    if linear:
        tex.image.colorspace_settings.name = "Non-Color"
    return tex.outputs[0]


def multiply(a, b):
    mix = new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    link(a, mix.inputs[1])
    if isinstance(b, tuple):
        mix.inputs[2].default_value = (*b,1)
    else:
        link(b, mix.inputs[2])
    return mix.outputs[0]


for mat in bpy.data.materials:
    name = mat.name
    src, pigment = swatches.get(name, (name, (1,1,1)))
    if name != "glass" and not (textures/(src+"_D.png")).exists():
        continue
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    link, new = tree.links.new, tree.nodes.new
    out = new("ShaderNodeOutputMaterial")
    attr = new("ShaderNodeVertexColor")
    attr.layer_name = "Weathering"
    if name == "glass":
        clear = new("ShaderNodeBsdfTransparent")
        link(multiply(attr.outputs[0], (.42,.42,.42)), clear.inputs[0])
        link(clear.outputs[0], out.inputs[0])
        continue
    base_color = multiply(texture(src+"_D"),pigment)
    if name == "birch":
        sky = new("ShaderNodeEmission")
        link(base_color, sky.inputs[0])
        sky.inputs[1].default_value = 2.85
        mat.cycles.emission_sampling = "NONE"
        link(sky.outputs[0],out.inputs[0])
        continue
    shader = new("ShaderNodeBsdfPrincipled")
    if name not in ("blue","plaster","moss"):
        base_color = multiply(base_color, attr.outputs[0])
    link(base_color,shader.inputs["Base Color"])
    if (textures/(src+"_ARM.png")).exists():
        separate = new("ShaderNodeSeparateColor")
        link(texture(src+"_ARM",True),separate.inputs[0])
        link(separate.outputs[1],shader.inputs["Roughness"])
        link(separate.outputs[2],shader.inputs["Metallic"])
        normal = new("ShaderNodeNormalMap")
        link(texture(src+"_N",True),normal.inputs["Color"])
        normal.inputs["Strength"].default_value = .46
        link(normal.outputs[0],shader.inputs["Normal"])
    if name == "floor":
        noise = new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = .54
        noise.inputs["Detail"].default_value = 6
        noise.inputs["Roughness"].default_value = .68
        link(new("ShaderNodeTexCoord").outputs["Object"],noise.inputs["Vector"])
        ramp = new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .484
        ramp.color_ramp.elements[1].position = .516
        link(noise.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],shader.inputs["Coat Weight"])
        shader.inputs["Coat Roughness"].default_value = .042
        shader.inputs["Coat IOR"].default_value = 1.335
        link(new("ShaderNodeNewGeometry").outputs["Normal"],shader.inputs["Coat Normal"])
    link(shader.outputs[0],out.inputs[0])

scene.world = bpy.data.worlds.new("Overcast sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.58,.72,1.0,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 1.1
bpy.data.objects["Exterior"].visible_shadow = False
bpy.ops.object.light_add(type="SUN",location=(-5,-12,8))
sun = bpy.context.object
sun.rotation_euler = Vector((.34,1,-.37)).to_track_quat("-Z","Y").to_euler()
sun.data.energy = 17
sun.data.angle = math.radians(.81)
sun.data.color = (1,.74,.45)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,22 if hall else -1,2.7))
mist = bpy.context.object
mist.scale = (12,20,6.1) if hall else (14,7,3.98)
mat = bpy.data.materials.new("Plaster dust")
mat.use_nodes = True
mat.node_tree.nodes.clear()
out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
vol = mat.node_tree.nodes.new("ShaderNodeVolumeScatter")
vol.inputs["Density"].default_value = .009 if hall else .020
vol.inputs["Anisotropy"].default_value = .48
mat.node_tree.links.new(vol.outputs[0],out.inputs["Volume"])
mist.data.materials.append(mat)


def daylight(eye, target, power, size, color):
    bpy.ops.object.light_add(type="AREA",location=eye)
    light = bpy.context.object
    light.rotation_euler = (Vector(target)-light.location).to_track_quat("-Z","Y").to_euler()
    light.data.energy = power
    light.data.size = size
    light.data.color = color


daylight((0,-7.53,4.2), (0,1,.4), 840, 11,(.64,.8,1))
if hall:
    daylight((-9,15,4.4),(0,26,0), 750,4,(1,.79,.53))
    daylight((6.3,25,7.47),(-1,27,-2), 1250,2,(.62,.76,1))
    daylight((-8.6,34,4.2),(1,37,-1),1120,3,(1,.73,.47))
    eye,target = (0,14.7,1.16),(.3,35,1.6)
else:
    eye,target = (6.68,3.98,1.42),(-.1,-7.2,1.94)
bpy.ops.object.camera_add(location=eye)
camera = bpy.context.object
camera.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
camera.data.lens = 18.5 if hall else 19
scene.camera = camera
bpy.ops.render.render(write_still=True)

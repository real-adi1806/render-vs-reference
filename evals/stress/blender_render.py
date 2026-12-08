"""Render the Blender fixtures headlessly.

    blender -b --factory-startup --python evals/stress/blender_render.py

Three small Cycles renders (CPU, 320 x 240, 24 samples) of one scene: a sphere
and a cube on a dark floor under one sun.

    blender_ref.png      the reference
    blender_dimmer.png   the sun at 0.6x strength, everything else the same
    blender_seed2.png    the reference again with another noise seed
"""

import os
import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = 2
scene.render.resolution_x = 320
scene.render.resolution_y = 240
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"

world = bpy.data.worlds.new("World")
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.004, 0.005, 0.008, 1.0)
scene.world = world


def material(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = 0.6
    return mat


bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
bpy.context.object.data.materials.append(material("floor", (0.01, 0.011, 0.014, 1)))
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 1.0), segments=64, ring_count=32)
bpy.ops.object.shade_smooth()
bpy.context.object.data.materials.append(material("ball", (0.85, 0.55, 0.3, 1)))
bpy.ops.mesh.primitive_cube_add(size=0.8, location=(1.3, -0.5, 0.4))
bpy.context.object.data.materials.append(material("box", (0.3, 0.5, 0.85, 1)))

bpy.ops.object.light_add(type="SUN", location=(4, -4, 6), rotation=(0.9, 0.0, 0.7))
sun = bpy.context.object
sun.data.energy = 4.0

bpy.ops.object.camera_add(location=(0.4, -6.5, 2.2), rotation=(1.36, 0.0, 0.0))
scene.camera = bpy.context.object


def render(name, energy, seed):
    sun.data.energy = energy
    scene.cycles.seed = seed
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


render("blender_ref.png", 4.0, 1)
render("blender_dimmer.png", 2.4, 1)
render("blender_seed2.png", 4.0, 2)
print("blender fixtures written to", OUT)

"""One picture for the owner's phone: each model from the front, side and back next to a 1.7 m person, with its triangles.

  blender -b --factory-startup -P tools/claude/models/show.py -- <picture.jpg> <model.glb or .fbx>[@height in metres] ...

One row per model: several props together, or a heavier and a lighter version under each other.
Give the height for a raw generated file, which has no real size yet. Shows the texture, not the light of the game.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

PERSON = 1.7
VIEWS = (0, 90, 180)
GREY, INK = (.45, .47, .55, 1), (.12, .13, .2, 1)


def main(picture, *models):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows = [_load(model) for model in models]
    bottom, right = 0.0, 0.0
    for shapes, ground, size, label in rows:
        tall = max(size.z, PERSON)
        bottom -= tall * 1.3
        step = max(size.x, size.y) * 1.15
        for number, degrees in enumerate(VIEWS):
            place = Matrix.Translation((1 + step * (number + .5), 0, bottom)) @ Matrix.Rotation(math.radians(-degrees), 4, 'Z') @ ground
            for mesh, world in shapes:
                copy = bpy.data.objects.new("view", mesh)
                copy.matrix_world = place @ world
                bpy.context.scene.collection.objects.link(copy)
        _person(.4, bottom)
        _label(label, bottom + tall * 1.06, tall * .07)
        right = max(right, 1 + step * len(VIEWS))
    _render(picture, right, -bottom + PERSON * .1)


def _load(model):
    path, _, height = model.partition("@")
    before = set(bpy.context.scene.objects)
    (bpy.ops.import_scene.gltf if path.lower().endswith("glb") else bpy.ops.import_scene.fbx)(filepath=path)
    new = [o for o in bpy.context.scene.objects if o not in before]
    parts = [o for o in new if o.type == 'MESH' and len(o.data.polygons)]
    if not parts:
        raise ValueError("no mesh in " + path)
    bpy.context.view_layer.update()
    corners = [p.matrix_world @ Vector(c) for p in parts for c in p.bound_box]
    low, high = (Vector([pick(c[i] for c in corners) for i in range(3)]) for pick in (min, max))
    scale = float(height) / (high.z - low.z) if height else 1
    size = (high - low) * scale
    ground = Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)))
    graph = bpy.context.evaluated_depsgraph_get()
    shapes = [(bpy.data.meshes.new_from_object(p.evaluated_get(graph), depsgraph=graph), p.matrix_world.copy()) for p in parts]
    for obj in new:
        bpy.data.objects.remove(obj, do_unlink=True)
    triangles = sum(len(p.vertices) - 2 for mesh, _ in shapes for p in mesh.polygons)
    label = f"{os.path.splitext(os.path.basename(path))[0]}   {triangles:,} triangles   {size.z:.2f} m"
    print("shown:", label)
    return shapes, ground, size, label


def _paint(obj, colour):
    material = bpy.data.materials.new("plain")
    material.diffuse_color = colour
    obj.data.materials.append(material)


def _person(x, z):
    bpy.ops.mesh.primitive_cylinder_add(radius=.2, depth=PERSON - .3, location=(x, 0, z + (PERSON - .3) / 2))
    _paint(bpy.context.object, GREY)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(x, 0, z + PERSON - .15))
    _paint(bpy.context.object, GREY)


def _label(text, z, size):
    curve = bpy.data.curves.new("label", 'FONT')
    curve.body, curve.size = text, size
    label = bpy.data.objects.new("label", curve)
    label.location, label.rotation_euler = (.2, 0, z), (math.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(label)
    _paint(label, INK)


def _render(picture, width, height):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'TEXTURE'
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new("plain")
    scene.world.color = (.85, .88, .92)
    pixels = min(1600 / width, 2000 / height)
    scene.render.resolution_x, scene.render.resolution_y = round(width * pixels), round(height * pixels)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(width, height)
    tilt = math.radians(10)
    camera.location = Vector((width / 2, 0, -height / 2)) + Vector((0, -math.cos(tilt), math.sin(tilt))) * 50
    camera.rotation_euler = (math.pi / 2 - tilt, 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.filepath = os.path.abspath(picture)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1:])

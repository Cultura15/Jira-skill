"""Turns a generated model (.glb) into the files the game needs, within limits.json. Runs in Blender:

  blender -b --factory-startup -P tools/claude/models/prepare_model.py -- raw.glb <type> <height in metres> <out folder> <name> [triangles] [texture]

Writes <name>.glb (close up, textures inside), <name>.fbx (the same shape) and <name>_far1.fbx, <name>_far2.fbx.
One mesh, standing on the ground, at its real size, centred. Colour and glow textures stay; the others go.
[triangles] and [texture] make the close-up version lighter than the type allows; they can't go over it.
Not for characters: joining and reducing breaks a skeleton.
"""
import json
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

LIMITS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "limits.json")


def main(raw, kind, height, folder, name, triangles=None, texture=None):
    with open(LIMITS, encoding="utf-8") as file:
        limit = json.load(file)["types"][kind]
    if kind == "character":
        raise ValueError("characters need another way: this step would break the skeleton")
    counts = list(limit["triangles"])
    if triangles:
        counts = [min(count, int(triangles)) for count in counts]
    pixels = min(limit["texture"], int(texture or limit["texture"]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw)
    model = _one_mesh(name)
    _stand_on_ground(model, float(height))
    for number, material in enumerate(model.data.materials):
        material.name = name if number == 0 else f"{name}_{number + 1}"
        _colour_and_glow_only(material)
    _shrink_textures(pixels)

    os.makedirs(folder, exist_ok=True)
    print(f"raw triangles={len(model.data.polygons)} materials={len(model.data.materials)}")
    for level, most in enumerate(counts):
        version = _reduced(model, most, name if level == 0 else f"{name}_far{level}")
        path = os.path.join(folder, version.name)
        _select(version)
        if level == 0:
            bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_animations=False)
        bpy.ops.export_scene.fbx(filepath=path + ".fbx", use_selection=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z',
                                 axis_up='Y', bake_space_transform=True, mesh_smooth_type='OFF', bake_anim=False)
        print(f"{version.name}: triangles={len(version.data.polygons)} limit={most} size={tuple(round(s, 2) for s in version.dimensions)}")


def _one_mesh(name):
    parts = [o for o in bpy.context.scene.objects if o.type == 'MESH' and len(o.data.polygons)]
    if not parts:
        raise ValueError("no mesh in the file")
    for part in parts:
        world = part.matrix_world.copy()
        part.data = part.data.copy()
        part.parent = None
        part.matrix_world = Matrix()
        part.data.transform(world)
        if world.is_negative:
            part.data.flip_normals()
    _select(*parts)
    if len(parts) > 1:
        bpy.ops.object.join()
    model = bpy.context.view_layer.objects.active
    model.name = name + "_raw"

    # corners are split along texture seams: unjoined, a reduction tears the model open there
    work = bmesh.new()
    work.from_mesh(model.data)
    bmesh.ops.remove_doubles(work, verts=work.verts, dist=max(model.dimensions) * 1e-5)
    bmesh.ops.triangulate(work, faces=work.faces)
    work.to_mesh(model.data)
    work.free()
    return model


def _stand_on_ground(model, height):
    low, high = ([pick(v.co[i] for v in model.data.vertices) for i in range(3)] for pick in (min, max))
    centre = Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]))
    model.data.transform(Matrix.Scale(height / (high[2] - low[2]), 4) @ centre)
    model.data.update()


def _colour_and_glow_only(material):
    tree = material.node_tree
    shader = next((n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if tree else None
    if shader is None:
        return
    for key in ("Metallic", "Roughness", "Normal"):
        for link in list(shader.inputs[key].links):
            tree.links.remove(link)
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = .8


def _shrink_textures(most):
    for image in bpy.data.images:
        longest = max(image.size)
        if longest > most:
            image.scale(*(max(1, round(side * most / longest)) for side in image.size))
            image.pack()


def _reduced(model, triangles, name):
    """The version with the most triangles that still fits: a fixed ratio often ends far below what is allowed."""
    if len(model.data.polygons) <= triangles:
        return _version(model, name, 1)
    low, high, best = 0.0, 1.0, None
    for _ in range(9):
        ratio = (low + high) / 2
        version = _version(model, name, ratio)
        if len(version.data.polygons) > triangles:
            high, worse = ratio, version
        else:
            low, worse, best = ratio, best, version
        if worse:
            bpy.data.objects.remove(worse, do_unlink=True)
    if best is None:
        raise ValueError(f"{name}: can't get down to {triangles} triangles, too many loose parts: remove the small ones first")
    best.name = best.data.name = name
    return best


def _version(model, name, ratio):
    version = model.copy()
    version.data = model.data.copy()
    version.name = version.data.name = name
    bpy.context.scene.collection.objects.link(version)
    _select(version)
    if ratio < 1:
        modifier = version.modifiers.new("reduce", 'DECIMATE')
        modifier.ratio = ratio
        modifier.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return version


def _select(*objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1:])

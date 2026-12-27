"""Makes a light version of a model. Runs inside Blender, normally sent by /optimize-model.

  ns = {}; exec(open(r"<repo>/tools/claude/models/optimize_model.py").read(), ns)
  result = ns["optimize"](source=..., out_fbx=..., scale=1.0, tol_cm=1.5)

Works in its own scene (OPT_<name>), so whatever else is open in Blender stays as it is.
"""
import math
import os
import random
import struct
import time
import zlib

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

CELLS = 8          # palette is CELLS x CELLS colours
CELL_PX = 4
MAX_SAMPLES = 6000


def optimize(source, out_fbx, scale=1.0, tol_cm=1.5, detail=None, palette_dir=None, keep_parts=False,
             remove_hidden=True, on_ground=True, blend_copy=None):
    """scale: size in the scene divided by size in the file. tol_cm: how far the surface may move, in scene centimetres.
    detail: {part of an object name: its own tol_cm}. palette_dir: merge plain colours into one material (glb only).
    keep_parts: one mesh per part, same names and materials (buildings). Use remove_hidden=False when players can go
    inside: the hidden test only looks from outside."""
    started = time.time()
    name = os.path.splitext(os.path.basename(out_fbx))[0]
    scene, parts, was_there = _import(source, name)
    unit = 1 / (100 * scale)

    turned = sum(_face_outwards(mesh) for mesh in {o.data for o in parts}) if remove_hidden else 0

    lights, cache, report = [], {}, {}
    for obj in parts:
        limit = next((cm for key, cm in (detail or {}).items() if key in obj.name), tol_cm) * unit
        key = (obj.data.name, limit, tuple(round(s, 5) for s in obj.matrix_world.to_scale()))
        if key not in cache:
            cache[key] = _simplify(obj, limit)
        mesh, before, moved = cache[key]
        lights.append((obj, mesh))
        report[obj.name] = [before, len(mesh.polygons), round(moved / unit, 2)]

    hidden = _hidden_faces(lights, on_ground) if remove_hidden else {}
    warnings = [f"{obj.name}: every face counted as hidden, check that it is really inside something"
                for obj, mesh in lights if len(hidden.get(obj.name, ())) == len(mesh.polygons)]
    if keep_parts:
        exported, colours = _separate(scene, lights, hidden), []
    else:
        exported, colours = _merge(scene, lights, hidden, palette_dir is not None)
        if colours:
            _write_palette(palette_dir, name, colours)

    size_change = _size_change(parts, exported) / unit
    if size_change > 2 * max([tol_cm, *(detail or {}).values()]):
        warnings.append(f"the outline moved {size_change:.1f} cm")
    _export(scene, exported, out_fbx, keep_parts)
    if blend_copy:
        os.makedirs(os.path.dirname(blend_copy), exist_ok=True)
        bpy.data.libraries.write(blend_copy, {scene}, fake_user=True)
    after = {o.name: len(o.data.polygons) for o in exported if o.type == 'MESH'}
    total = sum(r[0] for r in report.values())
    worst = sorted(report.items(), key=lambda kv: -kv[1][1])[:15]
    return {"warnings": warnings, "before": total, "after": sum(after.values()), "saved_percent": round(100 - 100 * sum(after.values()) / total, 1),
            "meshes": after, "hidden_removed": sum(map(len, hidden.values())), "inside_out_faces_turned": turned, "palette_colours": [c[0] for c in colours],
            "heaviest_parts [before, after, moved cm]": dict(worst), "vertex_colours": any(o.data.color_attributes for o in parts),
            "reused_scene": was_there, "seconds": round(time.time() - started, 1)}


def _import(source, name):
    title = "OPT_" + name
    scene = bpy.data.scenes.get(title)
    was_there = scene is not None
    if was_there:
        for obj in [o for o in scene.objects if o.get("light")]:
            bpy.data.objects.remove(obj, do_unlink=True)
    else:
        scene = bpy.data.scenes.new(title)
    bpy.context.window.scene = scene
    if not was_there:
        if source.lower().endswith((".glb", ".gltf")):
            bpy.ops.import_scene.gltf(filepath=source)
        else:
            bpy.ops.import_scene.fbx(filepath=source)
    bpy.context.view_layer.update()
    return scene, [o for o in scene.objects if o.type == 'MESH' and len(o.data.polygons)], was_there


def _face_outwards(mesh):
    """Some closed shapes are modelled inside out, which a two-sided material hides. Turns them the right way."""
    work = bmesh.new()
    work.from_mesh(mesh)
    origin = work.faces.layers.int.new("origin")
    for face in work.faces:
        face[origin] = face.index
    bmesh.ops.triangulate(work, faces=work.faces)
    bmesh.ops.remove_doubles(work, verts=work.verts, dist=max((v.co.length for v in work.verts), default=1) * 1e-5)
    waiting, wrong = set(work.faces), set()
    while waiting:
        stack, island = [waiting.pop()], []
        while stack:
            face = stack.pop()
            island.append(face)
            for near in (g for e in face.edges for g in e.link_faces if g in waiting):
                if near in waiting:
                    waiting.remove(near)
                    stack.append(near)
        if any(len(e.link_faces) == 1 for f in island for e in f.edges):
            continue
        centre = island[0].verts[0].co.copy()
        if sum((f.verts[0].co - centre).dot((f.verts[1].co - centre).cross(f.verts[2].co - centre)) for f in island) < 0:
            wrong.update(f[origin] for f in island)
    work.free()
    if wrong:
        normals = {(p.index, mesh.loops[l].vertex_index): Vector(mesh.corner_normals[l].vector) * (-1 if p.index in wrong else 1)
                   for p in mesh.polygons for l in p.loop_indices}
        for index in wrong:
            mesh.polygons[index].flip()
        mesh.update()
        mesh.normals_split_custom_set([normals[p.index, mesh.loops[l].vertex_index] for p in mesh.polygons for l in p.loop_indices])
    return len(wrong)


def _size_change(parts, exported):
    def box(objects):
        points = [o.matrix_world @ v.co for o in objects if o.type == 'MESH' for v in o.data.vertices]
        return [pick(p[i] for p in points) for pick in (min, max) for i in range(3)]
    bpy.context.view_layer.update()
    return max(abs(a - b) for a, b in zip(box(parts), box(exported)))


def _simplify(obj, limit):
    """Fewest triangles whose surface stays within limit of the original. Result is in the object's own space."""
    size = obj.matrix_world.to_scale()
    limit /= max(abs(size.x), abs(size.y), abs(size.z), 1e-9)
    dense = bmesh.new()
    dense.from_mesh(obj.data)
    bmesh.ops.triangulate(dense, faces=dense.faces)
    before = len(dense.faces)
    bmesh.ops.remove_doubles(dense, verts=dense.verts, dist=limit * .02)
    bmesh.ops.dissolve_degenerate(dense, edges=dense.edges, dist=limit * .02)
    bmesh.ops.triangulate(dense, faces=dense.faces)
    tree = BVHTree.FromBMesh(dense)
    points = _sample([v.co.copy() for v in dense.verts])

    temp = bpy.data.objects.new("opt_tmp", bpy.data.meshes.new("opt_tmp"))
    dense.to_mesh(temp.data)
    for slot in obj.data.materials:
        temp.data.materials.append(slot)
    bpy.context.scene.collection.objects.link(temp)
    modifier = temp.modifiers.new("d", 'DECIMATE')
    low, high, best, moved = 0.0, 1.0, None, 0.0
    for _ in range(8):
        modifier.ratio = (low + high) / 2
        candidate = _evaluated(temp)
        distance = _distance(candidate, tree, points) if candidate.polygons else 1e9
        if distance <= limit:
            if best:
                bpy.data.meshes.remove(best)
            high, best, moved = modifier.ratio, candidate, distance
        else:
            bpy.data.meshes.remove(candidate)
            low = modifier.ratio
    if best is None:
        temp.modifiers.clear()
        best = _evaluated(temp)
    bpy.data.objects.remove(temp, do_unlink=True)
    _copy_shading(obj.data, best, limit)
    dense.free()
    return best, before, moved * max(abs(size.x), abs(size.y), abs(size.z))


def _evaluated(obj):
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.triangulate(work, faces=work.faces)
    work.to_mesh(mesh)
    work.free()
    return mesh


def _sample(items):
    return items if len(items) <= MAX_SAMPLES else random.Random(1).sample(items, MAX_SAMPLES)


def _distance(mesh, tree, points):
    corners = [v.co for v in mesh.vertices]
    new = BVHTree.FromPolygons(corners, [p.vertices for p in mesh.polygons])
    probes = [p.center for p in mesh.polygons] + [(corners[e.vertices[0]] + corners[e.vertices[1]]) / 2 for e in mesh.edges]
    worst = 0
    for target, group in ((new, points), (tree, _sample(probes))):
        for point in group:
            worst = max(worst, target.find_nearest(point)[3] or 0)
    return worst


def _copy_shading(source, light, limit):
    """Every corner takes the original shading from the nearest original face that looks the same way."""
    source.calc_loop_triangles()
    triangles = source.loop_triangles
    corners = [v.co for v in source.vertices]
    tree = BVHTree.FromPolygons(corners, [t.vertices for t in triangles])
    normals = [Vector(n.vector) for n in source.corner_normals]
    result = []
    for face in light.polygons:
        for index in face.vertices:
            corner = light.vertices[index].co
            point = corner.lerp(face.center, .08)
            best, score = None, -2
            for place, _, tri, distance in tree.find_nearest_range(point, limit * 3):
                match = triangles[tri].normal.dot(face.normal) - .2 * distance / (limit * 3)
                if match > score:
                    best, score = (place, tri), match
            normal = face.normal.copy()
            if best and score > .5:
                tri = triangles[best[1]]
                if tri.area > 1e-10:
                    a, b, c = (corners[v] for v in tri.vertices)
                    near = tree.find_nearest(corner)
                    place = near[0] if near[2] == best[1] else best[0]
                    mixed = barycentric_transform(place, a, b, c, *(normals[l] for l in tri.loops))
                    if mixed.length > .1 and mixed.dot(face.normal) > .2:
                        normal = mixed.normalized()
            result.append(normal)
    light.polygons.foreach_set("use_smooth", [True] * len(light.polygons))
    light.normals_split_custom_set(result)


def _shader(material):
    if material and material.node_tree:
        return next((n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def _see_through(material):
    shader = _shader(material)
    alpha = shader and shader.inputs["Alpha"]
    return bool(alpha and (alpha.is_linked or alpha.default_value < .99))


def _plain_colour(material):
    shader = _shader(material)
    if not shader or _see_through(material):
        return None
    inputs = [shader.inputs[k] for k in ("Base Color", "Emission Color", "Metallic", "Roughness", "Normal")]
    if any(i.is_linked for i in inputs):
        return None
    glow = tuple(inputs[1].default_value)[:3] if shader.inputs["Emission Strength"].default_value > 0 else (0, 0, 0)
    return tuple(inputs[0].default_value)[:3], glow, inputs[2].default_value, inputs[3].default_value


def _hidden_faces(lights, on_ground):
    """Faces no camera outside can see: every direction from every sample point hits something solid."""
    corners, faces = [], []
    for obj, mesh in lights:
        start = len(corners)
        corners += [obj.matrix_world @ v.co for v in mesh.vertices]
        for face in mesh.polygons:
            slot = mesh.materials[face.material_index] if mesh.materials else None
            if not _see_through(slot):
                faces.append([start + i for i in face.vertices])
    span = max((c.length for c in corners), default=1) * 4
    size = max(max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3))
    if on_ground:
        floor = min(c.z for c in corners) - size * 1e-4
        start = len(corners)
        corners += [Vector((x * span * 5, y * span * 5, floor)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces.append([start, start + 1, start + 2, start + 3])
    tree = BVHTree.FromPolygons(corners, faces)

    directions = []
    for i in range(200):
        z = 1 - 2 * (i + .5) / 200
        ring, turn = math.sqrt(1 - z * z), i * 2.399963
        directions.append(Vector((ring * math.cos(turn), ring * math.sin(turn), z)))
    random.Random(1).shuffle(directions)
    dice = random.Random(2)
    corner_spots = [(1/3, 1/3, 1/3), (.94, .03, .03), (.03, .94, .03), (.03, .03, .94), (.48, .48, .04), (.04, .48, .48), (.48, .04, .48)]

    hidden = {}
    for obj, mesh in lights:
        world, open_mesh = obj.matrix_world, _is_open(mesh)
        if open_mesh:
            continue  # a single sheet is seen from both sides
        dead = set()
        for face in mesh.polygons:
            a, b, c = (world @ mesh.vertices[i].co for i in face.vertices)
            normal = (b - a).cross(c - a)
            if normal.length < 1e-14:
                dead.add(face.index)
                continue
            if world.is_negative:
                normal.negate()
            normal.normalize()
            facing = [d for d in directions if d.dot(normal) > .03]
            lift = normal * size * 1e-4
            if any(not tree.ray_cast(a * s[0] + b * s[1] + c * s[2] + lift, d)[0] for s in corner_spots for d in facing):
                continue
            # a big face can still show through a narrow gap: more points, fewer directions each
            extra = min(200, int((b - a).cross(c - a).length / 2 / (size * .01) ** 2))
            for _ in range(extra):
                u, v = dice.random(), dice.random()
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                point = a + (b - a) * u + (c - a) * v + lift
                if any(not tree.ray_cast(point, d)[0] for d in dice.sample(facing, min(30, len(facing)))):
                    break
            else:
                dead.add(face.index)
        hidden[obj.name] = dead
    return hidden


def _is_open(mesh):
    uses = {}
    for face in mesh.polygons:
        for key in face.edge_keys:
            uses[key] = uses.get(key, 0) + 1
    return sum(1 for n in uses.values() if n == 1) > len(uses) * .02


def _merge(scene, lights, hidden, use_palette):
    groups, colours = {}, []
    for obj, mesh in lights:
        world = obj.matrix_world
        turn = world.to_3x3().inverted_safe().transposed()
        two_sided = _is_open(mesh)
        uv = mesh.uv_layers.active.data if mesh.uv_layers else None
        normals = [Vector(n.vector) for n in mesh.corner_normals]
        for face in mesh.polygons:
            if face.index in hidden.get(obj.name, ()):
                continue
            material = mesh.materials[face.material_index] if mesh.materials else None
            colour = _plain_colour(material) if use_palette else None
            label, cell = material.name.split(".0")[0] if material else "None", None
            if colour:
                if (label, colour) not in colours:
                    colours.append((label, colour))
                index = colours.index((label, colour))
                cell = ((index % CELLS + .5) / CELLS, 1 - (index // CELLS + .5) / CELLS)
                label = "FlatTwoSided" if two_sided else "Flat"
            group = groups.setdefault(label, {"verts": {}, "co": [], "faces": [], "normals": [], "uv": [], "material": material if not colour else None})
            loops = list(face.loop_indices)
            if world.is_negative:
                loops.reverse()
            corner_ids = []
            for loop in loops:
                index = mesh.loops[loop].vertex_index
                key = (obj.name, index)
                if key not in group["verts"]:
                    group["verts"][key] = len(group["co"])
                    group["co"].append(world @ mesh.vertices[index].co)
                corner_ids.append(group["verts"][key])
                group["normals"].append((turn @ normals[loop]).normalized())
                group["uv"].append(cell or (tuple(uv[loop].uv) if uv else (0, 0)))
            group["faces"].append(corner_ids)
    if len(colours) > CELLS * CELLS:
        raise ValueError(f"{len(colours)} colours do not fit the palette")

    result = []
    for label, group in groups.items():
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(group["co"], [], group["faces"])
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [n for pair in group["uv"] for n in pair])
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.normals_split_custom_set(group["normals"])
        mesh.materials.append(group["material"] or bpy.data.materials.get(label) or bpy.data.materials.new(label))
        obj = bpy.data.objects.new(label, mesh)
        obj["light"] = True
        scene.collection.objects.link(obj)
        result.append(obj)
    return result, colours


def _separate(scene, lights, hidden):
    result = []
    for obj, mesh in lights:
        copies, _ = _merge(scene, [(obj, mesh)], hidden, False)
        bpy.ops.object.select_all(action='DESELECT')
        for copy in copies:
            copy.select_set(True)
        if not copies:
            continue
        bpy.context.view_layer.objects.active = copies[0]
        if len(copies) > 1:
            bpy.ops.object.join()
        copies[0]["was"] = obj.name
        result.append(copies[0])
    return result


def _export(scene, objects, path, keep_parts):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    renamed = []
    if keep_parts:  # Unity finds parts by name, so the copies borrow the original names for the export
        for obj in objects:
            original = scene.objects[obj["was"]]
            title = original.name
            original.name = title[:50] + "__src"
            obj.name = title
            renamed.append((obj, original, title))
    for obj in scene.objects:
        obj.select_set(obj in objects)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=True, mesh_smooth_type='OFF', bake_anim=False, add_leaf_bones=False)
    for obj, original, title in renamed:
        obj.name = title[:50] + "__light"
        original.name = title


def _write_palette(folder, name, colours):
    side = CELLS * CELL_PX
    base, glow, metal = ([[(0, 0, 0, 255)] * side for _ in range(side)] for _ in range(3))
    for index, (_, (colour, emission, metallic, roughness)) in enumerate(colours):
        left, top = index % CELLS * CELL_PX, index // CELLS * CELL_PX
        for y in range(top, top + CELL_PX):
            for x in range(left, left + CELL_PX):
                base[y][x] = (*map(_srgb, colour), 255)
                glow[y][x] = (*map(_srgb, emission), 255)
                metal[y][x] = (round(metallic * 255),) * 3 + (round((1 - roughness) * 255),)
    os.makedirs(folder, exist_ok=True)
    for suffix, rows in (("Base", base), ("Emission", glow), ("MetalSmooth", metal)):
        _write_png(os.path.join(folder, f"{name}_{suffix}.png"), rows)


def _srgb(value):
    value = min(max(value, 0), 1)
    return round(255 * (12.92 * value if value <= .0031308 else 1.055 * value ** (1 / 2.4) - .055))


def _write_png(path, rows):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\0" + bytes(n for pixel in row for n in pixel) for row in rows)
    header = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    with open(path, "wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

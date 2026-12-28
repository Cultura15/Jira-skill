"""Checks a model file, and its far-away versions, against limits.json. Needs no Unity and no Blender.

  python3 tools/claude/models/check_model.py                                            lists the limits
  python3 tools/claude/models/check_model.py small_prop stamp.glb stamp_far1.fbx
  python3 tools/claude/models/check_model.py close_prop lamp.glb --triangles 500      this model's own, lower number

Exit code 0: within the limits. 1: over, or a far version is missing. 2: can't be checked, which is never a pass.
Textures are only read from inside .glb files; an .fbx from our tools has none.
"""
import json
import os
import struct
import sys
import zlib

LIMITS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "limits.json")


def main(args):
    with open(LIMITS, encoding="utf-8") as file:
        types = json.load(file)["types"]
    if not args:
        for name, limit in types.items():
            print(f"{name}: triangles {limit['triangles']}, materials {limit['materials']}, texture {limit['texture']} px")
        return 0
    if args[0] not in types or len(args) < 2:
        print(f"usage: check_model.py <{'|'.join(types)}> <close model> [far version] [farther version]")
        return 2

    limit, files, problems = types[args[0]], args[1:], []
    if "--triangles" in files:
        at = files.index("--triangles")
        own, files = int(files[at + 1]), files[:at]
        limit["triangles"][0] = min(own, limit["triangles"][0])
    for level, path in enumerate(files):
        if level >= len(limit["triangles"]):
            problems.append(f"{args[0]} has no version {level}: {path}")
            break
        try:
            triangles, materials, textures = measure(path)
        except (OSError, KeyError, ValueError, IndexError, struct.error, zlib.error) as error:
            print(f"CAN'T CHECK {path}: {error!r}")
            return 2
        if not triangles:
            print(f"CAN'T CHECK {path}: no triangles found")
            return 2
        largest = max(textures, default=0)
        print(f"LOD{level} {os.path.basename(path)}: triangles={triangles}/{limit['triangles'][level]} "
              f"materials={materials}/{limit['materials'][level]} largest texture={largest or 'none inside'}/{limit['texture']}")
        problems += [f"LOD{level}: {what} {value}, limit {most}" for what, value, most in (
            ("triangles", triangles, limit["triangles"][level]),
            ("materials", materials, limit["materials"][level]),
            ("texture", largest, limit["texture"])) if value > most]
    missing = len(limit["triangles"]) - len(files)
    if missing > 0:
        problems.append(f"{missing} far version(s) missing")
    print("OVER: " + "; ".join(problems) if problems else "OK")
    return 1 if problems else 0


def measure(path):
    """Triangles, materials in use, and the longest side of every texture."""
    with open(path, "rb") as file:
        data = file.read()
    if data[:4] == b"glTF":
        return _measure_glb(data)
    if data.startswith(b"Kaydara FBX Binary"):
        return _measure_fbx(data)
    raise ValueError("not a .glb or binary .fbx")


def _measure_glb(data):
    json_size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + json_size])
    binary = data[20 + json_size + 8:]
    uses = {}
    for node in doc.get("nodes", []):
        if "mesh" in node:
            uses[node["mesh"]] = uses.get(node["mesh"], 0) + 1
    triangles, materials = 0, set()
    for index, count in uses.items():
        for part in doc["meshes"][index]["primitives"]:
            if part.get("mode", 4) != 4:
                raise ValueError("not a plain triangle list")
            corners = doc["accessors"][part["indices"] if "indices" in part else part["attributes"]["POSITION"]]["count"]
            triangles += corners // 3 * count
            materials.add(part.get("material"))
    textures = []
    for image in doc.get("images", []):
        if "bufferView" not in image:
            raise ValueError("a texture is outside the file")
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        textures.append(max(_image_size(binary[start:start + view["byteLength"]])))
    return triangles, len(materials), textures


def _image_size(image):
    if image.startswith(b"\x89PNG"):
        return struct.unpack_from(">II", image, 16)
    if image.startswith(b"\xff\xd8"):
        at = 2
        while at < len(image):
            marker, size = image[at + 1], struct.unpack_from(">H", image, at + 2)[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return struct.unpack_from(">HH", image, at + 5)
            at += 2 + size
    raise ValueError("a texture is not PNG or JPEG")


def _measure_fbx(data):
    wide = struct.unpack_from("<I", data, 23)[0] >= 7500
    header = "<QQQ" if wide else "<III"
    found = {"triangles": 0, "materials": 0}

    def read(at, inside):
        end, _, properties = struct.unpack_from(header, data, at)
        if end == 0:
            return None
        at += struct.calcsize(header)
        name = data[at + 1:at + 1 + data[at]]
        at += 1 + data[at]
        if name == b"PolygonVertexIndex":
            count, packed, size = struct.unpack_from("<III", data, at + 1)
            raw = data[at + 13:at + 13 + size]
            corners = struct.unpack(f"<{count}i", zlib.decompress(raw) if packed else raw)
            found["triangles"] += count - 2 * sum(corner < 0 for corner in corners)
        elif name == b"Material" and inside == b"Objects":
            found["materials"] += 1
        child = at + properties
        while child is not None and child < end:
            child = read(child, name)
        return end

    at = 27
    while at is not None and at < len(data):
        at = read(at, None)
    return found["triangles"], found["materials"], []


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Props and items from Meshy, put in place of the old low-poly ones (Meshy props issue).

Each old prop (obj_*.fbx) is used in many places at once: inventory items (ITM_*), thrown and placed
prefabs, the weapons in the hand, and the levels. To change all of them without touching each one, the
new model is written INTO the old FBX file, in the old model's frame (same up axis, same long axis with
the same end forward, same size and position) and with the old object name, so every reference keeps
working. New props without an old one (the shotgun shells) get their own file.
Run from the repo root:
    blender -b --factory-startup --python Tools/Blender/props_meshy.py
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
PROPS = os.path.join(ROOT, "Assets", "_Project", "Art", "Models", "Props")
ENV = os.path.join(ROOT, "Assets", "_Project", "Art", "Models", "Environment")
SOURCES = os.path.join(ROOT, "Tools", "Modelos", "Meshy")

# new glb: (old fbx to fit/replace, output fbx, mode, faces)
#   upright: both stand on +Z; fit the height and stand on the old floor.
#   long:    both lie along a horizontal axis; turn the new one so its long axis matches the old one and the
#            chosen end ("low" = where the grip hangs lowest, "heavy" = the end with more mass) points the
#            same way; fit the length.
#   box:     fit the largest dimension (boxes, rolls).
PROPS_LIST = {
    "agua": ("obj_botella_agua", "obj_botella_agua", "upright", 1600),
    "molotov": ("obj_botella_molotov", "obj_botella_molotov", "upright", 1600),
    "copal": ("obj_copal", "obj_copal", "upright", 1600),
    "moneda": ("obj_moneda", "obj_moneda", "upright", 1600),
    "municion": ("obj_caja_balas", "obj_caja_balas", "box", 1600),
    "municion_escopeta": ("obj_caja_balas", "obj_cartuchos", "box", 1600),
    "muneca": ("obj_muneca", "obj_muneca", "upright", 1600),
    "obsidiana": ("obj_obsidiana", "obj_obsidiana", "upright", 1600),
    "sal": ("obj_sal", "obj_sal", "upright", 1600),
    "vela": ("obj_veladora", "obj_veladora", "upright", 1600),
    "venda": ("obj_venda", "obj_venda", "box", 1600),
    "virotes": ("obj_virotes", "obj_virotes", "long:any", 1600),
    "pistola": ("obj_pistola", "obj_pistola", "long:low", 2000),
    "metralleta": ("obj_metralleta", "obj_metralleta", "long:low", 2000),
    "chancla": ("obj_chancla", "obj_chancla", "long:any", 1500),
    "chipote": ("obj_martillo", "obj_martillo", "long:heavy", 1500),
    "cruz": ("obj_cruz", "obj_cruz", "upright", 1500),
    "trajinera": ("env:Xochimilco/env_trajinera", "env:Xochimilco/env_trajinera", "long:any", 1600),
}


# Only these generations came with a stray ring (an artifact around the object); others are left alone,
# because a box or a sack also has thin flat parts near its edge. True = no thin piece belongs to the
# object (the hammer), so every thin loose piece goes; False = careful (the chancla has a thin sole).
CLEAN = {"chancla": False, "chipote": True}


def path_of(name):
    if name.startswith("env:"):
        return os.path.join(ENV, name[4:] + ".fbx")
    return os.path.join(PROPS, name + ".fbx")


def verts(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def box(vs):
    return (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))


def long_axis(lo, hi):
    """The longest horizontal axis (0 = X, 1 = Y)."""
    return 0 if hi.x - lo.x >= hi.y - lo.y else 1


def end_sign(vs, axis, how):
    """+1 or -1: which end of the long axis has the feature (the grip hanging lowest, or more mass)."""
    lo, hi = box(vs)
    mid = (lo[axis] + hi[axis]) / 2
    neg = [v for v in vs if v[axis] < mid]
    pos = [v for v in vs if v[axis] >= mid]
    if how == "low":
        return 1 if min(v.z for v in pos) < min(v.z for v in neg) else -1
    # heavy: the half with the bigger cross-section (spread on the other two axes)
    other = [i for i in range(3) if i != axis]
    spread = lambda s: sum(max(v[i] for v in s) - min(v[i] for v in s) for i in other)
    return 1 if spread(pos) > spread(neg) else -1


def remove_rings(obj, any_thin=False):
    """Some generations come with a thin loose ring around the object (a halo-like artifact). Any loose
    piece that is very thin but spans much of the model is deleted."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    size = max(max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3))
    seen, doomed = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        part, stack = [], [start]
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            part.append(v)
            stack.extend(e.other_vert(v) for e in v.link_edges)
        extent = [max(v.co[i] for v in part) - min(v.co[i] for v in part) for i in range(3)]
        thin = min(range(3), key=lambda i: extent[i])
        a, b = [i for i in range(3) if i != thin]
        if extent[thin] > size * 0.03 or max(extent) < size * 0.3:
            continue
        # A ring is hollow: seen flat, every vertex is far from its center. A flat but filled piece
        # (the sole of the chancla) has vertices near the middle too, so it stays.
        # The center of its box, not the average of its vertices: rings come open (a "C"), and the
        # average of a C falls on the C itself.
        ca = (max(v.co[a] for v in part) + min(v.co[a] for v in part)) / 2
        cb = (max(v.co[b] for v in part) + min(v.co[b] for v in part)) / 2
        dist = [math.hypot(v.co[a] - ca, v.co[b] - cb) for v in part]
        # Or: flat and spanning almost the whole model both ways (a sole is long but narrow).
        spans_all = extent[a] > size * 0.85 and extent[b] > size * 0.85
        # Or: a broken ring comes in loose arcs, all of them far out from the middle of the model.
        mx = [(max(v.co[i] for v in bm.verts) + min(v.co[i] for v in bm.verts)) / 2 for i in range(3)]
        far = sum(math.hypot(v.co[a] - mx[a], v.co[b] - mx[b]) for v in part) / len(part) > size * 0.38
        if any_thin or min(dist) > 0.6 * max(dist) or spans_all or far:
            doomed.extend(part)
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='VERTS')
    if any_thin:
        # A ring welded to the object: a flat band in one plane that sticks out of the object's outline.
        # The outline is drawn on a grid from the vertices that are NOT in that plane; faces whose
        # vertices all lie in the plane and outside the outline are the ring.
        bm.verts.ensure_lookup_table()
        zs = sorted(round(v.co.z / (size * 0.004)) for v in bm.verts)
        plane = max(set(zs), key=zs.count) * size * 0.004
        band = size * 0.012
        cell = size * 0.03
        key = lambda v: (int(v.co.x // cell), int(v.co.y // cell))
        body = {key(v) for v in bm.verts if abs(v.co.z - plane) > band}
        body |= {(x + dx, y + dy) for x, y in body for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        ring = [f for f in bm.faces if all(abs(v.co.z - plane) <= band and key(v) not in body for v in f.verts)]
        if ring:
            bmesh.ops.delete(bm, geom=ring, context='FACES')
            loose = [v for v in bm.verts if not v.link_faces]
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
            doomed.extend(range(len(ring)))
    if doomed:
        bm.to_mesh(obj.data)
        print(f"[props_meshy]   removed {len(doomed)} vertices of loose rings")
    bm.free()


def build(src, old_name, out_name, mode, faces):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path_of(old_name))
    old = next(o for o in bpy.data.objects if o.type == 'MESH')
    object_name, mesh_name = old.name, old.data.name
    ovs = verts(old)
    olo, ohi = box(ovs)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)

    bpy.ops.import_scene.gltf(filepath=os.path.join(SOURCES, src + ".glb"))
    obj = next(o for o in bpy.data.objects if o.type == 'MESH')
    for o in list(bpy.data.objects):
        if o is not obj:
            bpy.data.objects.remove(o)
    obj.parent = None
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if src in CLEAN:
        remove_rings(obj, any_thin=CLEAN[src])
    if len(obj.data.polygons) > faces * 1.1:
        dec = obj.modifiers.new('dec', 'DECIMATE')
        dec.ratio = faces / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier='dec')

    nvs = verts(obj)
    nlo, nhi = box(nvs)
    if mode.startswith("long"):
        how = mode.split(":")[1]
        oa, na = long_axis(olo, ohi), long_axis(nlo, nhi)
        turn = 0.0 if oa == na else math.pi / 2
        rot = Matrix.Rotation(turn, 3, 'Z')
        if how != "any":
            # After the quarter turn the new long axis lies on the old one; flip if the feature points away.
            turned = [rot @ v for v in nvs]
            if end_sign(turned, oa, how) != end_sign(ovs, oa, how):
                rot = Matrix.Rotation(turn + math.pi, 3, 'Z')
        for v in obj.data.vertices:
            v.co = rot @ v.co
        nlo, nhi = box(verts(obj))
        s = (ohi[oa] - olo[oa]) / (nhi[oa] - nlo[oa])
    elif mode == "box":
        s = max(ohi - olo) / max(nhi - nlo)
    else:   # upright
        s = (ohi.z - olo.z) / (nhi.z - nlo.z)

    # Same center on the floor plan, standing on the old floor.
    target = Vector(((olo.x + ohi.x) / 2, (olo.y + ohi.y) / 2, olo.z))
    base = Vector(((nlo.x + nhi.x) / 2 * s, (nlo.y + nhi.y) / 2 * s, nlo.z * s))
    for v in obj.data.vertices:
        v.co = v.co * s + (target - base)
    obj.name = object_name if out_name == old_name else out_name
    obj.data.name = mesh_name if out_name == old_name else out_name
    obj.data.materials[0].name = "M_Meshy_" + src

    bpy.ops.export_scene.fbx(filepath=path_of(out_name), use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", bake_anim=False, path_mode='COPY', embed_textures=True)
    print(f"[props_meshy] {src} -> {out_name}: {len(obj.data.polygons)} faces, scale {s:.3f}")


import sys
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for name, (old, out, mode, faces) in PROPS_LIST.items():
    if ONLY and name not in ONLY:
        continue
    build(name, old, out, mode, faces)

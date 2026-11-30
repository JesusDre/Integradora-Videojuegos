"""Wall torch for the convent: the flames of I3 were floating with nothing holding them.

A wooden handle, an iron cup and a wrap of oily rag at the top. The origin is the top of the rag, where
the flame sits, so in Unity the model goes right under each flame. Run from the repo root:
    blender -b --factory-startup --python Tools/Blender/env_antorcha.py
Outputs Assets/_Project/Art/Models/Environment/Convento/env_antorcha.fbx (the PS1 textures come from the
"Ánimas/Aplicar texturas PS1" menu, by material name).
"""

import os
import sys

sys.path.append(os.path.dirname(__file__))
import lowpoly_props as lp  # noqa: E402

import bpy  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)

wood = lp.make_material("MaderaOscura", "#3A2A1E", roughness=0.85)
iron = lp.make_material("Hierro", "#3C3C3E", roughness=0.6, metallic=0.7)
rag = lp.make_material("Trapo", "#4A3A2A", roughness=0.95)

b = lp.PropBuilder("env_antorcha")
# Handle: thicker at the top, 55 cm long, hanging under the flame.
b.lathe([(-0.58, 0.018), (-0.30, 0.022), (-0.10, 0.026)], wood, segments=8)
# Iron cup holding the rag.
b.lathe([(-0.14, 0.03), (-0.10, 0.045), (-0.06, 0.05)], iron, segments=8)
# Rag wrapped at the top, a bit charred.
b.lathe([(-0.07, 0.042), (-0.03, 0.046), (0.0, 0.03)], rag, segments=8)
obj = b.finish()
if isinstance(obj, tuple):
    obj = obj[0]

out_dir = os.path.join(lp.REPO_ROOT, "Assets", "_Project", "Art", "Models", "Environment", "Convento")
os.makedirs(out_dir, exist_ok=True)
lp.PROPS_DIR = out_dir
lp.export_static(obj, "env_antorcha.fbx")

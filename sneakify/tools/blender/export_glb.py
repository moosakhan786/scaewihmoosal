# Blender: run sneaker_studio.py first, then this file. Writes sneaker.glb next to your .blend
import bpy
from mathutils import Vector
objs = [o for o in bpy.data.collections["01_SNEAKER_V2"].objects if o.name.startswith("Sn_")]
bpy.ops.object.select_all(action='DESELECT')
for o in objs:
    o.hide_set(False); o.hide_render = False; o.select_set(True)
    if o.type == 'MESH':            # same texture scale on every part
        uv = (o.data.uv_layers.active or o.data.uv_layers.new()).data
        for p in o.data.polygons:
            axis = max(range(3), key=lambda i: abs(p.normal[i]))
            a, b = [i for i in range(3) if i != axis]
            for li in p.loop_indices:
                co = o.data.vertices[o.data.loops[li].vertex_index].co
                uv[li].uv = (co[a] / 0.04, co[b] / 0.04)
out = bpy.path.abspath("//sneaker.glb") if bpy.data.filepath else "sneaker.glb"
bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_apply=True, export_yup=True)
print("Saved", out)

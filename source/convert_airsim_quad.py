import bpy, math, json
from mathutils import Matrix
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath='/home/user/as/airsim_quad_assembled.glb')
R=Matrix.Rotation(-math.pi/2,4,'Z')
roots=[o for o in bpy.data.objects if o.parent is None]
for o in roots: o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
props=sorted([o for o in bpy.data.objects if o.name.lower().startswith('prop')], key=lambda o:o.name)
info={}
for o in props:
    w=o.matrix_world.translation
    o['pivot']=[round(w.x,5), round(-w.y,5)]    # glTF x, z
    # glTF frame: left = +X, front = +Z. diagonal pairs share a direction: FL & RR CW(-1), FR & RL CCW(+1)
    left = w.x>0; front = (-w.y)>0
    o['spin'] = -1 if (left==front) else 1
    tag=('F' if front else 'R')+('L' if left else 'R'); o.name='prop_'+tag; info[tag]=o['pivot']
print(info)
bpy.ops.export_scene.gltf(filepath='/home/user/as/airsim_quad.glb', export_format='GLB', export_yup=True, export_extras=True)

"""Procedural DJI Mini 3 (reference UAV of the Digital Shadow study) for the VR lab.
Dimensions from the DJI spec sheet (dji.com/mini-3/specs): unfolded with props 251 x 362 x 72 mm (L x W x H),
folded 148 x 90 x 62 mm, 248 g; propellers 6 x 3 in (152.4 mm), 0.9 g each (DJI Mini 3 propellers).
Motor positions are DERIVED from that envelope: lateral spacing 362 - 152.4 = 209.6 mm, fore-aft 251 - 152.4 = 98.6 mm.
Body width/height, arm shapes and gimbal size are estimates from photos/Unreal model (not measured).
Blender axes: +Y = nose, +X = right, +Z = up. Run: python3 make_dji_mini3.py <out_dir>"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
MM = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*rgb, 1); return m
SHELL = mat('Shell_DarkGrey', (0.10, 0.10, 0.11), 0.45); BODY = mat('Body_Grey', (0.16, 0.16, 0.17), 0.55)
ARM = mat('Arm_Black', (0.04, 0.04, 0.045), 0.6); PROP = mat('Prop_Black', (0.03, 0.03, 0.03), 0.5)
MOTOR = mat('Motor_Metal', (0.25, 0.25, 0.27), 0.35, 0.8); GLASS = mat('Lens_Glass', (0.02, 0.04, 0.08), 0.05, 0.3)
LIGHT = mat('Battery_Grey', (0.22, 0.22, 0.23), 0.5); WHITE = mat('Label_White', (0.85, 0.85, 0.85), 0.5)
def link(o, m): o.data.materials.append(m); return o
def rbox(cx, cy, cz, w, d, h, m, bevel=4.0, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx*MM, cy*MM, cz*MM)); o = bpy.context.active_object
    o.scale = (w*MM, d*MM, h*MM); bpy.ops.object.transform_apply(scale=True)
    if bevel: md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel*MM; md.segments = seg; bpy.ops.object.modifier_apply(modifier='bv')
    return link(o, m)
def cyl(c, r, h, m, n=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r*MM, depth=h*MM, location=tuple(v*MM for v in c), rotation=rot)
    return link(bpy.context.active_object, m)
def beam(p0, p1, w, h, m):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object
    o.scale = (w*MM, L*MM, h*MM); bpy.ops.object.transform_apply(scale=True)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d.normalized())
    o.location = ((p0 + p1) / 2) * MM; md = o.modifiers.new('bv', 'BEVEL'); md.width = 1.5*MM; md.segments = 2
    bpy.ops.object.modifier_apply(modifier='bv'); return link(o, m)
def prop(c, ang, cw):
    """two-blade 6x3 in propeller, tapered blades with a little twist"""
    R = 152.4 / 2; parts = [cyl(c, 4.5, 4, MOTOR)]
    for k in (0, 1):
        bm = bmesh.new(); prof = [(6, 9), (25, 15), (50, 13), (68, 8), (R, 3)]
        top, bot = [], []
        for x, w in prof:
            tw = (-1 if cw else 1) * math.radians(14 - 10 * x / R)
            for s, lst in ((1, top), (-1, bot)):
                dz = s * 0.6 + math.sin(tw) * w / 2 * 0  # thin blade
                lst.append((bm.verts.new((x, -w/2, 0.6*s + math.tan(tw)*(-w/2))), bm.verts.new((x, w/2, 0.6*s + math.tan(tw)*(w/2)))))
        for i in range(len(prof) - 1):
            for lst in (top, bot):
                a, b = lst[i], lst[i+1]; bm.faces.new((a[0], b[0], b[1], a[1]))
        me = bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('blade', me); bpy.context.scene.collection.objects.link(o)
        o.data.transform(Matrix.Scale(MM, 4)); o.rotation_euler = (0, 0, ang + k * math.pi); o.location = Vector(c) * MM
        parts.append(link(o, PROP))
    return parts
# --- fuselage (estimated 140 x 58 x 40 mm) and top shell
rbox(0, 0, 32, 58, 140, 30, BODY, 8)
rbox(0, 4, 49, 54, 126, 8, SHELL, 4)
rbox(0, -48, 49.5, 46, 40, 8, LIGHT, 3)                   # battery top (rear insert)
rbox(0, -49, 54, 12, 10, 0.6, WHITE, 0)                   # label
# nose with gimbal + camera (3-axis gimbal, 1/1.3" sensor)
rbox(0, 66, 30, 40, 16, 26, BODY, 6)
rbox(0, 78, 26, 22, 18, 22, SHELL, 5)
cyl((0, 87.5, 26), 7.0, 3, GLASS, rot=(math.pi/2, 0, 0))
cyl((0, 89.2, 26), 4.0, 1, GLASS, rot=(math.pi/2, 0, 0))
# rear vents/status light area
rbox(0, -71, 30, 40, 3, 12, ARM, 1)
# --- arms and motors: motor centres derived from spec envelope
MX, MY = 209.6 / 2, 98.6 / 2
motors = {'FL': (-MX, MY, 62), 'FR': (MX, MY, 62), 'RL': (-MX, -MY, 46), 'RR': (MX, -MY, 46)}
for k, (x, y, z) in motors.items():
    s = 1 if x > 0 else -1; front = y > 0
    root = (s * 26, 40 if front else -40, 40 if front else 24)
    beam(root, (x - s * 6, y, z - 6), 10, 8 if front else 7, ARM)
    cyl((x, y, z - 3), 8.0, 12, ARM)                       # motor pod
    cyl((x, y, z + 4), 7.0, 4, MOTOR)                      # motor bell
    if front: beam((x, y, z - 8), (x, y + 6, 0.5), 5, 5, ARM)     # front landing leg / antenna
    else: beam((x - s * 2, y, z - 8), (x - s * 4, y - 8, 0.5), 6, 5, ARM)  # rear foot
    cw = k in ('FR', 'RL')
    prop((x, y, z + 7.5), math.radians({'FL': 20, 'FR': 160, 'RL': 120, 'RR': 60}[k]), cw)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.active_object; o.name = 'dji_mini3'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [Vector(c) for c in o.bound_box]; mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
o.data.transform(Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))))
# glTF nose convention of the VR app: +Z forward in glTF = +Y in Blender (export_yup maps Blender -Y -> glTF +Z), so rotate 180 deg
o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
size = [round(v, 4) for v in (mx - mn)]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'dji_mini3.glb'), export_format='GLB', use_selection=True, export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DJI_Mini3_reference.blend'))
print(json.dumps({'size_m_xyz': size, 'faces': len(o.data.polygons), 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons)}))

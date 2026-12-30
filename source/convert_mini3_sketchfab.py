import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath='/home/user/m58/orig.glb')
S = 248.0/284.0   # placeholder, refined below from hub positions
# hubs in raw import space
def ctr(name):
    o=[x for x in bpy.data.objects if x.parent and x.parent.name.startswith(name)][0]
    cs=[o.matrix_world@Vector(c) for c in o.bound_box]; return sum(cs,Vector())/8
hub={'FL':ctr('pCylinder8_6_2_50'),'FR':ctr('pCylinder8_6_110'),'RL':ctr('pCylinder8_1_1_24'),'RR':ctr('pCylinder8_2_1_84')}
diag_raw=(hub['FL']-hub['RR']).xy.length
S=248.0/1000/diag_raw
meshes=[o for o in bpy.data.objects if o.type=='MESH']
PROPSET={o.name for o in meshes if o.parent and o.parent.name.startswith('pCylinder8')}
# apply world transforms into mesh data, unparent
for o in meshes:
    mw=o.matrix_world.copy(); o.parent=None; o.data=o.data.copy(); o.data.transform(mw); o.matrix_world=Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o.type!='MESH': bpy.data.objects.remove(o)
raw_tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
# props: every pCylinder8 part goes to its nearest hub -> 4 separate spinning objects
props={k:[] for k in hub}
body=[]
for o in meshes:
    pn=o.name
    if o.name in PROPSET:
        cs=[v.co for v in o.data.vertices]; c=sum(cs,Vector())/len(cs)
        k=min(hub,key=lambda h:(hub[h].xy-c.xy).length); props[k].append(o)
    else: body.append(o)
bymat={}
for o in body:
    m=o.active_material.name if o.active_material else 'none'; bymat.setdefault(m,[]).append(o)
joined=[]
for m,objs in bymat.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join(); joined.append(bpy.context.active_object)
for k,objs in props.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join(); o=bpy.context.active_object; o['prop']=k; joined.append(o)
# centre: hub centroid in XY, bottom at 0; scale; nose +Y(blender) -> rotate 180 so nose is glTF +Z
hc=sum(hub.values(),Vector())/4
zmin=min((v.co.z) for o in joined for v in o.data.vertices)
T=Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(S,4)@Matrix.Translation(Vector((-hc.x,-hc.y,-zmin)))
for o in joined:
    o.data.transform(T)
    t=sum(len(p.vertices)-2 for p in o.data.polygons)
    if 'prop' in o.keys() and t>3000:
        md=o.modifiers.new('dec','DECIMATE'); md.ratio=0.3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='dec')
    elif t>3000:
        md=o.modifiers.new('dec','DECIMATE'); md.ratio=max(0.12, 3000/t) if t<6000 else 0.20
        bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='dec')
# textures to 1024 max
for im in [i for i in bpy.data.images if i.type=='IMAGE' and i.size[0]>0]:
    if im.size[0]>1024: im.scale(1024, int(im.size[1]*1024/im.size[0]))
    im.pack()
new_tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in joined)
for o in joined:
    if 'prop' in o.keys(): o.name='prop_'+o['prop']; continue
    o.name='dji_mini3_'+o.active_material.name.replace('.','_') if o.active_material else 'dji_mini3'
hubs_new={k:(T@v) for k,v in hub.items()}
for o in joined:
    if 'prop' in o.keys(): h=hubs_new[o['prop']]; o['pivot']=[round(h.x,5),round(-h.y,5)]; o['spin']= 1 if o['prop'] in ('FR','RL') else -1
allv=[v.co for o in joined for v in o.data.vertices]
mn=Vector([min(c[i] for c in allv) for i in range(3)]); mx=Vector([max(c[i] for c in allv) for i in range(3)])
info=dict(scale_from_glb=S, raw_tris=raw_tris, tris=new_tris, objects=len(joined),
  bbox_mm=[round((mx-mn)[i]*1000,1) for i in range(3)],
  hubs_mm={k:[round(v.x*1000,1),round(v.y*1000,1)] for k,v in hubs_new.items()},
  front_mm=round((hubs_new['FL']-hubs_new['FR']).length*1000,1), rear_mm=round((hubs_new['RL']-hubs_new['RR']).length*1000,1),
  long_mm=round(abs(((hubs_new['FL']+hubs_new['FR'])/2-(hubs_new['RL']+hubs_new['RR'])/2).y)*1000,1),
  diag_mm=round((hubs_new['FL']-hubs_new['RR']).xy.length*1000,1))
json.dump(info,open('/home/user/m58/out/mini3_info.json','w'),indent=1); print(info)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath='/home/user/m58/out/dji_mini3_sketchfab.glb', export_format='GLB', use_selection=True, export_yup=True, export_extras=True, export_image_format='JPEG', export_jpeg_quality=85)
bpy.ops.wm.save_as_mainfile(filepath='/home/user/m58/out/DJI_Mini3_Sketchfab_VR.blend', compress=True)

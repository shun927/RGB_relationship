from pathlib import Path
import json,zipfile,xml.etree.ElementTree as E,struct,hashlib,math
import numpy as np
R=Path(__file__).resolve().parents[1];C=R/'Hardware_v2/CAD';P=C/'v64-ender3v3-esun-20261021';P.mkdir(exist_ok=True)
current=C/'reinforced-joints-20261021';assert json.loads((current/'cloud-readback.json').read_text())['version']==64;assert json.loads((current/'export-validation.json').read_text())['status']=='passed';assert json.loads((C/'current/latest.json').read_text())['support_reduction_rejected_by_user']
source=C/'v63-ender3v3-esun-20261021/RGB_v63_ALL_7_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf'
paths={'2':current/'FRAME_UPPER_USB_ACCESS.stl'}
with zipfile.ZipFile(source)as z:files={n:z.read(n)for n in z.namelist()}
original_settings=json.loads(files['Metadata/project_settings.config']);assert original_settings['printer_model']=='Creality Ender-3 V3';assert original_settings['support_interface_top_layers']=='3'and original_settings['support_interface_spacing']=='0.25'
for k,v in {'tree_support_top_rate':'30%','tree_support_branch_distance_organic':'1','tree_support_branch_diameter_angle':'5','support_type':'tree(auto)','enable_support':'1'}.items():assert original_settings[k]==v,(k,original_settings[k])
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06';E.register_namespace('',NS);E.register_namespace('p',PN)
def tag(n):return'{'+NS+'}'+n
mo=E.fromstring(files['3D/3dmodel.model']);mt=E.fromstring(files['Metadata/model_settings.config']);objects={x.get('id'):x for x in mo.find(tag('resources'))};items={x.get('objectid'):x for x in mo.find(tag('build'))};configs={x.get('id'):x for x in mt.findall('object')};replacements=[]
def read_stl(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,80)[0];dt=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('a','<u2')]);assert len(raw)==84+50*n;return np.frombuffer(raw,dtype=dt,offset=84)['v'].astype(float)
def manifold(tri):
 edges=np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1);_,counts=np.unique(edges,axis=0,return_counts=True);assert np.all(counts==2),np.unique(counts,return_counts=True)
for oid,path in paths.items():
 a=read_stl(path);angle=math.pi/4;rot=np.array([[math.cos(angle),-math.sin(angle),0],[math.sin(angle),math.cos(angle),0],[0,0,1]])if oid!='6'else np.eye(3)
 if oid=='4':rot=np.diag([1,-1,-1])@rot
 a=a@rot.T;lo=a.min(axis=(0,1));hi=a.max(axis=(0,1));size=hi-lo;a-=(lo+hi)/2;vertices,ids=np.unique(a.reshape(-1,3).round(7),axis=0,return_inverse=True);tri=ids.reshape(-1,3);manifold(tri)
 component=objects[oid].find(tag('components')).find(tag('component'));mp=component.get('{'+PN+'}path').lstrip('/');sub=E.fromstring(files[mp]);mesh=sub.find('.//'+tag('mesh'));mesh.clear();vs=E.SubElement(mesh,tag('vertices'));ts=E.SubElement(mesh,tag('triangles'))
 for pt in vertices:E.SubElement(vs,tag('vertex'),dict(zip('xyz',(f'{v:.7f}'for v in pt))))
 for t in tri:E.SubElement(ts,tag('triangle'),dict(zip(('v1','v2','v3'),map(str,t))))
 files[mp]=E.tostring(sub,encoding='utf-8',xml_declaration=True);tr=items[oid].get('transform').split();tr[11]=str(size[2]/2);items[oid].set('transform',' '.join(tr))
 for x in mt.find('assemble'):
  if x.get('object_id')==oid:
   tr=x.get('transform').split();tr[11]=str(size[2]/2);x.set('transform',' '.join(tr))
 for md in configs[oid].findall('part/metadata'):
  if md.get('key')=='source_file':md.set('value',path.name)
  if md.get('key')=='source_offset_z':md.set('value',str(size[2]/2))
 replacements.append({'object_id':oid,'source':str(path.relative_to(C)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'triangles':len(tri),'oriented_size_mm':size.tolist()})
for md in mo.findall(tag('metadata')):
 if md.get('name')in('CreationDate','ModificationDate'):md.text='2026-10-21'
 if md.get('name')=='Title':md.text='RGB v64 ALL 7 - Ender3V3 eSUN PLA Basic - standard supports'
settings=original_settings.copy();settings['print_settings_id']='RGB v64 0.16mm PLA Basic - standard supports';files['Metadata/project_settings.config']=json.dumps(settings,ensure_ascii=False,indent=2).encode();files['3D/3dmodel.model']=E.tostring(mo,encoding='utf-8',xml_declaration=True);files['Metadata/model_settings.config']=E.tostring(mt,encoding='utf-8',xml_declaration=True)
removed=[]
for n in list(files):
 if n.endswith('.gcode')or n=='Metadata/slice_info.config'or(n.startswith(('Metadata/plate_','Metadata/top_','Metadata/pick_'))and n.endswith('.png')):removed.append(n);del files[n]
output=P/'RGB_v64_ALL_7_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf'
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED)as z:
 for n,data in files.items():z.writestr(n,data)
with zipfile.ZipFile(output)as z:assert z.testzip()is None
# Resolve all nested 3MF transforms and inspect world-space bed placement for all seven objects.
def matrix(s):
 a=list(map(float,s.split()))if s else[1,0,0,0,1,0,0,0,1,0,0,0];m=np.eye(4);m[:3,:3]=np.array(a[:9]).reshape(3,3).T;m[:3,3]=a[9:];return m
def mesh_vertices(path,oid,transform):
 root=E.fromstring(files[path]);obj=next(x for x in root.find(tag('resources'))if x.get('id')==oid);mesh=obj.find(tag('mesh'))
 if mesh is not None:
  v=np.array([[float(p.get(k))for k in('x','y','z')]for p in mesh.find(tag('vertices'))]);return v@transform[:3,:3].T+transform[:3,3]
 verts=[]
 for c in obj.find(tag('components')):verts.append(mesh_vertices(c.get('{'+PN+'}path',path).lstrip('/'),c.get('objectid'),transform@matrix(c.get('transform'))))
 return np.concatenate(verts)
rows=[]
for item in mo.find(tag('build')):
 oid=item.get('objectid');v=mesh_vertices('3D/3dmodel.model',oid,matrix(item.get('transform')));lo=v.min(axis=0);hi=v.max(axis=0);assert min(lo[:2])>=3 and max(hi[:2])<=217,(oid,lo,hi);assert abs(lo[2])<.001,(oid,lo);rows.append({'id':oid,'name':configs[oid].find("metadata[@key='name']").get('value'),'bounds_mm':[lo.tolist(),hi.tolist()]})
assert len(rows)==7;gaps=[]
for i,a in enumerate(rows):
 for b in rows[i+1:]:
  sep=[max(a['bounds_mm'][0][k]-b['bounds_mm'][1][k],b['bounds_mm'][0][k]-a['bounds_mm'][1][k],0)for k in(0,1)];gap=math.hypot(*sep);assert gap>=6,(a['id'],b['id'],gap);gaps.append({'ids':[a['id'],b['id']],'AABB_gap_mm':gap})
for k in original_settings:
 if k!='print_settings_id':assert settings[k]==original_settings[k]
report={'status':'passed','CAD_version':64,'case_source_version':63,'source_3mf':str(source.relative_to(C)),'output':str(output.relative_to(C)),'objects':rows,'pairwise_gaps':gaps,'mesh_replacements':replacements,'effective_settings_unchanged':True,'changed_settings_keys':['print_settings_id (label only)'],'support_reduction_applied':False,'old_gcode_previews_removed':removed,'slicer_run':False,'support_footprints_not_yet_sliced':True,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest()}
(P/'3mf-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({'status':'passed','path':str(output),'parts':len(rows),'minimum_AABB_gap_mm':min(x['AABB_gap_mm']for x in gaps),'support_reduction_applied':False}))

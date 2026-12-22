from pathlib import Path
from math import pi,sin,cos,hypot,atan2,ceil
import argparse, zipfile, re, json, hashlib, csv
import numpy as np
import trimesh
from shapely.geometry import Polygon
from scipy.spatial import cKDTree

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description='Check Bambu Studio reslices in proof-<3mf stem> subfolders')
p.add_argument('folder',type=Path)
args=p.parse_args()
def outline(layer):
    # Sample the actual third-layer extrusion paths, including fitted arcs.
    x=y=None
    pts=[]
    for s in layer.splitlines():
        if not s.startswith(('G1 ','G2 ','G3 ')): continue
        v={k:float(q) for k,q in re.findall(r'([XYEIJ])(-?[.0-9]+)',s.partition(';')[0])}
        u,w=v.get('X',x),v.get('Y',y)
        if x is not None and y is not None and ('X' in v or 'Y' in v) and v.get('E',0)>0:
            if s.startswith('G1 '):
                n=max(1,ceil(hypot(x-u,y-w)/.08))
                pts.extend((x+(u-x)*i/n,y+(w-y)*i/n) for i in range(n+1))
            else:
                a,b=x+v.get('I',0),y+v.get('J',0)
                r=hypot(x-a,y-b)
                t=atan2(y-b,x-a)
                sign=1 if s.startswith('G3') else -1
                turn=(sign*(atan2(w-b,u-a)-t))%(2*pi)
                n=max(1,ceil(turn*r/.08))
                pts.extend((a+r*cos(t+i*turn*sign/n),b+r*sin(t+i*turn*sign/n)) for i in range(n+1))
        x,y=u,w
    return np.array(pts)

rows=[]
for idx,project in enumerate(sorted((root/'Bambu').glob('*.3mf'))):
    d=args.folder/('proof-'+project.stem)
    summary=json.loads((d/'result.json').read_text())
    assert summary['return_code']==0 and len(summary['sliced_plates'])==1
    assert not summary['sliced_plates'][0]['warning_message']
    with zipfile.ZipFile(project) as z:
        assert z.testzip() is None and not any(s.endswith('.gcode') for s in z.namelist())
        xf=list(map(float,re.search(r'<item [^>]+?transform="([^"]+)"',z.read('3D/3dmodel.model').decode())[1].split()))
    text=(d/'plate_1.gcode').read_text(encoding='utf8')
    for field in ['printer_model = Bambu Lab A1','nozzle_diameter = 0.4','filament_type = PETG','wall_loops = 4','sparse_infill_density = 40%','sparse_infill_pattern = gyroid','enable_support = 0','curr_bed_type = Textured PEI Plate','layer_height = 0.2']:
        assert '; '+field+'\n' in text,field
    layers=text.split('; CHANGE_LAYER\n')[1:]
    model=trimesh.load(root/'print'/(project.stem+'.stl'))
    assert len(layers)==round(model.extents[2]/.2)
    for j,l in enumerate(layers):
        assert abs(float(re.search(r'Z_HEIGHT: ([.0-9]+)',l)[1])-(j+1)*.2)<.002
        assert re.search(r'G[123] [XY][^;\n]+ E[.0-9]+',l)
    paths=outline(layers[2])
    if project.stem=='05J-Ring':
        # Every layer, query one complete circumferential path near the inner edge.
        th=np.arange(1440)*2*pi/1440
        unit=np.array([np.cos(th),np.sin(th)]).T
        worst=0
        for j,layer in enumerate(layers):
            z=(j+.5)*.2
            rad=74+.7*max(0,min(1,z-2,12-z))
            track=outline(layer)
            kd=cKDTree(track)
            delta=kd.query(unit*(rad+.21)+xf[9:11])[0]
            worst=max(worst,max(delta))
        print('Worst inner perimeter sample distance',round(worst,3),'mm')
        assert worst<.45
        # Sample four-track coverage at mid-height away from mounting ears
        center=np.array(xf[9:11])
        pp=(outline(layers[34])-center)@np.array([[xf[0],xf[3]],[xf[1],xf[4]]])
        radii=np.linalg.norm(pp,axis=1)
        for deg in range(0,360,10):
            if any(abs(deg-a)<10 for a in (45,165,285)):continue
            ray=unit[deg*4]
            q=np.sort(radii[(pp@ray>70)&(abs(pp@np.array([-ray[1],ray[0]]))<.14)])
            peaks=[q[0]]
            for rad in q:
                if rad-peaks[-1]>.22: peaks.append(rad)
            assert len(peaks)>=4 and max(np.diff(peaks))<.57,(deg,peaks)
        print('Mid-wall radial samples have four or more tracks')
    assert np.min(paths)>.3 and np.max(paths)<255.7
    tree=cKDTree(paths)
    margins=[]
    for loop in model.section([0,0,1],[0,0,.53]).discrete:
        poly=Polygon(loop[:,:2])
        if 4*pi*poly.area/poly.length**2<.996: continue
        x,y=poly.centroid.coords[0]
        pt=[x*xf[0]+y*xf[3]+xf[9], x*xf[1]+y*xf[4]+xf[10]]
        margins.append(tree.query(pt)[0]-(poly.area/pi)**.5)
    assert len(margins)==[22,4,4,2,2,4,2,2,6,14][idx]
    assert min(margins)>.15 and max(margins)<.26, margins
    print(project.stem,len(layers),len(margins),round(min(margins),3),round(max(margins),3))
    grams=float(re.search(r'total filament weight .*? : ([.0-9]+)',text)[1])
    sec=round(summary['sliced_plates'][0]['total_predication'])
    rows.append([project.stem,[0,1,1,1,1,4,1,1,1,0][idx],len(layers),grams,sec,len(margins),round(min(margins),3),hashlib.sha256(project.read_bytes()).hexdigest()])
assert len(rows)==10
with open(root/'Slice-results.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['Project','Copies on aircraft','Layers','Slicer grams per plate','Seconds per plate','Round openings sampled on layer 3','Minimum centerline offset from nominal edge mm','3MF SHA256'])
    w.writerows(rows)
print('Aircraft plates',sum(r[1]*r[3] for r in rows),sum(r[1]*r[4] for r in rows))


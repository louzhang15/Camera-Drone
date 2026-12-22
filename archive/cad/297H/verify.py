"""Run from any directory with numpy, shapely and trimesh. Coordinates in mm."""
from pathlib import Path
import json
import numpy as np
from shapely.geometry import Polygon, Point, box
import trimesh
root = Path(__file__).resolve().parent
def cut(name,axis,level):
    mesh = trimesh.load(next((root/'print').glob(name+'*.stl')))
    assert mesh.is_volume and mesh.body_count==1 and abs(mesh.bounds[0,2])<.001
    section=mesh.section(np.eye(3)[axis],np.eye(3)[axis]*level)
    return [Polygon(np.delete(p,axis,axis=1)) for p in section.discrete]
def clearance(loops, x, y, r):
    center=Point(x,y)
    hole=min((p for p in loops if p.contains(center)),key=lambda p:p.area)
    assert hole.area < 9 and hole.exterior.distance(center) >= r-.02,(x,y,hole.area)
for sign,stem,mid in [(-1,'04H',-20),(1,'08H',21)]:
    slots=cut(stem,2,.7)
    for x,z in [(9*sign,44.5),(15*sign,47.5)]:
        clearance(slots,mid-x,z-63,1.35)
        for depth in (3.1,4.5,5.9):
            clearance(cut('03H',1,depth),x,z-37,1.15)
    if sign==1:
        for x in (11.84,32.16):
            for z in (65.15,77.85):
                clearance(slots,mid-x,z-63,1.35)
    else:
        for x in (-30,-14):
            for z in (60.3,82.7):
                assert any(p.area<10 and p.contains(box(mid-x-1.25,z-63-.55,mid-x+1.25,z-63+.55)) for p in slots)
print('Four mounting axes, four thermal bores and four tie paths verified')

# Conservative bounding boxes from SolidCraft. The cable flexes clear before the
# sled moves. No flex prediction. Touching contact faces are allowed.
def load(mode):
    return {k:np.array(v) for k,v in json.loads((root/(mode+'.json')).read_text()).items()}
def sweep(bounds,delta,obstacles,ignore):
    moved=bounds+delta
    lo=np.minimum(bounds[0],moved[0])
    hi=np.maximum(bounds[1],moved[1])
    hits=[k for k,(a,b) in obstacles.items() if k not in ignore and
          np.all(np.minimum(hi,b)-np.maximum(lo,a)>.001)]
    assert not hits,hits
dual=load('dual')
light=load('light')
for part in ('RGB sled','Sense PCB','Sense mezzanine','Color barrel','Foot','UFL and coax','USB C service','Power riser'):
    assert np.allclose(dual[part],light[part])
assert 'Thermal PCB' not in light and 'IR sled' not in light
for mode in [light,dual]:
    sweep(mode['USB C service'],[-25,0,0],mode,{'USB C service'})
    for x in (-14,-30):
        for z in (60.3,82.7):
            sweep(np.array([[x-1.25,55,z-.55],[x+1.25,56,z+.55]]),[0,17,0],mode,{'RGB sled'})
        sweep(np.array([[x-1.25,72.5,60.3],[x+1.25,73.6,82.7]]),[0,0,0],mode,set())
sweep(dual['QT plug'],[-6,0,0],dual,{'QT plug','QT bend','QT bundle'})
# Park the lead, take off both M2 base fasteners, pull the intact module forward.
moving=[k for k in dual if k.startswith(('IR ','LWIR ')) or k in
        ('Thermal PCB','QT inner socket','QT outer socket')]
# A single enclosing box fills the empty space in the L-shaped bracket.
# Verify that every triangle lies inside the base or upright, then split.
tri=trimesh.load(root/'print'/'03H-Bracket.stl').triangles + [0,53,37]
foot=light.pop('Foot')
assert np.allclose(tri.min(axis=(0,1)),foot[0]) and np.allclose(tri.max(axis=(0,1)),foot[1])
assert np.all((tri[:,:,2].max(axis=1)<=40.001)|(tri[:,:,1].max(axis=1)<=59.001))
light['Foot base']=np.array([foot[0],[33,63.5,40]])
light['Foot wall']=np.array([foot[0],[33,59,58]])
for key in moving:
    if key not in ('IR sled stud','IR sled head','IR sled nut'):
        sweep(dual[key],[0,40,0],light,set())
print('USB 25 mm, QT 6 mm, front straps and IR removal 40 mm clear on nominal envelopes')

assert np.all((tri[:,:,2].max(axis=1)<=40.001)|(tri[:,:,1].min(axis=1)>=55.999))
dual.pop('Foot')
dual['Foot base']=light['Foot base']
dual['Foot wall']=np.array([[-33,56,40],[33,59,58]])
# Straight tool approaches to the two fasteners changed during a swap.
for x,z in ((9,44.5),(15,47.5)):
    tool=np.array([[x-3,39,z-3],[x+3,56,z+3]])
    sweep(tool,[0,0,0],dual,{'IR sled stud','IR sled nut'} if x==9 else {'shank15','back15'})
    front=np.array([[x-3,62.41,z-3],[x+3,92,z+3]])
    sweep(front,[0,0,0],dual,set())
for mode in [light,dual]:
    for x in (-30,-14):
        sweep(np.array([[x-1.25,57.8,60.3],[x+1.25,58.9,82.7]]),[0,0,0],mode,set())
print("Rear strap and two 6 mm tool approaches clear")


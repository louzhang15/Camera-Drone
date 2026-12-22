"""Independent checks of EMBER F exports. Requires numpy, trimesh, shapely."""
from pathlib import Path
import re
import math
import zipfile
import trimesh
import numpy as np
from shapely.geometry import Polygon

root = Path(__file__).resolve().parent
# SolidCraft AP242 export, coordinates in mm. Check nominal bores in the exported file.
def check_frame(file, square):
    entities = dict(re.findall(r"^#(\d+)=(.*);$", file.read_text().split("DATA;")[1], re.M))
    holes = set()
    for line in entities.values():
        m = re.fullmatch(r"CYLINDRICAL_SURFACE\('',#(\d+),([\d.]+)\)", line)
        if not m:
            continue
        point = entities[re.search(r"#(\d+)",entities[m[1]])[1]]
        x,y,z = map(float,point.split("',(")[1].split(")")[0].split(","))
        holes.add((round(x,4),round(y,4),round(float(m[2]),3)))
    assert len(holes)==40, len(holes)
    offsets = [(6,6),(-6,6),(6,-6),(-6,-6)] if square else [(6,0),(0,6),(-6,0),(0,-6)]
    for i in [-1,1]:
        for j in [-1,1]:
            assert (i*28,j*51,1.7) in holes
            assert (i*15.25,j*15.25,1.65) in holes
            x,y = i*105,j*105
            assert (x,y,2.6) in holes
            for u,v in offsets:
                assert (x+u,y+v,1.15) in holes
            for angle in (45,165,285):
                a=math.radians(angle)
                assert (round(x+i*79.5*math.cos(a),4),round(y+j*79.5*math.sin(a),4),1.7) in holes
    print(file.name, len(holes), 'distinct bores verified')

check_frame(root/'Frame-12PCD-HOLD.step', False)
check_frame(root/'alternate-square/HullF-square.step', True)
expected = [20326.26,34596.19,28849.9,7374.31,1867.5,19226.8,5038.2]
total=0
with zipfile.ZipFile(root/'A1-Rev-F-fit-only.zip') as z:
    files=sorted((root/'print').glob('*.stl'))
    assert len(z.namelist())==len(files)==len(expected)
    for i,file in enumerate(files):
        assert z.read(file.name)==file.read_bytes()
        m=trimesh.load(file)
        assert m.is_volume and m.body_count==1 and m.extents.max()<256
        assert abs(m.bounds[0,2])<.001 and abs(m.volume/expected[i]-1)<.006
        grams=m.volume*.00128
        count=0 if i==0 else 4 if i==5 else 1
        total+=count*grams
        print(file.name, np.round(m.extents,2),round(grams,2),'g per print')
        if i in (0,5):
            paths=m.section([0,0,1],[0,0,1.13]).discrete
            rings=[Polygon(p[:,:2]) for p in paths]
            assert len(rings)==(23 if i==0 else 5)
            if i==5:
                opening=sorted(rings,key=lambda r:r.area)[-2]
                radius=opening.exterior.distance(opening.centroid)
                print('Mesh radial clearance at 129.4 mm prop OD:',round(radius-64.7,3),'mm')
                assert radius-64.7>9.2
print('Estimated PETG aboard at 1.28 g/cm3 solid:', round(total,1),'g')

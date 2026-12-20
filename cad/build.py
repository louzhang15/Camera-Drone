"""Run with Python 3.10+, Shapely 2.1 (GEOS >=3.10), trimesh 4+ and numpy."""
from pathlib import Path
import numpy as np
import trimesh
from shapely import constrained_delaunay_triangles, union_all
from shapely.geometry import box, Polygon, LineString

# Millimeters. Board long edges horizontal, XIAO USB-C on the right.
CAM = (25.7, 17.7)
MCU = (21., 17.8)
GAP = 9.
THICK = 1.4
SLOT = (4.2, 2.2)
CLEARANCE = 1.
# Single-stroke stencil. B and R have open counters so no islands fall out.
STROKES = [
    [(3,4),(0,4),(0,0),(3,0)], [(0,2),(2,2)],
    [(5,0),(5,4),(6.6,2),(8.2,4),(8.2,0)],
    [(10.2,0),(10.2,4)], [(11.9,4),(13,4),(13.6,3.5),(13.6,2.6),(13,2),
                           (13.6,1.4),(13.6,.5),(13,0),(11.9,0)], [(10.2,2),(13,2)],
    [(18.6,4),(15.6,4),(15.6,0),(18.6,0)], [(15.6,2),(17.6,2)],
    [(20.6,0),(20.6,4)], [(22.3,4),(23.2,4),(23.9,3.3),(23.9,2.6),(23.2,2),(20.6,2)],
    [(22,2),(24,0)]
]


def rect(x,y,w,h):
    return box(x-w/2,y-h/2,x+w/2,y+h/2)


def profile():
    w = CAM[0] + MCU[0] + GAP + 4
    h = max(CAM[1], MCU[1])/2 + CLEARANCE + SLOT[1] + 2
    cx = w/2
    outline = box(3,-h+3,w-3,h-3).buffer(3,quad_segs=8)
    tab = Polygon([(cx-20,-h+1),(cx-14,-h-8),(cx+14,-h-8),(cx+20,-h+1)])
    outer = outline.union(tab)
    cuts = [LineString([(x+cx-12,y-h-6) for x,y in p]).buffer(.45,quad_segs=4) for p in STROKES]
    for x,(bw,bh) in [(2+CAM[0]/2,CAM),(w-2-MCU[0]/2,MCU)]:
        footprint = rect(x,0,bw,bh)
        assert outer.contains(footprint)
        cuts.append(rect(x,0,bw-10,bh-8).buffer(1))
        for sx in (-1,1):
            for sy in (-1,1):
                slot = rect(x+sx*(bw/2-4),sy*(bh/2+CLEARANCE+SLOT[1]/2),*SLOT)
                assert footprint.distance(slot) >= CLEARANCE-1e-6
                assert outer.contains(slot.buffer(1.4))
                cuts.append(slot)
    cuts.append(rect(2+CAM[0]+GAP/2,0,GAP-6,2*h-9).buffer(1))
    p = outer.difference(union_all(cuts))
    assert p.is_valid and p.geom_type == 'Polygon'
    assert p.buffer(-.34).geom_type == 'Polygon', 'Narrow bridge'
    return p


def build():
    p = profile()
    triangles = constrained_delaunay_triangles(p).geoms
    vertices, ids = np.unique(np.array([t.exterior.coords[:3] for t in triangles]).reshape(-1,2),
                              axis=0,return_inverse=True)
    mesh = trimesh.creation.extrude_triangulation(vertices,ids.reshape(-1,3),THICK)
    mesh.apply_translation(-mesh.bounds[0])
    out = Path(__file__).with_name('EMBER.stl')
    mesh.export(out)
    checked = trimesh.load_mesh(out)
    assert checked.is_volume and checked.body_count == 1
    assert np.isclose(checked.volume,p.area*THICK)
    print('mm:',checked.extents,'mm3:',checked.volume,'PLA grams at 1.24 g/cm3:',checked.volume*.00124)


if __name__ == '__main__':
    build()

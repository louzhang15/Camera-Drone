"""Nominal CAD clearances and sensitivity, never a thread depth or strength rating."""
from pathlib import Path
from math import hypot,pi
import json,csv
root=Path(__file__).parent
for mode in ['light','dual']:
    b=json.loads((root/(mode+'.json')).read_text())
    for i,(x,y) in enumerate([(105,105),(-105,105),(-105,-105),(105,-105)]):
        for u,v in ((6,0),(0,6),(-6,0),(0,-6)):
            q=b[f'Base {i} {u} {v} M2x6']
            assert q==[[x+u-1,y+v-1,0],[x+u+1,y+v+1,6]],q
            assert 6-1.95>2.6 and abs(6-1.15-2.6-2.25)<1e-8
        for sign in [-1,1]:
            q=b[f'Hub {i} {sign} M2x7.5']
            assert q==[[x+sign*2.5-1,y-1,16.7],[x+sign*2.5+1,y+1,24.2]]
        assert b[f'Shaft end {i}'][1][2]==23.2
        assert abs(b[f'Display rotor {i}'][1][2]-23.2-1)<.001
    assert b['5V insulated pair']==[[16,-45,29],[21,30.5,33]]
    assert b['Autopilot'][1][2]+1<=29 and b['Capacitor allowance'][1][0]+2<=16
print('Both configurations: 16 base and 8 hub screw envelopes each, 5V routing gap check')
# Compute ideal area and second moment of a radial cross-section between bosses.
def cross(waist,flange):
    area=first=second=0.
    for j in range(14000):
        z=min(j+.5,13999.5-j)*.001
        a=-2.5+waist*max(0,min(1,z-2))
        b=flange*max(0,min(1,(2-z)/1.4))
        area+=(b-a)*.001
        first+=(b*b-a*a)*.0005
        second+=(b**3-a**3)/3000
    centroid=first/area
    inertia=second-area*centroid**2
    modulus=inertia/max(centroid+2.5,flange-centroid)
    return area,inertia,modulus
g=cross(0,0)
i=cross(.7,0)
j=cross(.7,1.25)
print('Area (mm2), second moment (mm4), smaller section modulus (mm3)',g,i,j)
print('J/I stiffness proxy',j[1]/i[1],'J/I section modulus',j[2]/i[2])
assert j[1]>g[1] and j[2]>i[2] and j[0]<g[0]

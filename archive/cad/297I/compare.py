"""Independent section and balance regression. Standard library only."""
from pathlib import Path
from csv import DictReader
from math import hypot
root=Path(__file__).resolve().parent
def records(rel):
    with (root/rel).open(encoding='utf-8-sig') as f:
        return list(DictReader(f))
def cases(folder):
    return {(r['mode'],r['case']):r for r in records(folder+'/balance/results.csv')}
old=cases('../297H')
new=cases('.')
for key,r in new.items():
    cg=lambda d:hypot(float(d['x_mm']),float(d['y_mm']))
    print(*key,round(cg(old[key]),2),'to',round(cg(r),2),'mm from centre')
    assert cg(r)<cg(old[key])
    if key[1]=='estimate':
        assert abs(float(old[key]['g'])-float(r['g'])-13.52)<.01 and cg(r)<.6
    assert float(r['2x_required_gf'])<float(old[key]['2x_required_gf'])
def section(depth):
    # Radial section far from the screw bosses, integrate parallel to Z.
    dz=.001
    widths=[2.5-depth*max(0,min(1,z-2,12-z)) for z in ((i+.5)*dz for i in range(14000))]
    area=sum(widths)*dz
    cx=sum(w*w/2 for w in widths)*dz/area
    second=sum(w**3/12+w*(w/2-cx)**2 for w in widths)*dz
    return area,second
a,i=section(.70)
a0,i0=section(0)
assert abs(i0-14*2.5**3/12)<1e-6
print('Area mm2, I mm4, ideal in-plane EI ratio',a,i,i/i0)
assert .63<i/i0<.64

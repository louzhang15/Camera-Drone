"""EMBER J. Python 3, standard library. Edit masses.csv for actual parts."""
import csv, math
from pathlib import Path
root=Path(__file__).resolve().parent
arm=105.0
signs=[(-1,1),(1,1),(-1,-1),(1,-1)] # front left/right, rear left/right
def solve(m,x,y):
    # Four equal rotors, diagonally opposed matching spin, equal torque/thrust.
    return [m/4*(1+(a*x+b*y)/arm) for a,b in signs]
def check(m,x,y,f):
    near=lambda a,b:math.isclose(a,b,abs_tol=1e-7)
    assert min(f)>0 and near(sum(f),m)
    assert near(sum(a*t*arm for (a,b),t in zip(signs,f)),m*x)
    assert near(sum(b*t*arm for (a,b),t in zip(signs,f)),m*y)
    assert near(f[0]+f[3],f[1]+f[2])
def analyze():
    rows=list(csv.reader((root/'masses.csv').read_text(encoding='utf-8-sig').splitlines()))[1:]
    assert len(set(r[0] for r in rows))==len(rows)
    assert solve(800,0,0)==[200]*4
    with (root/'results.csv').open('w',newline='') as out:
        w=csv.writer(out)
        w.writerow('mode,case,g,x_mm,y_mm,z_mm,FL_gf,FR_gf,RL_gf,RR_gf,2x_required_gf,16V_peak_ratio,25pct_loss_ratio,35pct_loss_ratio'.split(','))
        for mode in ['light','dual']:
            items=[r for r in rows if r[7] in ('both',mode)]
            assert all(0<float(r[2])<=float(r[1])<=float(r[3]) for r in items)
            for case,index in [('low',2),('estimate',1),('high',3)]:
                m=sum(float(r[index]) for r in items)
                x,y,z=[sum(float(r[index])*float(r[j]) for r in items)/m for j in [4,5,6]]
                f=solve(m,x,y)
                check(m,x,y,f)
                # Independent sum of each mass's contribution to each motor
                for j in range(4):
                    independent=sum(solve(float(r[index]),float(r[4]),float(r[5]))[j] for r in items)
                    assert abs(independent-f[j])<1e-6
                peak=max(f)
                w.writerow([mode,case]+[round(a,3) for a in [m,x,y,z,*f,2*peak,670/peak,502.5/peak,435.5/peak]])
                if case=='estimate':
                    body=next(float(r[1]) for r in items if r[0]=='Pack body')
                    print(mode,'additional ideal pack shift mm',round(-y*m/body,2),'CG after extra 3.25 mm',round(y+3.25*body/m,2))
            # For fixed positions choose mass endpoint increasing each corner load.
            worst=max(sum(max(solve(float(r[k]),float(r[4]),float(r[5]))[j] for k in (2,3)) for r in items) for j in range(4))
            print(mode,'independent mass endpoint max 2x gf',round(2*worst,2))
if __name__=='__main__':
    analyze()

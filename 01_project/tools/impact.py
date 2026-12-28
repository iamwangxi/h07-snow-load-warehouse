"""Estimate closeness of moving boxes using the separating axis test at stored frames."""
import json
from math import sqrt, degrees, asin
from pathlib import Path

def dot(a,b):
    return sum(i*j for i,j in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def axes(p):
    w,x,y,z=p[3:]
    return ((1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)),
            (2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x)),
            (2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)))

def gap(p,q,size_p,size_q):
    u,v=axes(p),axes(q)
    delta=[q[i]-p[i] for i in range(3)]
    candidates=list(u+v)+[cross(a,b) for a in u for b in v]
    def radius(a,dirs,sizes):
        return sum(abs(dot(a,d))*s/2 for d,s in zip(dirs,sizes))
    return max((abs(dot(a,delta))-radius(a,u,size_p)-radius(a,v,size_q))/sqrt(dot(a,a))
               for a in candidates if dot(a,a)>1e-10)

def analyze(data):
    poses=data['motion']
    dims=data['sizes']
    for i in range(5):
        def closest(frame,a,b):
            return gap(poses[frame-1][a],poses[frame-1][b],dims[a],dims[b])
        snow=next((f for f in range(1,97) if min(closest(f,i,j) for j in range(10+i*3,13+i*3))<=.015),None)
        hit=next((f for f in range(1,97) if closest(f,i,5+i)<=.015),None)
        loft=next((f for f in range(1,97) if poses[0][5+i][2]-poses[f-1][5+i][2]>.001),None)
        tilt=None if not hit else round(degrees(asin(axes(poses[hit-1][i])[0][2])),2)
        print('bay %02d: snow/roof_near=%s roof/loft_near=%s tilt_deg=%s loft_drop_1mm=%s'%(i,snow,hit,tilt,loft))
        if i<4:
            assert snow and hit and loft and snow<hit and abs(hit-loft)<=1 and tilt>0
        else:
            assert not hit and not loft

if __name__=='__main__':
    analyze(json.loads((Path(__file__).resolve().parents[2]/'03_cache/main.json').read_text()))

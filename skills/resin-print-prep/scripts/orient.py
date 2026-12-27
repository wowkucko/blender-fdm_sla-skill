"""Scores print directions.   -- part.stl [--lean 0 60 5] [--turn -180 180 15]   uses part.vis.npz when present.
A shortlist, not a verdict: look at the best few and compare them with check.py and support.py."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *
P,o=args();v,f=load(P[0]);A=v[f];n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);ar=np.linalg.norm(n,axis=1)/2;tot=ar.sum();q=os.path.splitext(P[0])[0]+'.vis.npz'
if os.path.exists(q):z=np.load(q);n,vis,p,w=z['n'],np.where(z['cov'],0,z['vis']),z['p'],tot/len(z['p'])
else:
    j=np.random.default_rng(1).choice(len(f),30000,p=ar/tot);n=n[j]/(2*ar[j,None]);p=A[j].mean(1);w=tot/len(j);vis=np.ones(len(j));print('no visibility file: every support mark counts as visible')
vis=vis*(1+1.5*np.clip(-n[:,1],0,1))      # a mark on the front (-Y) counts up to 2.5 times
r=lambda k,d:np.arange(*[float(x) for x in o.get(k,d)][:2],float(o.get(k,d)[2]));V=corners(v);R=[]
for L in r('lean',(0,61,5)):
    for t in r('turn',(-180,180,15)):
        if L==0 and t!=-180:continue
        F=frame(L,t);d=n@F[2];ov=d<-.707;Q=V@F.T;xy=min((np.ptp(Q[:,:2]@np.array([[np.cos(b),-np.sin(b)],[np.sin(b),np.cos(b)]]),axis=0) for b in np.radians(range(0,180,10))),key=np.prod);H=np.ptp(Q[:,2]);h=p@F[2];c=n[:,None]@F[2][:,None]
        k=((h-h.min())/H*39.99).astype(int);flat=max(np.bincount(k,w*(d<-.95),40).max(),1);R.append((L,t,(vis*ov).sum()*w,ov.sum()*w,flat,H,xy.max(),xy.min()))
R=np.array(R);N=lambda c:R[:,c]/(np.median(R[:,c])+1e-9);C=N(2)+.7*N(3)+.15*N(4)+.1*N(5);print('lean turn | visible overhang (front weighted), all overhang, biggest flat step mm2 | height, footprint mm | cost')
for i in np.argsort(C)[:10]:print('%4d %5d | %6.0f %6.0f %6.0f | %5.0f  %4.0f x %3.0f | %.2f'%(*R[i],C[i]))

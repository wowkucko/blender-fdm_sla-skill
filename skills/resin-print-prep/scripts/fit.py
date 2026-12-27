"""Do two parts really go together?   -- upper.stl lower.stl   (assembled coordinates, joined along z)
Slides the upper part up in steps and counts colliding volume, then measures the true gap."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *;from mathutils import Vector
P,o=args();T0=time.time();A,B=load(P[0]),load(P[1]);V=.135;lo=np.maximum(A[0].min(0),B[0].min(0))-1;hi=np.minimum(A[0].max(0),B[0].max(0))+1;hi[2]=B[0][:,2].max()+1;lo=np.floor(lo/V)*V;n=np.ceil((hi-lo)/V).astype(int)+1
if (n<=0).any():raise SystemExit('the two parts do not overlap: are they in assembled coordinates?')
a,b=[dense(level(*m,lo,V),n)*V for m in(A,B)];out=[];bad=0
for k in[0,1,2,3,4,6,8,11,15,20,30,40,55,70,90,120,160,220,300,400,520]:
    if k>=n[2]:break
    c=((a[:,:,:n[2]-k]<0)&(b[:,:,k:]<0)).sum()*V**3;bad+=c>0;out.append('%.1f:%.2f'%(k*V,c))
print('lift mm : colliding mm3 |',' '.join(out));del a,b
near=lambda m:m[1][((m[0][m[1][:,0]]>lo)&(m[0][m[1][:,0]]<hi)).all(1)]
ta,tb=bvh(A[0],near(A)),bvh(B[0],near(B));x=len(ta.overlap(tb));i=np.unique(near(A));i=np.random.default_rng(2).choice(i,min(100000,len(i)),replace=False);d=np.array([(lambda q:q[3] if q[3] is not None else 9.)(tb.find_nearest(Vector(p),1.)) for p in A[0][i].tolist()]);c=d[d<.6]
print('crossing triangle pairs in place: %d'%x,'| gap: min %.3f, 5%% %.3f, median %.3f mm'%(c.min(),np.percentile(c,5),np.median(c[c<.35])) if len(c) else '| nowhere closer than 0.6 mm','|','OK' if not bad and not x else 'PROBLEM','%.0fs'%(time.time()-T0))

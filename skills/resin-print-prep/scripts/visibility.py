"""How visible is each spot once the model is assembled?   -- a.stl b.stl ...   (SOLID parts, assembled coordinates)
Writes <part>.vis.npz: p points, n normals, vis 0..1, ny = how much it faces the back (+Y), cov = covered by a neighbour (<0.6 mm) or the underside of the whole model."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *;from mathutils import Vector
P,o=args();M=[load(p) for p in P];T=[bvh(*m) for m in M];z0=min(m[0][:,2].min() for m in M);k=np.arange(64)+.5;z=np.sin(np.radians(-10))+(1-np.sin(np.radians(-10)))*k/64;a=k*2.399963;D=np.stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z],1);rg=np.random.default_rng(1)
for i,(v,f) in enumerate(M):
    N,_=vnormals(v,f);A=v[f];ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1);j=rg.choice(len(f),int(o.get('points',30000)),p=ar/ar.sum());b=rg.dirichlet((1,1,1),len(j));p=(A[j]*b[:,:,None]).sum(1);n=np.cross(A[j,1]-A[j,0],A[j,2]-A[j,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    cov=np.array([any(t.find_nearest(Vector(x),.6)[0] is not None for q,t in enumerate(T) if q!=i) for x in p.tolist()])|((p[:,2]<z0+.3)&(n[:,2]<-.7));vis=np.zeros(len(p));up=n@D.T;full=np.clip(D@np.array((0,-1.,0)),0,None).sum()*.8
    for q in range(len(p)):
        if cov[q]:continue
        s=Vector(p[q]+n[q]*.05);c=0
        for d in np.where(up[q]>.1)[0]:c+=up[q,d]*all(t.ray_cast(s,Vector(D[d]))[0] is None for t in T)
        vis[q]=min(1.,c/full)      # how squarely it faces free viewing directions, not just whether a ray gets out
    np.savez(os.path.splitext(P[i])[0]+'.vis.npz',p=p,n=n,vis=vis,cov=cov,ny=n[:,1]);print(os.path.basename(P[i]),'seen from any side:','covered %.0f %%, clearly visible %.0f %%'%(100*cov.mean(),100*(vis>.5).mean()))

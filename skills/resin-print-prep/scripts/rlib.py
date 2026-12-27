"""Shared helpers. Everything is in millimetres; z is up. Run the scripts with background Blender (numpy, openvdb, mathutils)."""
import sys,os,json,time;import numpy as np;f32=np.float32
def args():
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];p=[];o={};i=0
    while i<len(a):
        if a[i].startswith('--'):
            k=a[i][2:];v=[];i+=1
            while i<len(a) and not a[i].startswith('--'):v.append(a[i]);i+=1
            o[k]=v[0] if len(v)==1 else v if v else True
        else:p.append(a[i]);i+=1
    return p,o
T_=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('x','<u2')])
def weld_ids(p):
    """like np.unique over the points (same order), but sorts 64-bit hashes instead of records; falls back to the slow way on a hash clash"""
    b=np.ascontiguousarray(p,f32).view(np.uint32).reshape(-1,3).astype(np.uint64);k=b[:,0]*np.uint64(0x9E3779B97F4A7C15)^(b[:,1]*np.uint64(0xC2B2AE3D27D4EB4F)+np.uint64(0x165667B19E3779F9));k=(k^(k>>np.uint64(29)))*np.uint64(0xBF58476D1CE4E5B9)^b[:,2]*np.uint64(0x94D049BB133111EB)
    s=np.argsort(k);k=k[s];d=np.ones(len(k),bool);d[1:]=k[1:]!=k[:-1];i=s[d];j=np.empty(len(s),np.int64);j[s]=np.cumsum(d)-1;q=p[i]
    if (q[j]!=p).any():_,i,j=np.unique(np.ascontiguousarray(p).view([('',f32)]*3).ravel(),return_index=True,return_inverse=True);return i,j.ravel()
    o=np.lexsort((q[:,2],q[:,1],q[:,0]));w=np.empty(len(o),np.int64);w[o]=np.arange(len(o));return i[o],w[j]
def load(path):
    """welded vertices (float64), triangles (int32)"""
    n=int(np.fromfile(path,'<u4',1,offset=80)[0]);
    if os.path.getsize(path)!=84+50*n:raise SystemExit('not a binary STL: %s (re-export it as binary)'%path)
    p=np.fromfile(path,T_,n,offset=84)['v'].reshape(-1,3)+f32(0);i,j=weld_ids(p)
    f=j.reshape(-1,3).astype(np.int32);ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]);return p[i].astype(float),f[ok]
def save(path,v,f,note='mm'):
    w=np.asarray(v,f32);A,B,C=w[f[:,0]],w[f[:,1]],w[f[:,2]];n=np.cross(B-A,C-A);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12;r=np.zeros(len(f),T_);r['n']=n;r['v']=np.stack([A,B,C],1)
    with open(path,'wb') as o:o.write(note.encode('ascii','replace')[:79].ljust(80,b' '));o.write(np.uint32(len(f)).tobytes());r.tofile(o)
def vnormals(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v)
    for i in range(3):
        for a in range(3):N[:,a]+=np.bincount(f[:,i],n[:,a],len(v))
    return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12),n
def volume(v,f):return float(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6000)      # ml
def edges(f):
    a=f.ravel().astype(np.int64);b=f[:,[1,2,0]].ravel().astype(np.int64);N=int(f.max())+1 if len(f) else 1;u=np.unique(np.minimum(a,b)*N+np.maximum(a,b));return np.stack([u//N,u%N],1).astype(f.dtype)
def refine(v,f,L):
    """the same surface with every edge longer than L split (closed stays closed): points for tips on big flat faces"""
    for _ in range(14):
        if len(f)>4000000:break
        g=np.stack([f,f[:,[1,2,0]]],2).astype(np.int64);m=np.linalg.norm(v[g[:,:,0]]-v[g[:,:,1]],axis=2)>L
        if not m.any():break
        N=len(v);k=np.minimum(g[...,0],g[...,1])*N+np.maximum(g[...,0],g[...,1]);u,j=np.unique(k[m],return_inverse=True);M=np.full(m.shape,-1,np.int64);M[m]=N+j.ravel();v=np.r_[v,(v[u//N]+v[u%N])/2];c=m.sum(1);out=[f[c==0]]
        for n in(1,2):      # turn the triangle so that the split edges come first
            for r in range(3):
                s=(c==n)&(m[:,r] if n==1 else ~m[:,(r+2)%3]);a,b,d=f[s,r],f[s,(r+1)%3],f[s,(r+2)%3];x,y=M[s,r],M[s,(r+1)%3]
                out+=[np.c_[a,x,d],np.c_[x,b,d]] if n==1 else [np.c_[x,b,y],np.c_[a,x,d],np.c_[x,y,d]]
        s=c==3;a,b,d=f[s].T;x,y,z=M[s].T;out+=[np.c_[a,x,z],np.c_[x,b,y],np.c_[z,y,d],np.c_[x,y,z]];f=np.concatenate(out).astype(np.int32)
    return v,f
def corners(v,n=1500):
    """the few outermost points that decide the bounding box in any direction (a stand-in for the convex hull)"""
    c=(v.min(0)+v.max(0))/2;u=(v-c).astype(f32);l=np.sqrt((u*u).sum(1))+f32(1e-9);b=((u/l[:,None]+1)*30).astype(np.int32);b=(b[:,0]*61+b[:,1])*61+b[:,2];m=np.zeros(61**3+99,f32);np.maximum.at(m,b,l);v=v[l>=m[b]]      # farthest point in every small cone
    k=np.arange(n)+.5;z=1-2*k/n;a=k*2.399963;D=np.stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z]);i=np.unique(np.concatenate([(v@D[:,j:j+50]).argmax(0) for j in range(0,n,50)]));return v[i]
def level(v,f,lo,h,band=3.):
    import openvdb as vdb;return vdb.FloatGrid.createLevelSetFromPolygons(((v-lo)/h).astype(f32),triangles=f.astype(np.uint32),quads=np.empty((0,4),np.uint32),halfWidth=float(band))
def dense(g,n,at=(0,0,0)):A=np.empty(tuple(int(x) for x in n),f32);g.copyToArray(A,ijk=tuple(int(x) for x in at));return A
def tree(P):
    from mathutils.kdtree import KDTree;k=KDTree(len(P))
    for i,x in enumerate(np.asarray(P).tolist()):k.insert(x,i)
    k.balance();return k
def bvh(v,f):
    from mathutils.bvhtree import BVHTree;return BVHTree.FromPolygons(v.tolist(),f.tolist())
def frame(lean,turn):
    """print direction: tip the part back by `lean` degrees, `turn` = heading of the tip (0 = front, -Y, comes up). Rows x,y,up."""
    l,a=np.radians(float(lean)),np.radians(float(turn));u=np.array((np.sin(a)*np.sin(l),-np.cos(a)*np.sin(l),np.cos(l)))
    x=np.cross((0,0,1.),u) if l>1e-6 else np.array((1.,0,0));x/=np.linalg.norm(x);return np.stack([x,np.cross(u,x),u])
def channels(paths,pose=None):
    """cylinders [ax,ay,az,bx,by,bz,r] from JSON files, moved into the print pose when a pose is given"""
    c=[]
    for p in ([paths] if isinstance(paths,str) else paths or []):c+=json.load(open(p))
    c=np.array(c,float).reshape(-1,7)
    if pose is not None:
        R,o=np.array(pose['R']),np.array(pose['o'])
        for s in(0,3):c[:,s:s+3]=c[:,s:s+3]@R.T-o
    return c
def inside(P,c,grow=0.):
    m=np.zeros(len(P),bool)
    for q in c:
        a,b,r=q[:3],q[3:6],q[6];L=np.linalg.norm(b-a);u=(b-a)/L;t=(P-a)@u;m|=(np.linalg.norm(P-a-t[:,None]*u,axis=1)<r+grow)&(t>-grow-.5)&(t<L+grow+.5)
    return m
def union(n, a, b):
    """joins n items along the pairs a-b; every item gets the smallest number of its group"""
    L = np.arange(n)
    while len(a):
        x, y = L[a], L[b]; m = x != y; a, b, x, y = a[m], b[m], x[m], y[m]      # settled pairs drop out
        L[np.maximum(x, y)] = np.minimum(x, y)                                   # roots point to smaller roots: no cycles
        while True:
            K = L[L]
            if (K == L).all(): break
            L = K
    return L
def label(m):
    """4-connected components of a 2D mask: (label image with -1 outside, count). Works on runs, no scipy needed."""
    p = np.zeros((m.shape[0], m.shape[1] + 2), np.int8); p[:, 1:-1] = m; d = np.diff(p, axis=1)
    r, s = np.nonzero(d == 1); _, e = np.nonzero(d == -1); n = len(r); out = np.full(m.shape, -1, np.int32)
    if not n: return out, 0
    W = m.shape[1] + 2; first = np.searchsorted((r * W + e), (r - 1) * W + s, 'right'); last = np.searchsorted((r * W + s), (r - 1) * W + e, 'left')
    c = np.maximum(last - first, 0); a = np.repeat(np.arange(n), c); b = np.repeat(first, c) + np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c)
    L = union(n, a, b); u, inv = np.unique(L, return_inverse=True); x = np.repeat(inv, e - s); y = np.repeat(s, e - s) + np.arange((e - s).sum()) - np.repeat(np.cumsum(e - s) - (e - s), e - s)
    out[np.repeat(r, e - s), y] = x
    return out, len(u)
def shells(v, f):
    """connected piece number of every vertex"""
    e = edges(f); return union(len(v), e[:, 0], e[:, 1])
def soundness(v, f):
    """(shells, open edges, edges with more than two faces, wrongly turned)"""
    a = f.ravel().astype(np.int64); b = f[:, [1, 2, 0]].ravel().astype(np.int64); N = len(v); k = (np.minimum(a, b) * N + np.maximum(a, b)) * 2 + (a > b); k.sort()
    e = k >> 1; i = np.flatnonzero(np.r_[True, e[1:] != e[:-1]]); c = np.diff(np.r_[i, len(e)]); d = k[1:] == k[:-1]; t = d & ~np.r_[False, d[:-1]]; u = e[i]; L = union(N, u // N, u % N)
    used = np.zeros(N, bool); used[f.ravel()] = True; return int((used & (L == np.arange(N))).sum()), int((c == 1).sum()), int((c > 2).sum()), int(t.sum())
def groups(P, cell):
    """clusters points that lie in touching cells of the given size; returns a cluster number per point"""
    q = np.floor(np.asarray(P) / cell).astype(int); u, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); at = {tuple(x): i for i, x in enumerate(u.tolist())}; lab = -np.ones(len(u), int); n = 0
    for i in range(len(u)):
        if lab[i] >= 0: continue
        stack = [i]; lab[i] = n
        while stack:
            x = u[stack.pop()]
            for d in np.ndindex(3, 3, 3):
                j = at.get((x[0] + d[0] - 1, x[1] + d[1] - 1, x[2] + d[2] - 1))
                if j is not None and lab[j] < 0: lab[j] = n; stack.append(j)
        n += 1
    return lab[inv]
def _obj(m, name):
    import bpy
    me = bpy.data.meshes.new(name); f = np.asarray(m[1], np.int32); me.vertices.add(len(m[0])); me.vertices.foreach_set('co', np.asarray(m[0], f32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def boolean(a, b, op):
    """op: DIFFERENCE, UNION, INTERSECT. Manifold solver, exact solver as a fallback."""
    import bpy
    for solver in ('MANIFOLD', 'EXACT'):
        x, y = _obj(a, 'a'), _obj(b, 'b'); m = x.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = y; ok = True
        try: m.solver = solver
        except TypeError: ok = False                     # Blender before 4.5 has no Manifold solver
        r = None
        if ok:
            me = x.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3, f32); me.vertices.foreach_get('co', v); f = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', f); r = v.reshape(-1, 3).astype(float), f.reshape(-1, 3)
        for q in (x, y): d = q.data; bpy.data.objects.remove(q); bpy.data.meshes.remove(d)
        if r is not None and (op == 'INTERSECT' or len(r[1])): return r
    raise SystemExit('PROBLEM the Boolean %s gave nothing' % op)
def winding(v,f,lo,h,n):
    """how many closed surfaces wrap every grid point lo+h*(i,j,k): 0 = air (also inside a sealed void), 1 and more = solid. A level set would call a sealed void solid."""
    n=[int(x) for x in n];p=(v-lo)/h+(1.234e-4,2.718e-4,0);W=np.zeros(n[0]*n[1]*(n[2]+1),np.int16);T=p[f];a=np.maximum(np.ceil(T[:,:,:2].min(1)).astype(int),0);b=np.minimum(np.floor(T[:,:,:2].max(1)).astype(int)+1,n[:2]);d=np.maximum(b-a,0);c=d[:,0]*d[:,1];t=np.flatnonzero(c);cs=np.cumsum(c[t]);i0=0
    while i0<len(t):
        i1=max(i0+1,int(np.searchsorted(cs,(cs[i0-1] if i0 else 0)+3000000)));k=t[i0:i1];i0=i1;m=c[k];q=np.repeat(k,m);o=np.arange(m.sum())-np.repeat(np.cumsum(m)-m,m);x=a[q,0]+o//d[q,1];y=a[q,1]+o%d[q,1];E=[];ins=np.ones((2,len(q)),bool)
        for r in range(3):      # every edge is measured from the same end in both faces, so no ray slips through a seam
            i,j=f[q,r],f[q,(r+1)%3];s=i>j;i,j=np.where(s,j,i),np.where(s,i,j);e=(p[j,0]-p[i,0])*(y-p[i,1])-(p[j,1]-p[i,1])*(x-p[i,0]);l=(e>=0)^s;ins[0]&=l;ins[1]&=~l;E.append(np.where(s,-e,e))
        w=ins[0]|ins[1];q=q[w];A=E[0][w]+E[1][w]+E[2][w];z=(E[1][w]*p[f[q,0],2]+E[2][w]*p[f[q,1],2]+E[0][w]*p[f[q,2],2])/np.where(A==0,1,A);np.add.at(W,(x[w]*n[1]+y[w])*(n[2]+1)+np.clip(np.ceil(z),0,n[2]).astype(int),np.where(ins[0][w],-1,1).astype(np.int16))
    W=W.reshape(n[0],n[1],n[2]+1);np.cumsum(W,axis=2,out=W);return W[:,:,:-1]
class Cut:
    """exact layers of closed, outward facing meshes, a few at a time like a slicer: solid = winding number > 0 at the pixel centre lo+h*(i,j,k), overlapping shells
    simply add up. Needs memory for the requested layers only; a level set of the whole part at 0.06 mm takes 4-7 GB."""
    def __init__(s,v,f,lo,h):
        z=v[f,2];a=z.min(1);o=np.argsort(a,kind='stable');s.v,s.f,s.a,s.b,s.lo,s.h=v,f[o],a[o],z.max(1)[o],lo,h
    def at(s,n,k0):
        """boolean array n = (nx,ny,layers), first layer k0"""
        n=[int(x) for x in n];R=np.zeros(n,bool);z0=s.lo[2]+k0*s.h[2];e=int(np.searchsorted(s.a,z0+(n[2]-1)*s.h[2],'right'));t=np.flatnonzero(s.b[:e]>=z0);F=s.f[t];Z=s.v[F,2]
        for k in range(n[2]):
            z=z0+k*s.h[2];u=Z>z;c=u.sum(1);w=(c==1)|(c==2);g,u=F[w],u[w]
            if not len(g):continue
            U=np.empty((len(g),2));D=np.empty((len(g),2))      # where the outline of each cut triangle goes up and down through the layer
            for r in range(3):
                q=(r+1)%3;x=np.flatnonzero(u[:,r]!=u[:,q]);i,j=g[x,r],g[x,q];up=u[x,q];i,j=np.minimum(i,j),np.maximum(i,j)      # same end first in both faces: no gap at a seam
                A,B=s.v[i],s.v[j];p=A[:,:2]+(B[:,:2]-A[:,:2])*((z-A[:,2])/(B[:,2]-A[:,2]))[:,None];U[x[up]]=p[up];D[x[~up]]=p[~up]
            yu,yd=(U[:,1]-s.lo[1])/s.h[1],(D[:,1]-s.lo[1])/s.h[1];r0=np.ceil(np.minimum(yu,yd)).astype(int);m=np.ceil(np.maximum(yu,yd)).astype(int)-r0;j=np.repeat(np.arange(len(m)),m)
            if not len(j):continue
            y=r0[j]+np.arange(len(j))-np.repeat(np.cumsum(m)-m,m);x=np.ceil((U[j,0]+(D[j,0]-U[j,0])*(y-yu[j])/(yd[j]-yu[j])-s.lo[0])/s.h[0]).astype(int);w=(y>=0)&(y<n[1])&(x<n[0])
            d=np.zeros(n[0]*n[1],np.int16);np.add.at(d,np.maximum(x[w],0)*n[1]+y[w],np.where(yd[j]>yu[j],1,-1)[w].astype(np.int16));d=d.reshape(n[0],n[1]);np.cumsum(d,0,out=d);R[:,:,k]=d>0
        return R
def label3(m):
    """connected pieces (across faces) of a 3D mask: (label array, -1 outside; count)"""
    nx,ny,nz=m.shape;p=np.zeros((nx*ny,nz+2),np.int8);p[:,1:-1]=m.reshape(-1,nz);d=np.diff(p,axis=1);del p;r,s=np.nonzero(d==1);e=np.nonzero(d==-1)[1];del d;n=len(r);out=np.full(nx*ny*nz,-1,np.int32)
    if not n:return out.reshape(m.shape),0
    W=nz+2;S=r*W+s;E=r*W+e;A=[];B=[]
    for q in(1,ny):
        g=np.flatnonzero(r%ny<ny-1) if q==1 else np.arange(n);i=np.searchsorted(E,S[g]+q*W,'right');j=np.searchsorted(S,E[g]+q*W,'left');c=np.maximum(j-i,0);A.append(np.repeat(g,c));B.append(np.repeat(i,c)+np.arange(c.sum())-np.repeat(np.cumsum(c)-c,c))
    L=union(n,np.concatenate(A),np.concatenate(B));u,k=np.unique(L,return_inverse=True);c=e-s;out[np.repeat(r*nz+s,c)+np.arange(c.sum())-np.repeat(np.cumsum(c)-c,c)]=np.repeat(k.ravel(),c);return out.reshape(m.shape),len(u)

"""Hollows a solid part for the chosen print direction; the outer surface stays untouched.
-- part.stl out.stl --lean 36 --turn -6 [--wall 3] [--drains 4] [--dia 4.5] [--vis part.vis.npz] [--avoid pegs.json] [--bore holes.json]
Roofs of the room are shaped steep enough to carry themselves. The first drain goes to the deepest point of the room (otherwise it is a suction cup),
the others are spread over covered faces. --avoid: cylinders to stay clear of (pegs, sockets); --bore: extra holes, e.g. through pegs. Both [[ax,ay,az,bx,by,bz,r],...] in part coordinates.
Writes out.stl and out.drains.json."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy;from rlib import *;import openvdb as vdb
P,o=args();T0=time.time();v0,f=load(P[0]);R=frame(o.get('lean',0),o.get('turn',0));u=R[2];h=.3;wall=float(o.get('wall',3));r=float(o.get('dia',4.5))/2;v=v0@R.T;lo=v.min(0)-6*h;n=np.ceil((v.max(0)+6*h-lo)/h).astype(int);A=dense(level(v,f,lo,h,int(wall/h)+4),n)*h;cav=A<-(wall+.25)
def g2(a,full):
    b=a.copy();b[1:]|=a[:-1];b[:-1]|=a[1:];b[:,1:]|=a[:,:-1];b[:,:-1]|=a[:,1:]
    if full:b[1:,1:]|=a[:-1,:-1];b[:-1,:-1]|=a[1:,1:];b[1:,:-1]|=a[:-1,1:];b[:-1,1:]|=a[1:,:-1]
    return b
def d3(a):
    b=a.copy()
    for x in range(3):s=[slice(None)]*3;t=[slice(None)]*3;s[x]=slice(1,None);t[x]=slice(None,-1);b[tuple(s)]|=a[tuple(t)];b[tuple(t)]|=a[tuple(s)]
    return b
M=cav
for _ in range(5):M=~d3(~M)
for _ in range(5):M=d3(M)
c0=M&cav;cav=np.zeros_like(c0)
for k in range(n[2]-2,-1,-1):      # from the ridge downwards the room may widen by one cell per layer (~40-45 deg roofs)
    c=c0[:,:,k]
    if not c.any():continue
    ok=g2(cav[:,:,k+1],k%2)&c;new=c&~ok
    if new.any():
        d=np.zeros(c.shape,np.int16);e=c
        while e.any():d+=e;e=~g2(~e,int(d.max())%2)
        m=np.ones(c.shape,bool)
        for s in((1,0),(-1,0),(0,1),(0,-1)):m&=d>=np.roll(d,s,(0,1))
        ok|=m&new&(d>=5)
    cav[:,:,k]=ok
if not cav.any():raise SystemExit('part is too slim for a %.1f mm wall: print it solid'%wall)
I=np.argwhere(cav);nr=np.full(cav.shape,-1,np.int32);nr[tuple(I.T)]=np.arange(len(I));L=np.arange(len(I));ed=[]      # one connected room only
for a in range(3):J=I.copy();J[:,a]+=1;q=nr[tuple(J.T)];ok=q>=0;ed.append(np.c_[np.where(ok)[0],q[ok]])
ed=np.concatenate(ed)
while True:
    x,y=L[ed[:,0]],L[ed[:,1]];mn=np.minimum(x,y);K=L.copy();np.minimum.at(K,x,mn);np.minimum.at(K,y,mn)
    while (K[K]!=K).any():K=K[K]
    if (K==L).all():break
    L=K
cav[tuple(I[L!=np.argmax(np.bincount(L))].T)]=False;del nr,ed
I=np.argwhere(cav);room=I*h+lo;print('room %.1f ml of %.1f ml'%(len(I)*h**3/1000,volume(v0,f)))
C=[list(x) for x in channels(o.get('bore'))];avoid=channels(o.get('avoid'));N=int(o.get('drains',0 if o.get('bore') else 3));rg=np.random.default_rng(3)
if N:
    if not o.get('vis'):raise SystemExit('automatic drains need --vis (visibility.py), or give holes with --bore')
    m=np.load(o['vis']);p=m['p'];cov=m['cov'];kv=tree(p[~cov]);ex=p[cov];ex=ex[[kv.find(x)[2]>r+1.5 for x in ex.tolist()]];ex=ex[rg.choice(len(ex),min(1500,len(ex)),replace=False)] if len(ex) else ex
    def free(a,b):
        q=a+(b-a)*np.linspace(0,1,9)[:,None];return all(kv.find(x)[2]>r+.8 for x in q.tolist()) and not (len(avoid) and inside(q,avoid,r+1.).any())
    low=room[room[:,2]<room[:,2].min()+7]@R;low=low[rg.choice(len(low),min(250,len(low)),replace=False)];e1=ex[np.argsort(ex@u)[:300]];cd=sorted(((max(a@u,b@u)+.12*np.linalg.norm(a-b),i,j) for i,a in enumerate(e1) for j,b in enumerate(low)));got=[]
    for c,i,j in cd[:30000]:
        if np.linalg.norm(e1[i]-low[j])<25 and free(e1[i],low[j]):got.append((e1[i],low[j]));break
    if not got:print('WARNING: no covered way out from the deepest point; add one with --bore')
    s=room[rg.choice(len(room),min(60000,len(room)),replace=False)]@R;kr=tree(s);c2=[]
    for a in ex:
        _,i,d=kr.find(a)
        if d<wall*3 and free(a,s[i]):c2.append((d,a,s[i]))
    while c2 and len(got)<N:
        far=[min([np.linalg.norm(c[1]-g[0]) for g in got],default=50) for c in c2];b=int(np.argmax(np.array(far)-.6*np.array([c[0] for c in c2])))
        if far[b]<8:break
        got.append(c2[b][1:])
    C+=[[*a,*(b+(b-a)/np.linalg.norm(b-a)*1.),r] for a,b in got]
cut=0
for k in range(1,n[2]):      # nothing may hang from the ceiling and start in mid-air: carve such drops away
    s=~cav[:,:,k]
    if not cav[:,:,k].any():continue
    L=s&g2(~cav[:,:,k-1],True)
    while True:
        q=g2(g2(L,True)&s,True)&s
        if (q==L).all():break
        L=q
    x=s&~L
    if x.any():cav[:,:,k]|=x;cut+=int(x.sum())
print('hanging drops carved from the ceiling: %.1f mm3'%(cut*h**3))
b=cav.astype(f32)
for _ in range(3):
    for a in range(3):b=(np.roll(b,1,a)+2*b+np.roll(b,-1,a))/4
S=(.5-b)*2.2*h
for c in C:      # channels, 1 mm past both ends
    a,e,rr=np.array(c[:3])@R.T,np.array(c[3:6])@R.T,c[6];L=np.linalg.norm(e-a);d=(e-a)/L;a=a-d;L+=2;w0=np.maximum(((np.minimum(a,a+d*L)-rr-1-lo)/h).astype(int),1);w1=np.minimum(((np.maximum(a,a+d*L)+rr+1-lo)/h).astype(int)+1,n-1);G=np.stack(np.meshgrid(*[np.arange(i,j)*h for i,j in zip(w0,w1)],indexing='ij'),-1)+lo-a;t=G@d;q=np.sqrt(np.maximum((G**2).sum(-1)-t*t,0));s=tuple(slice(i,j) for i,j in zip(w0,w1));S[s]=np.minimum(S[s],np.maximum(q-rr,np.maximum(-t,t-L)));print('hole dia %.1f mm at'%(2*rr),np.round(c[:3],1),'length %.1f'%(L-2))
g=vdb.FloatGrid();g.background=3.;g.copyFromArray(np.clip(S/h,-3,3).astype(f32));tv,tq=g.convertToQuads(isovalue=0.);tv=(tv*h+lo)@R;tf=np.concatenate([tq[:,[0,1,2]],tq[:,[0,2,3]]]).astype(np.int32)
if volume(tv,tf)<0:tf=tf[:,::-1]
def obj(name,a,b):
    me=bpy.data.meshes.new(name);me.vertices.add(len(a));me.vertices.foreach_set('co',a.astype(f32).ravel());me.loops.add(b.size);me.loops.foreach_set('vertex_index',b.ravel().astype(np.int32));me.polygons.add(len(b));me.polygons.foreach_set('loop_start',np.arange(0,b.size,3));me.update();x=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(x);return x
x=obj('part',v0,f);t=obj('tool',tv,tf);m=x.modifiers.new('b','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=t;y=x.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();y.calc_loop_triangles();a=np.empty(len(y.vertices)*3,f32);y.vertices.foreach_get('co',a);q=np.empty(len(y.loop_triangles)*3,np.int32);y.loop_triangles.foreach_get('vertices',q);a=a.reshape(-1,3);q=q.reshape(-1,3);save(P[1],a,q,'hollow, mm');json.dump([[float(k) for k in c] for c in C],open(os.path.splitext(P[1])[0]+'.drains.json','w'))
print('volume %.1f -> %.1f ml (expected about %.1f), %d triangles, %.0fs'%(volume(v0,f),volume(a.astype(float),q),volume(v0,f)-volume(tv,tf),len(q),time.time()-T0))

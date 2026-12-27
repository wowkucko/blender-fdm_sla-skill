"""Hidden joints: one part slides INTO the other and the seam lies in a natural crease (leg into the skirt, neck into the collar, hand into the sleeve). No filler needed.
Three ways to say where, all in assembled coordinates; without output files it only rates the seam, so several places can be compared:
 two separate closed bodies that overlap or touch:  -- leg.stl skirt.stl [leg_out.stl skirt_out.stl]
 one fused body, seam along the crease between two points on its skin:  -- body.stl [in_out.stl outer_out.stl] --inner x y z --outer x y z
 one fused body, plain cut as the last resort:  -- body.stl [in_out.stl outer_out.stl] --plane px py pz nx ny nz --inner x y z       (n points from the inner to the outer part)
Options: [--dir x y z] way in, else the best of 90 directions; [--depth 10] [--gap .15] inside; [--rim .08] at the visible edge (a --plane cut always closes tight); [--wall 1.5] left around the socket; [--carve 30] mm3 of the
outer part that may be cut away to let the inner one in; [--noflat] no flat against turning; [--px .2].
The inner part keeps its full section at the rim, so there is no shoulder and no gap to see; the socket is widened along the way in, so the parts really slide together. Ends with NEST OK or NOT OK."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *;import openvdb as vdb;from mathutils import Vector
A_,O=args();T0=time.time();num=lambda k,d:[float(x) for x in (O[k] if isinstance(O.get(k),list) else [O.get(k,d)])];one=lambda k,d:num(k,d)[0]
FUSED='inner' in O;PLANE=num('plane',0) if 'plane' in O else None
if PLANE and not FUSED:raise SystemExit('--plane needs --inner x y z: a point on the part that is cut off')
if FUSED and not PLANE and 'outer' not in O:raise SystemExit('a crease seam needs --inner and --outer, one point on each side')
GAP,RIM,WALL,CARVE=one('gap',.15),-.03 if PLANE else max(.05,one('rim',.08)),one('wall',1.5),one('carve',30);OUT=A_[1:3] if FUSED else A_[2:4];BAD=[]
def nb(a,full=False):
    b=a.copy()
    for x in range(3):
        c=b.copy() if full else a;s=[slice(None)]*3;t=[slice(None)]*3;s[x]=slice(1,None);t[x]=slice(None,-1);b[tuple(s)]|=c[tuple(t)];b[tuple(t)]|=c[tuple(s)]
    return b
def grow(a,k):
    for i in range(k):a=nb(a,i%2==1)
    return a
def blur(b,k=3):
    b=b.astype(f32)
    for _ in range(k):
        for x in range(3):
            s=[slice(None)]*3;t=[slice(None)]*3;m=[slice(None)]*3;s[x]=slice(2,None);t[x]=slice(None,-2);m[x]=slice(1,-1);c=b.copy();c[tuple(m)]=(b[tuple(s)]+2*b[tuple(m)]+b[tuple(t)])/4;b=c
    return b
def skin(S,h,lo):
    """closed mesh of S<0; the border of the box counts as outside"""
    S=np.clip(S/h,-3,3).astype(f32)
    for x in range(3):
        for k in(0,-1):s=[slice(None)]*3;s[x]=k;S[tuple(s)]=3
    g=vdb.FloatGrid();g.background=3.;g.copyFromArray(S);p,q=g.convertToQuads(isovalue=0.);f=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]).astype(np.int32);p=p*h+lo;return (p,f[:,::-1]) if len(f) and volume(p,f)<0 else (p,f)
def at(S,p,h,lo):
    q=(p-lo)/h;i=np.clip(np.floor(q).astype(int),0,np.array(S.shape)-2);t=np.clip(q-i,0,1);r=0
    for c in np.ndindex(2,2,2):r=r+S[tuple((i+c).T)]*np.prod(np.where(c,t,1-t),1)
    return r
def biggest(v,f,name,main=None):
    """drops loose crumbs that a Boolean left"""
    s=shells(v,f)[f[:,0]];u,s=np.unique(s,return_inverse=True);s=s.ravel();a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];w=np.bincount(s,np.einsum('ij,ij->i',a,np.cross(b,c)))/6;k=np.abs(w)>max(.002*np.abs(w).max(),.5)
    if (~k).any():print('%s: %d crumbs dropped, together %.2f mm3'%(name,(~k).sum(),np.abs(w[~k]).sum()))
    if (w[k]>0).sum()>1:BAD.append('%s fell into %d pieces: %s mm3'%(name,(w[k]>0).sum(),np.round(np.sort(w[k])[::-1][:5]).tolist()))
    f=f[k[s]];u=np.unique(f);m=np.full(len(v),-1);m[u]=np.arange(len(u));return v[u],m[f].astype(np.int32)
def pts(v,f,step,cap=400000):
    """points inside a solid on a coarse grid"""
    lo=v.min(0)-step;s=np.ptp(v,axis=0)+2*step;step=max(step,(s.prod()/6e6)**(1/3));w=winding(v,f,lo,step,np.ceil(s/step).astype(int)+1)>0;return np.argwhere(w)*step+lo,step
def tidy(v,f):
    """rounds away hair-thin faces that a Boolean leaves where surfaces meet, and takes out faces that lie back to back"""
    best=(v,f);s0=soundness(v,f)
    if not (s0[1] or s0[2] or s0[3]):return best
    for tol in(1e-4,1e-3,4e-3):
        e=edges(f);l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)<tol;m=union(len(v),e[l,0],e[l,1]);_,j=weld_ids(v[m].astype(f32));o=np.full(j.max()+1,-1);o[j[::-1]]=m[::-1];g=o[j][f];g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])]
        q=np.sort(g,1).astype(np.int64);par=((g[:,0]<g[:,1]).astype(int)+(g[:,1]<g[:,2])+(g[:,2]<g[:,0])==2)*2-1;N=len(v);key=(q[:,0]*N+q[:,1])*N+q[:,2];_,a,c=np.unique(key,return_inverse=True,return_counts=True);a=a.ravel();w=np.bincount(a,par);g=g[~((c[a]>1)&(w[a]==0))];s=soundness(v,g)
        if not (s[1] or s[2] or s[3]):return v,g
    return best
# ---- 1. which skin belongs to the inner part
if FUSED:
    V,F=load(A_[0]);pin=np.array(num('inner',0));h=max(.25,(np.prod(np.ptp(V,axis=0)+6)/3e7)**(1/3));lo=V.min(0)-3;n=np.ceil((V.max(0)+3-lo)/h).astype(int)+1;sM=dense(level(V,F,lo,h,4),n)*h;occ=blur(np.clip(.5-sM/h,0,1),int(np.clip(round(1.5/h/h),3,60)));Vr,Fr=refine(V,F,max(.8,3*h)) if len(F)<1500000 else (V,F);E=edges(Fr);N=len(Vr);ia=int(np.argmin(np.linalg.norm(Vr-pin,axis=1)));cv=at(occ,Vr,h,lo)      # cv: share of solid around the skin, above 1/2 = a crease
    if PLANE:
        p0,nn=np.array(PLANE[:3]),np.array(PLANE[3:]);nn/=np.linalg.norm(nn);side=(Vr-p0)@nn<0
        if not side[ia]:raise SystemExit('--inner lies on the wrong side of the plane: turn n round')
        k=side[E].all(1);L=union(N,E[k,0],E[k,1]);inn=side&(L==L[ia])
    else:
        pout=np.array(num('outer',0));ib=int(np.argmin(np.linalg.norm(Vr-pout,axis=1)));w=cv[E].max(1);o=np.argsort(w);E,w=E[o],w[o];a,b=0,len(E)
        while b-a>1:      # the crease is flooded from both points; they meet at its lowest pass
            m=(a+b)//2;L=union(N,E[:m,0],E[:m,1]);a,b=(m,b) if L[ia]!=L[ib] else (a,m)
        L=union(N,E[:a,0],E[:a,1]);
        if L[ia]==L[ib]:raise SystemExit('--inner and --outer are the same spot')
        par=list(range(N));tag=[0]*N;tag[int(L[ia])]=1;tag[int(L[ib])]=2
        def root(x):
            while par[x]!=x:par[x]=par[par[x]];x=par[x]
            return x
        for x,y in zip(L[E[a:,0]].tolist(),L[E[a:,1]].tolist()):
            x,y=root(x),root(y)
            if x==y or (tag[x] and tag[y]):continue
            par[y]=x;tag[x]=tag[x] or tag[y]
        inn=np.array([tag[root(x)]==1 for x in L.tolist()]);print('lowest pass of the crease: %.2f (0.50 = flat skin, 0.75 = square corner)'%w[a])
    # every grid point takes the side of the nearest skin; the cut face inside follows from that
    q=np.round((Vr-lo)/h).astype(int);lab=np.zeros(n,np.int8);lab[tuple(q[~inn].T)]=2;lab[tuple(q[inn].T)]=1;m=int(6/h);a0=np.maximum(q[inn].min(0)-m,0);a1=np.minimum(q[inn].max(0)+m,n);s=tuple(slice(i,j) for i,j in zip(a0,a1));lab=lab[s].copy();sM=sM[s];lab[(lab==0)&(sM>3)]=2;lo=lo+a0*h;n=a1-a0;k=0      # only the box around the inner part
    while (lab==0).any() and k<400:
        k+=1;e=lab==0;g=nb(lab==1,k%2==0)&e;lab[nb(lab==2,k%2==0)&e]=2;lab[g]=1
        if not PLANE and k*h>40:lab[lab==0]=2
    reg=lab==1
    if PLANE:
        X=np.stack(np.meshgrid(*[np.arange(i)*h+l for i,l in zip(n,lo)],indexing='ij'),-1)@nn-p0@nn;reg|=X>-2*h;sL=np.maximum((.5-blur(reg))*2.2*h,X)
    else:sL=(.5-blur(reg,6))*3.1*h
    q=Vr[inn];a0=np.maximum(((q.min(0)-2-lo)/h).astype(int),0);a1=np.minimum(((q.max(0)+2-lo)/h).astype(int)+2,n);s=tuple(slice(i,j) for i,j in zip(a0,a1));TL=skin(sL[s],h,lo+a0*h);MA=boolean((V,F),TL,'INTERSECT');MO=(V,F);del lab,reg,sL,sM
else:
    MA,MO=load(A_[0]),load(A_[1]);TL=None
    if (np.minimum(MA[0].max(0),MO[0].max(0))<np.maximum(MA[0].min(0),MO[0].min(0))).any():raise SystemExit('the two bodies do not even touch: are they in assembled coordinates?')
for nm,m in(('inner',MA),('outer',MO)):
    s=soundness(*m)
    if s[1] or s[2] or s[3]:print('NOTE %s body: open edges %d, edges with more than two faces %d, wrongly turned %d'%(nm,*s[1:]))
# ---- 2. the seam and the way in
pa,sa=pts(*MA,.7);po,so=pts(*MO,.7);S0=max(sa,so);TO=bvh(*MO)
def inside_mesh(m,p,band=1.5):
    l=p.min(0)-2;hh=max(.35,(np.prod(np.ptp(p,axis=0)+4)/2e7)**(1/3));return at(dense(level(*m,l,hh,band/hh+2),np.ceil((np.ptp(p,axis=0)+4)/hh).astype(int)+2)*hh,p,hh,l)
if FUSED:
    d=inside_mesh(TL,po);pb=po[d>.3*S0];pv=pa      # fused: outer = everything that is not in the region
else:pb=po;pv=pa[inside_mesh(MO,pa)>.3*S0]
if not len(pv):raise SystemExit('the inner body lies completely inside the outer one')
kb=tree(pb);kd=np.array([kb.find(x)[2] for x in (pv if len(pv)<60000 else pv[::len(pv)//60000+1]).tolist()]);pq=pv if len(pv)<60000 else pv[::len(pv)//60000+1];face=pq[kd<2.6*S0]
if len(face)<3:raise SystemExit('the two bodies do not touch')
g=groups(face,2.5*S0);c=np.bincount(g)
if (c>.15*c.max()).sum()>1:print('NOTE the parts meet in %d places: %s'%((c>.15*c.max()).sum(),[face[g==i].mean(0).round(1).tolist() for i in np.flatnonzero(c>.15*c.max())]))
c0=face.mean(0);u,s_,w=np.linalg.svd(face-c0,full_matrices=False);d0=w[2];near=pv[np.linalg.norm(pv-c0,axis=1)<np.percentile(np.linalg.norm(face-c0,axis=1),95)+6];d0=d0*(1 if (c0-near.mean(0))@d0>=0 else -1);e0=c0-near.mean(0);e0/=np.linalg.norm(e0)+1e-9
if d0@e0>.7 or d0@e0<.5:d0=e0      # along the limb: then its sides and the socket run parallel
if PLANE:d0=np.array(PLANE[3:]);d0/=np.linalg.norm(d0)
def basis(d):x=np.cross(d,(1,0,0) if abs(d[0])<.8 else (0,1,0));x/=np.linalg.norm(x);return np.stack([x,np.cross(d,x),d])
core=pv[np.array([kb.find(x)[2]>1.8*S0 for x in pv.tolist()])] if len(pv)<200000 else pv;core=core if len(core) else pv      # without its own skin, so that touching cloth does not count
def blocked(d):
    """volume of the outer part that stands in the way when the inner one is pulled out against d"""
    R=basis(d);a,b=core@R.T,pb@R.T;c=S0*1.2;l=np.minimum(a.min(0),b.min(0))[:2];i=((a[:,:2]-l)/c).astype(int);j=((b[:,:2]-l)/c).astype(int);m=np.maximum(i.max(0),j.max(0))+1;t=np.full(m,-1e9);np.maximum.at(t,tuple(i.T),a[:,2]);k=b[:,2]<t[tuple(j.T)]-c;return float(k.sum()*so**3),pb[k]
if 'dir' in O:D=[np.array(num('dir',0))/np.linalg.norm(num('dir',0))]
else:
    R=basis(d0);D=[d0]
    for t in(8,16,25,35,47,60):
        for p in np.arange(15)*2*np.pi/15+t:D.append(np.array((np.sin(np.radians(t))*np.cos(p),np.sin(np.radians(t))*np.sin(p),np.cos(np.radians(t))))@R)
loss=[blocked(d)[0] for d in D];cost=[l+15*(1-d@d0) for l,d in zip(loss,D)];b_=int(np.argmin(cost));d=D[b_];hit=blocked(d)[1];R=basis(d);print('way in: (%.2f, %.2f, %.2f), %.0f degrees off the seam; in the way: about %.0f mm3'%(*d,np.degrees(np.arccos(np.clip(d@d0,-1,1))),loss[b_]),'' if not len(hit) else 'around (%.0f, %.0f, %.0f)'%tuple(hit.mean(0)))
if loss[b_]>max(CARVE,.004*len(pb)*so**3 if 'carve' not in O else 0):BAD.append('the inner part cannot slide in: %.0f mm3 of the outer part are in the way (split the outer part, or take another seam)'%loss[b_])
# ---- 3. tenon and socket on a fine grid with the way in as z
rot=lambda m:(m[0]@R.T,m[1]);mo=rot(MO);ma=boolean(mo,rot(TL),'INTERSECT') if FUSED else rot(MA);fz=face@R.T;wid=np.sort(np.ptp(fz,axis=0)[:2])[0];DEP=one('depth',np.clip(.9*wid,5,12))
if FUSED:l_,h_=ma[0].min(0)-2.5,ma[0].max(0)+2.5;h_[2]=max(h_[2],np.percentile(fz[:,2],98)+DEP+3)
else:
    ov=pa[inside_mesh(MO,pa)<.5*S0];ov=np.r_[ov,face]@R.T;l_,h_=ov.min(0)-5,ov.max(0)+5;l_[2]-=8;h_[2]=max(h_[2],np.percentile(fz[:,2],98)+DEP+3)
h=max(one('px',.2),(np.prod(h_-l_)/4e7)**(1/3));n=np.ceil((h_-l_)/h).astype(int)+1;bd=(WALL+1.5)/h;sA=dense(level(*ma,l_,h,bd),n)*h;sO=dense(level(*mo,l_,h,bd),n)*h
if FUSED:sL=dense(level(*rot(TL),l_,h,bd),n)*h;aout=(sO<0)&(sL<0);bb=(sO<0)&(sL>=0);air=-sO
else:aout=(sA<0)&(sO>=0);bb=sO<0;air=-np.minimum(sA,sO)
k=np.arange(n[2]);rimv=(air<0)&grow(aout,2)&grow(bb,2)
if not rimv.any():raise SystemExit('no seam line found')
rp=np.argwhere(rimv);zr=np.median(rp[:,2])
# the opening: columns that lead from the inner part straight into the outer one. Its smooth outline, drawn along the way in, IS the seam.
fl=np.zeros_like(aout);st=np.zeros(aout.shape[:2],bool);cnt=np.zeros(aout.shape[:2],np.int32);thk=cnt.copy();con=aout&np.concatenate([bb[:,:,1:],np.zeros((*n[:2],1),bool)],2);zz=np.where(con.any(2),n[2]-1-np.argmax(con[:,:,::-1],2),-1)
z1=np.full(cnt.shape,-1)
for i in range(n[2]):
    st=bb[:,:,i]|(aout[:,:,i]&st);fl[:,:,i]=st&aout[:,:,i];cnt=np.where(aout[:,:,i],cnt+1,0);thk=np.where((zz==i)&(z1<0),cnt,thk);m=con[:,:,i]&~st&(cnt*h>1.2)&(z1<0)&(abs(i-zr)*h<max(DEP,wid));z1[m]=i;thk[m]=cnt[m]
zz=np.where(z1>=0,z1,zz);over=(k[None,None]>zz[:,:,None])&(z1>=0)[:,:,None]&fl      # scraps of the inner part above the contact, enclosed in solid: tenon or outer part, never loose
q=np.take_along_axis(fl,np.maximum(zz,0)[:,:,None],2)[:,:,0];M2=(zz>=0)&~q&(thk*h>1.2)&(np.abs(zz-zr)*h<max(DEP,wid));m=int(np.clip(round(.6/h/h),4,40));s2=blur(M2[:,:,None].repeat(3,2),m)[:,:,1];s2=(.5-s2)*2.507*(m/2)**.5*h
def even(s2):
    """takes the ripples under about 4 mm out of the outline, if it is a simple loop"""
    q=np.argwhere(s2<0)
    if len(q)<20:return s2
    ce=q.mean(0);R_=np.arange(0,np.linalg.norm(np.ptp(q,axis=0))+6,.5);a=np.arange(720)*np.pi/360;u=np.stack([np.cos(a),np.sin(a)],1);p=np.clip(ce+u[:,None]*R_[None,:,None],0,np.array(s2.shape)-1.001);i=p.astype(int);f=p-i;v=sum(s2[i[...,0]+x,i[...,1]+y]*np.where(x,f[...,0],1-f[...,0])*np.where(y,f[...,1],1-f[...,1]) for x in(0,1) for y in(0,1));o=v>=0
    if v[0,0]>=0 or ((np.diff(o.astype(int),axis=1)!=0).sum(1)>1).mean()>.03:return s2
    j=np.maximum(o.argmax(1),1);v0,v1=v[np.arange(720),j-1],v[np.arange(720),j];r=(R_[j-1]+.5*np.clip(v0/(v0-v1+1e-9),0,1))*h;per=2*np.pi*r.mean();g=np.exp(-2*np.pi**2*(np.arange(361)/per)**2);r=np.fft.irfft(np.fft.rfft(r)*(1-(1-g)**2),720)
    X,Y=np.meshgrid(np.arange(s2.shape[0])-ce[0],np.arange(s2.shape[1])-ce[1],indexing='ij');t=np.arctan2(Y,X)%(2*np.pi);w=np.r_[a,2*np.pi];dr=np.gradient(np.r_[r[-1],r,r[0]])[1:-1]/(np.pi/360);c=(1+(dr/r)**2)**.5
    return (np.hypot(X,Y)*h-np.interp(t,w,np.r_[r,r[0]]))/np.interp(t,w,np.r_[c,c[0]])
if FUSED:s2=even(s2)-.12
# outside the outline a thin flange of skin under the outer part belongs to the outer part (a thick one is the limb itself)
st=np.zeros_like(cnt);cnt[:]=0
for i in range(n[2]):cnt=np.where(aout[:,:,i],cnt+1,0);st=np.where(con[:,:,i]&(cnt*h<=1.3),i-cnt+1,-1);j=np.argwhere(st>=0);[fl.__setitem__((a,b,slice(st[a,b],i+1)),True) for a,b in j[s2[tuple(j.T)]>0].tolist()]
fl&=(s2>0)[:,:,None];over&=(s2<=0)[:,:,None];zf=np.where(fl.any(2),np.argmax(fl,2),10**6)
for i in range(3):q=np.pad(zf,1,constant_values=10**6);zf=np.min([q[1:-1,1:-1],q[2:,1:-1],q[:-2,1:-1],q[1:-1,2:],q[1:-1,:-2]],0)
sF=np.maximum(-s2[:,:,None],(zf[:,:,None]-k[None,None])*h-np.minimum(1.5*h,2*np.maximum(s2,0))[:,:,None]);zo=np.where(over.any(2)&(s2<0),zz+1.,10.**6);sF=np.minimum(sF,np.maximum(s2[:,:,None],(zo[:,:,None]-k[None,None])*h));fl|=over;aout&=~fl;bb|=fl;okc=(zz>=0)&(s2<0)
Ec=okc.copy();e2=np.zeros(Ec.shape,f32);m=Ec
for i in range(int(max(n[:2]))):      # distance to the edge of the section
    if not m.any():break
    e2+=m*h;q=np.pad(m,1);m=q[1:-1,1:-1]&q[2:,1:-1]&q[:-2,1:-1]&q[1:-1,2:]&q[1:-1,:-2]
    if i%2:m&=q[2:,2:]&q[:-2,:-2]&q[2:,:-2]&q[:-2,2:]
s=(k[None,None]-zz[:,:,None])*h;zc=zr+DEP/h;fromtop=(zc-k[None,None])*h
T=bb&(s>0)&okc[:,:,None]&(k[None,None]<=zc)&(air>np.minimum(WALL+GAP,.6*s))&(e2[:,:,None]>.04*s)&(e2[:,:,None]>1.2-fromtop);T|=(k[None,None]<=zz[:,:,None]);T=np.logical_and.accumulate(T,axis=2)&(s>0)&okc[:,:,None]
j=int(np.clip(round(max(1.,.4*float((e2*T[:,:,int(np.clip(zr+DEP*.4/h,0,n[2]-1))]).max()))/h),1,14));full=T|(aout&(s<=0)&(s>-2.5)&(air>.3));T=grow(~grow(~full,j),j)&full&(s>-1.2);L,c=label3(T)
if c:sz=np.bincount(L[L>=0]);T=L==sz.argmax()
del L,full
def section(m):
    """largest connected piece of a cross section: area, diameter of the biggest circle in it"""
    L,c=label3(m[:,:,None])
    if not c:return 0.,0.
    m=(L==np.bincount(L[L>=0]).argmax())[:,:,0];r=int(m.sum());k=0;q=m
    while q.any():
        k+=1;g=np.pad(q,1);g_=g[1:-1,1:-1]&g[2:,1:-1]&g[:-2,1:-1]&g[1:-1,2:]&g[1:-1,:-2]
        if k%2:g_&=g[2:,2:]&g[:-2,:-2]&g[2:,:-2]&g[:-2,2:]
        q=g_
    return r*h*h,(2*k-1)*h
zm=int(np.clip(round(zr+DEP*.5/h),0,n[2]-1));sec=T[:,:,zm];deep=float((T&(s>0)).any((0,1)).nonzero()[0].max()-zr)*h if (T&(s>0)).any() else 0;turn=0;thick=0.
Q_=[section((T|aout)[:,:,i]) for i in range(int(zr+.25*deep/h),int(zr+.75*deep/h)+1,2)] if deep else [];area=min([a for a,_ in Q_] or [0.])      # the weakest place counts, not the opening
if area:
    q=np.argwhere(sec)*h;q=q-q.mean(0);r=np.linalg.norm(q,axis=1);a=((np.arctan2(q[:,1],q[:,0])+np.pi)/(2*np.pi)*24).astype(int)%24;o=np.zeros(24);np.maximum.at(o,a,r);turn=float(o.max()-o.min());flat=False
    if turn<.15*o.max() and not O.get('noflat'):      # round: a flat on the least roomy side, below the rim where nobody sees it
        ce=np.argwhere(sec).mean(0);a=(np.argmin([air[int(ce[0]+np.cos(t)*o.mean()/h*.95),int(ce[1]+np.sin(t)*o.mean()/h*.95),zm] for t in np.arange(24)*np.pi/12]))*np.pi/12;X=((np.arange(n[0])-ce[0])*np.cos(a))[:,None]*h+((np.arange(n[1])-ce[1])*np.sin(a))[None]*h;T&=~((X[:,:,None]>.72*o.mean())&(k[None,None]*h>(rp[:,2].max())*h+1.2));flat=True;Q_=[section((T|aout)[:,:,i]) for i in range(int(zr+.25*deep/h),int(zr+.75*deep/h)+1,2)];area=min(a for a,_ in Q_)
    thick=min(t for _,t in Q_);print('tenon: %.1f mm deep, at its weakest place %.0f mm2 and %.1f mm thick, %s'%(deep,area,thick,'flat against turning' if flat else 'its own shape stops it turning' if turn>=.15*o.max() else 'NOTHING STOPS IT TURNING'))
if area<7 or deep<2.5:BAD.append('no room for a tenon (%.0f mm2, %.1f mm deep): use a peg or a pin here'%(area,deep))
elif thick<2:BAD.append('tenon only %.1f mm thick, it would snap: use a metal pin'%thick)
elif thick<4:print('NOTE thin tenon: drill it and the socket for a metal pin, or take another seam')
TM=skin(np.maximum((.5-blur(T))*3.*h,s2[:,:,None]+.03),h,l_);g=RIM+(GAP-RIM)*np.clip((air-.2)/1.3,0,1)
K=skin(sF,h,l_) if FUSED else mo;inner=boolean(ma,K,'DIFFERENCE') if len(K[1]) else ma;inner=boolean(inner,TM,'UNION') if area else inner
sock=dense(level(*inner,l_,h,4),n)*h-g;sock=np.minimum.accumulate(sock[:,:,::-1],axis=2)[:,:,::-1];SM=skin(sock,h,l_)      # the finished inner part, a little fatter, drawn out along the way it comes in
if PLANE:mo=boolean(mo,rot(TL),'DIFFERENCE')
outer=boolean(mo,SM,'DIFFERENCE');back=lambda m:(m[0]@R,m[1]);inner,outer=tidy(*biggest(*back(inner),'inner part')),tidy(*biggest(*back(outer),'outer part'))
# ---- 4. rate the seam, test the result
rw=rp*h+l_;g_=np.unique(np.round(rw/1.),axis=0,return_index=True)[1];rw=rw[g_];rw0=rw@R
occ=blur(np.clip(.5+air/h,0,1),int(np.clip(round(1.5/h/h),3,60)));TT=[bvh(*MO)] if FUSED else [TO,bvh(*MA)];sp=np.array([min((t.find_nearest(Vector(x)) for t in TT),key=lambda y:y[3])[0] for x in rw0.tolist()]);cr=float((at(occ,sp@R.T,h,l_)>.55).mean());q=np.arange(64)+.5;z=np.sin(np.radians(-10))+(1-np.sin(np.radians(-10)))*q/64;a=q*2.399963;VD=np.stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z],1)
see=[];rs=rw0[np.random.default_rng(1).permutation(len(rw0))[:250]]
for p in rs.tolist():
    q=Vector(p);l=min((t.find_nearest(q) for t in TT),key=lambda x:x[3]);o_=q+l[1]*.25;see.append(np.mean([all(t.ray_cast(o_,Vector(x))[0] is None for t in TT) for x in VD.tolist()]))
see=np.array(see);ti,to=bvh(*inner),bvh(*outer);kr=tree(sp);v_,f_=outer;q=v_[f_].mean(1);bx=((q>sp.min(0)-1)&(q<sp.max(0)+1)).all(1);j=np.flatnonzero(bx);j=j[[kr.find(y)[2]<.9 for y in q[j].tolist()]];on=np.array([min(t.find_nearest(Vector(y))[3] for t in TT)<.004 for y in q[j].tolist()]);ed=np.intersect1d(f_[j[on]],f_[j[~on]]) if on.any() and (~on).any() else np.zeros(0,int);gp=np.array([ti.find_nearest(Vector(y))[3] for y in v_[ed].tolist()] or [9.]);gq=np.percentile(gp,[50,95]);      # ed: the true lip of the socket
vis=float((see>.25).mean());print('seam: loop of about %.0f x %.0f mm | in a crease %.0f %% | clearly seen from the front, sides or above %.0f %% of its length | gap at the edge MEASURED %.2f, 95 %% of it under %.2f (planned %.2f), inside %.2f mm'%(*np.sort(np.ptp(rw[:,:2],axis=0))[::-1],100*cr,100*vis,*gq,max(RIM,0),GAP));kind='HIDDEN' if vis<.2 else 'NATURAL (runs in a crease, reads as part of the shape)' if cr>.7 else 'PARTLY VISIBLE' if cr>.4 or vis<.5 else 'VISIBLE CUT: look for another place first'
print('SEAM',kind)
p=np.r_[inner[0][:,:]@R.T,outer[0]@R.T];hh=max(.3,(np.prod(np.minimum(np.ptp(p,axis=0)+3,(h_-l_)+3))/2.5e7)**(1/3));l=np.maximum(p.min(0)-1,l_-1)+.137;nn_=np.ceil((np.minimum(p.max(0)+1,h_+1)-l)/hh).astype(int)+1;W=lambda m:winding(m[0]@R.T,m[1],l,hh,nn_)>0;I_,O_=W(inner),W(outer);path=[]
for i in[0,1,2,3,4,6,8,11,15,20,27,35,45,60,80,110,150]:
    if i<nn_[2]:path.append((i*hh,float((I_[:,:,i:]&O_[:,:,:nn_[2]-i]).sum()*hh**3)))
wa,wo=W(MA),W(MO);was=wa|wo;gone=was&~I_&~O_;skin_=grow(~was,2);lost=float((gone&skin_&~grow(I_,2)).sum()*hh**3);mx=max(c for _,c in path);print('sliding out: colliding mm3 |',' '.join('%.1f:%.2f'%c for c in path[::2]),'| cut from the outside of the outer part for the way in: %.1f mm3'%lost)
if mx>.5:BAD.append('the parts collide on the way out (%.1f mm3)'%mx)
if gq[1]>.4 and vis>=.2:BAD.append('the seam gapes: %.2f mm in places'%gq[1])
if lost>CARVE:BAD.append('%.0f mm3 of visible skin were cut away'%lost)
for nm,m in(('inner',inner),('outer',outer)):
    s=soundness(*m);print('%s part: %.1f ml, shells %d, open edges %d, more than two faces %d, wrongly turned %d'%(nm,volume(*m),*s))
    if s[1] or s[2] or s[3]:BAD.append('%s part is not a clean closed volume'%nm)
if len(OUT)==2:save(OUT[0],*inner,'inner part, assembled, mm');save(OUT[1],*outer,'outer part, assembled, mm');q=np.r_[c0-d*2,c0+d*(DEP+2)];json.dump(dict(dir=d.tolist(),at=c0.tolist(),depth=float(deep),seam=kind),open(os.path.splitext(OUT[0])[0]+'.nest.json','w'))
for x in BAD:print('PROBLEM',x)
print('NEST','OK' if not BAD else 'NOT OK','| grid %.2f mm, time %.0fs'%(h,time.time()-T0))

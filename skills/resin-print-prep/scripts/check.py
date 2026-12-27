"""Printability check of a part in its print pose, like a slicer looks at it.   -- print.stl [--sup supported.sup.npz] [--quick] [--px .15 --layer .1] [--only-islands] [--z 0 40]
Mesh soundness, sealed resin pockets (suction cups), layer areas, wall thickness; with --sup also islands and posts that cut into the part."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *
A_,O=args();T0=time.time();P,F=load(A_[0]);print('==',os.path.basename(A_[0]),'size',np.ptp(P,axis=0).round(1),'%.1f ml, %d triangles'%(volume(P,F),len(F)))
def dil(a,k=1):
    for _ in range(k):
        b=a.copy();b[1:]|=a[:-1];b[:-1]|=a[1:];b[:,1:]|=a[:,:-1];b[:,:-1]|=a[:,1:];a=b
    return a
if not O.get('only-islands'):
    d=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]).astype(np.int64);key=np.sort(d,1)@np.array([len(P),1]);_,cnt=np.unique(key,return_counts=True);di=np.unique(d@np.array([len(P),1]),return_counts=True)[1];e=edges(F);L=np.arange(len(P))
    while True:
        x,y=L[e[:,0]],L[e[:,1]];mn=np.minimum(x,y);K=L.copy();np.minimum.at(K,x,mn);np.minimum.at(K,y,mn)
        while (K[K]!=K).any():K=K[K]
        if (K==L).all():break
        L=K
    print('shells',len(np.unique(L[F[:,0]])),'| open edges',(cnt==1).sum(),'| edges with >2 faces',(cnt>2).sum(),'| wrongly turned',(di>1).sum())
    # sealed pockets: air that has no way out while the layers grow upwards
    h=.5;lo=P.min(0)-2;n=np.ceil((P.max(0)+2-lo)/h).astype(int);S=winding(P,F,lo,h,n)>0;ar=S.sum((0,1))*h*h;par=[];opn=[]
    def find(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    prev=None;worst=[]
    for k in range(n[2]):
        a=~S[:,:,k];L=np.where(a,np.arange(a.size).reshape(a.shape),10**9)
        while True:
            M=L.copy();M[1:]=np.minimum(M[1:],L[:-1]);M[:-1]=np.minimum(M[:-1],L[1:]);M[:,1:]=np.minimum(M[:,1:],L[:,:-1]);M[:,:-1]=np.minimum(M[:,:-1],L[:,1:]);M=np.where(a,M,10**9);g=M[a];M[a]=np.minimum(g,M.ravel()[g])
            if (M==L).all():break
            L=M
        ids,inv,c=np.unique(L[a],return_inverse=True,return_counts=True);cur=np.full(a.shape,-1);base=len(par);cur[a]=inv.ravel()+base;par+=list(range(base,base+len(ids)));opn+=[False]*len(ids);opn[find(cur[0,0])]=True
        if prev is not None:
            b=a&(prev>=0)
            for i,j in np.unique(np.c_[cur[b],prev[b]],axis=0):
                i,j=find(i),find(j)
                if i!=j:par[j]=i;opn[i]=opn[i] or opn[j]
        worst+=[(round(c[i]*h*h),round(k*h+lo[2],1)) for i in range(len(ids)) if c[i]*h*h>4 and not opn[find(base+i)]];prev=cur
    print('largest layer %.0f mm2 | sealed pockets (mm2, height):'%ar.max(),sorted(worst)[::-1][:5] or 'none','| layers with one: %d of %d'%(len({q[1] for q in worst}),(ar>0).sum()))
    if not O.get('quick'):
        from mathutils import Vector
        T=bvh(P,F);A=P[F];w=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1);j=np.random.default_rng(1).choice(len(F),20000,p=w/w.sum());q=A[j].mean(1);m=np.cross(A[j,1]-A[j,0],A[j,2]-A[j,0]);m/=np.linalg.norm(m,axis=1,keepdims=True)+1e-12;t=np.array([(lambda r:r[3]+.01 if r[3] is not None else 99.)(T.ray_cast(Vector(x),Vector(y))) for x,y in zip((q-m*.01).tolist(),(-m).tolist())]);print('wall thickness (straight through): 1%% %.2f, 5%% %.2f, median %.2f mm | thinner than 0.4 mm: %.2f %%, 0.6: %.2f %%, 1.0: %.2f %%'%(*np.percentile(t,[1,5,50]),*[100*(t<x).mean() for x in(.4,.6,1.)]));del T
if O.get('sup'):
    s=np.load(O['sup']);P=P+(0,0,float(s['lift']));C=s['con'];px,ly=float(O.get('px',.15)),float(O.get('layer',.1));h=np.array((px,px,ly));lo=np.minimum(P.min(0),s['v'].min(0))-1;lo[2]=ly/2;zr=[float(q) for q in O.get('z',(0,1e4))];hi=np.maximum(P.max(0),s['v'].max(0))+1;n=np.ceil((hi-lo)/h).astype(int);gm=Cut(P,F,lo,h);gs=Cut(s['v'],s['f'],lo,h);prev=None;isl=[];cross=0;st=max(8,int(48*(px/.15)**2));k9=min(n[2],int(zr[1]/ly)+1)
    for k0 in range(max(0,int(zr[0]/ly)),k9,st):
        m=min(st,k9-k0);a=gm.at((n[0],n[1],m),k0);b=gs.at((n[0],n[1],m),k0);x=np.argwhere(a&b)
        if len(x):
            q=(x+(0,0,k0))*h+lo;c=C[(C[:,2]>q[:,2].min()-2)&(C[:,2]<q[:,2].max()+2)];far=np.ones(len(q),bool)
            for i in range(0,len(q),4000):
                if len(c):far[i:i+4000]=((q[i:i+4000,None]-c[None])**2).sum(2).min(1)>.64
            cross+=far.sum()*np.prod(h)
        for k in range(m):
            S=a[:,:,k]|b[:,:,k]
            if prev is None:sup=S;own=np.zeros(S.shape,np.int32)
            else:
                L=S&dil(sup)
                while True:
                    M=dil(L,3)&S
                    if (M==L).all():break
                    L=M
                U=S&~L;new=np.zeros_like(own)
                while U.any():
                    i,j=np.argwhere(U)[0];c=np.zeros_like(U);c[i,j]=True
                    while True:
                        d=dil(c,4)&U
                        if (d==c).all():break
                        c=d
                    U&=~c;q=own[c];q=q[q>0]
                    if len(q):q=int(q[0])
                    else:isl.append([0,0.,*((np.array((i,j,k0+k))*h+lo).round(1).tolist())]);q=len(isl)
                    new[c]=q;isl[q-1][0]+=1;isl[q-1][1]=max(isl[q-1][1],round(c.sum()*px*px,2))
                sup=L;own=new
            prev=S
    hang=[(round(x[0]*ly,2),*x[1:]) for x in isl if x[1]>.02];bad=sorted(x for x in hang if x[0]>=.1 and x[1]>.045)[::-1]
    print('layers of %.3g mm, pixels %.3g:'%(ly,px),'bits that hang free for 0.1 mm or more before they join the part: %d'%len(bad),'(mm high, mm2, x, y, z on the plate):',bad[:8],'| shorter or tiny ones',len(isl)-len(bad),'| posts cutting into the part: %.2f mm3'%cross)
print('time %.0fs'%(time.time()-T0))

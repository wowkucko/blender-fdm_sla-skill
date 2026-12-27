"""Adds supports and a raft to a part in its print pose (pose.py output). Default: many light tips instead of few thick ones.
-- print.stl out.stl [--vis print.vis.npz] [--style light|strong] [--fine] [--lift 6] [--raft 1] [--hex 6 --bar 1.2] [--necks .2 .3 [.25]] [--spacing 2.2] [--anchor 10] [--peel .053]
   [--allow 10] [--green 300] [--avoid drains.json pegs.json --pose print.pose.json] [--face x0 x1 y0 y1 z0 z1]
Ball tips: the neck breaks just outside the skin and leaves a small bump to sand instead of a pit. Every layer pulls with peel (N/mm2) x its area (sealed
pockets count like solid area) plus the weight that hangs on it, spread over the tips already below it, tilting moment included. Where the stress would pass
--allow (MPa, uncured resin, assumed) MORE TIPS are added next to the overloaded ones; only when no place is left do tips on hidden skin grow past the limit.
--necks: thinnest, thickest, thickest on visible skin (mm). --style strong: the former 0.30-0.55 mm tips. The thickness sits where nothing touches the part:
tips run as twigs into arms and trunks, arms are sized for bending, trunks for buckling between their braces (--green = stiffness of uncured resin in MPa, assumed).
The raft is ONE hexagon grid (--raft thickness, --hex cell size, --bar width of its bars) with a solid rim whose edge slopes under for the scraper.
--fine: hair, faces: closer spacing. --avoid: cylinders without contacts (drains, pegs, sockets; part coordinates, needs --pose).
--face: box in part coordinates (needs --pose) where only real mid-air starts get a tip. Writes out.stl (part + overlapping support shells) and out.sup.npz."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *;import openvdb as vdb
A_,O=args();T0=time.time();LIFT=float(O.get('lift',6.));RAFT=float(O.get('raft',1.));HEX=float(O.get('hex',6.));HBAR=float(O.get('bar',1.2));FINE=bool(O.get('fine'));LIGHT=O.get('style','light')!='strong';NK=[float(x) for x in O.get('necks',(.2,.3,.25) if LIGHT else (.3,.55,.45))];NMIN,NMAX=NK[:2];NVIS=min(NMAX,NK[2] if len(NK)>2 else .25 if LIGHT else .45);HARD=max(NMAX,.4) if LIGHT else NMAX;SP=float(O.get('spacing',(1.9 if FINE else 2.2) if LIGHT else (2.8 if FINE else 3.3)));AN=float(O.get('anchor',10));PEEL=float(O.get('peel',.053));ALLOW=float(O.get('allow',10));GREEN=float(O.get('green',300));DEP,BALL,STEP,MINSP=(.08,.05,.025,1.1) if LIGHT else (.1,.08,.05,1.);rng=np.random.default_rng(1)
P,F=load(A_[0]);P0,F0=P,F;P,F=refine(P,F,1.);N,fn=vnormals(P,F)
# distance field of the part (mm, + outside, clipped at 2.5)
h=.25;lo=P.min(0)-4;lo[2]=-LIFT;n=np.ceil((P.max(0)+4-lo)/h).astype(int);D=dense(level(P,F,lo,h,10),n)*h
P=P+(0,0,LIFT);lo=lo+(0,0,LIFT)
def dist(q):
    q=(np.asarray(q)-lo)/h;i=np.floor(q).astype(int);i=np.clip(i,0,n-2);t=np.clip(q-i,0,1);r=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):r=r+D[i[...,0]+a,i[...,1]+b,i[...,2]+c]*(t[...,0] if a else 1-t[...,0])*(t[...,1] if b else 1-t[...,1])*(t[...,2] if c else 1-t[...,2])
    return r
def clear(a,b,r):
    L=np.linalg.norm(b-a);s=np.linspace(0,1,max(2,int(L/.3)+1))[:,None];return bool((dist(a+(b-a)*s)>r).all())
# visibility after assembly, outer skin only (points of the solid part; the room inside is farther away than 2.2 mm)
down=np.where(-N[:,2]>.45)[0];vis=np.full(len(P),9.)
if O.get('vis'):
    m=np.load(O['vis']);mp=m['p']+(0,0,LIFT);mv=np.where(m['cov'],0,m['vis']);kc=tree(mp);nn=[kc.find(x) for x in P[down].tolist()];dd=np.array([q[2] for q in nn]);ii=[q[1] for q in nn];vis[down]=np.where(dd<2.2,mv[ii],9.);ny=np.zeros(len(P));ny[down]=m['ny'][ii]
else:
    print('no --vis: all skin counts as hidden; only correct for solid parts');vis[down]=0;ny=np.zeros(len(P));k_=np.arange(0,len(P),max(1,len(P)//60000));kc=tree(P[k_]);mv=np.zeros(len(k_))
hole=np.zeros(len(P),bool);bore=hole
if O.get('avoid'):
    if not O.get('pose'):raise SystemExit('--avoid needs --pose')
    c_=channels(O['avoid'],json.load(open(O['pose'])));c_[:,[2,5]]+=LIFT;hole=inside(P,c_,.7);bore=inside(P,c_,.1)
ok=(vis<5)&~hole;ok0=(vis<5)&~bore;      # a real start may sit right at the rim of a drain
c=-N[:,2]
face=np.zeros(len(P),bool)
if O.get('face'):
    if not O.get('pose'):raise SystemExit('--face needs --pose')
    x=[float(q) for q in O['face']];g_=json.load(open(O['pose']));q=(P-(0,0,LIFT)+np.array(g_['o']))@np.array(g_['R']);face=np.all([(q[:,a]>x[2*a])&(q[:,a]<x[2*a+1]) for a in range(3)],0)
# every place where solid starts in mid-air (local minima of the surface, normal pointing down)
e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0);H=P[:,2];top=np.maximum(H[e[:,0]],H[e[:,1]]);od=np.argsort(top,kind='stable');par=list(range(len(P)));mn=H.tolist();mi=list(range(len(P)));st=[(99.,int(np.argmin(H)))]
def fd(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for (a,b),t in zip(e[od].tolist(),top[od].tolist()):
    a,b=fd(a),fd(b)
    if a==b:continue
    if mn[a]>mn[b]:a,b=b,a
    if t-mn[b]>.05:st.append((t-mn[b],mi[b]))
    par[b]=a
st=[s for s in st if N[s[1],2]<0];inner=[s for s in st if not ok0[s[1]]];print('starts in mid-air >0.05 mm:',len(st),'| inside room/holes (not supported):',[(round(s[0],2),P[s[1]].round(1).tolist()) for s in inner][:6])
cell={};pts=[]
def near(p,s):
    k=tuple((p//5).astype(int));best=99.
    for a in(-1,0,1):
        for b in(-1,0,1):
            for d in(-1,0,1):
                for q in cell.get((k[0]+a,k[1]+b,k[2]+d),()):best=min(best,np.linalg.norm(P[q]-p))
    return best<s
def add(i,kind):pts.append((i,kind));cell.setdefault(tuple((P[i]//5).astype(int)),[]).append(i)
for pr,i in sorted(st)[::-1]:
    if ok0[i] and not near(P[i],.7 if pr>.12 else 1.) and not(face[i] and pr<.35):add(i,'start')
ov_=c>.707;va=np.zeros(len(P));fa=np.linalg.norm(fn,axis=1)/6
for i in range(3):va+=np.bincount(F[:,i],fa,len(P))
lab=np.arange(len(P));ee=e[ov_[e[:,0]]&ov_[e[:,1]]]
while True:      # patches of overhanging skin; crumbs under 1 mm2 carry themselves
    l=np.minimum(lab[ee[:,0]],lab[ee[:,1]]);w=lab.copy();np.minimum.at(w,ee[:,0],l);np.minimum.at(w,ee[:,1],l);np.minimum.at(w,lab[ee[:,0]],l);np.minimum.at(w,lab[ee[:,1]],l);w=w[w]
    if (w==lab).all():break
    lab=w
big=np.bincount(lab,va*ov_,len(P))[lab]>1.
q=np.where(ok&ov_&big&~face)[0];q=q[np.argsort(H[q]+rng.random(len(q))*.3+1.5*np.minimum(vis[q],1))]
alt=np.where(ok&(c>.6)&~face)[0];ka=tree(P[alt])
for i in q.tolist():
    if not near(P[i],(.55 if H[i]<LIFT+1.5 else .75 if H[i]<LIFT+5 else 1.)*(SP+(1-c[i])/.293*2.2)*(1.3 if vis[i]>.35 else 1.)):add(i,'over')
q=np.where(ok&(c>.5)&((vis<.15)|(vis<5)&(ny>.3))&~face)[0];q=q[np.argsort(H[q])]
for i in q[::3].tolist():
    if not near(P[i],AN):add(i,'anchor') if False else (pts.append((i,'anchor')),cell.setdefault(tuple((P[i]//5).astype(int)),[]).append(i))
print('contacts wanted',{k:sum(x[1]==k for x in pts) for k in('start','over','anchor')},'%.0fs'%(time.time()-T0))
az=[np.array((np.cos(t),np.sin(t),0)) for t in np.arange(16)*np.pi/8];dn=np.array((0,0,-1.));nrm=lambda x:x/np.linalg.norm(x);ARM=.33 if LIGHT else .4;con=[];trunk=[];fail=[];arms=[];feet_on=[];knots=[]
# arms: [start, end, what it runs into]; that is ('A', arm), ('T', trunk) or ('P', foot on the part). con: [vertex, joint, joint radius, kind, what it runs into]
def root(q):
    while q[0]=='A':q=arms[q[1]][2]
    return q
def cones(i,slim):
    p=P[i];nv=N[i];r=.27 if slim else ARM;g=.12 if slim else .18 if LIGHT else .25;out=[]
    for L in(2.2,1.6,3.,1.1):
        for d in [nrm(nv*.7+dn*.7),dn,nrm(nv*.3+dn)]+[nrm(dn+a*.6) for a in az[::2]]+[nrm(dn+a) for a in az[::2]]:
            if d[2]>-.6 or d@nv<.25:continue
            j=p+d*L
            if j[2]<RAFT+1.:continue
            s=np.linspace(.25,1,8)
            if (dist(p+d*(L*s)[:,None])>np.minimum(.12+s*L*.25,r+g)*np.minimum(1,s*2)).all():out.append(j)
            if len(out)>=10:return out,r,g
    return out,r,g
def arm(a,b,to):
    arms.append([a,b,to]);m=len(arms)-1;l=np.linalg.norm(b-a)
    for s in np.arange(0,max(l-.5,.1),1.2):knots.append((*(a+(b-a)*s/l),m))
    return('A',m)
def done(i,j,r,kind,to):
    con.append([i,j,r,kind,to]);q=root(to)
    if q[0]=='T':trunk[q[1]][4]+=1
    return True
MAXT=12 if LIGHT else 6
def on_arm(i,cs,r,g,kind,far):
    """a twig: run into an arm that already stands close by; short twigs keep thin tips stiff"""
    if not knots:return False
    X=np.array(knots)
    for j in cs[:6]:
        w=np.hypot(X[:,0]-j[0],X[:,1]-j[1]);d=np.linalg.norm(X[:,:3]-j,axis=1);o=np.where((d<far)&(X[:,2]<=j[2]-np.maximum(w,.3)))[0]
        for m in o[np.argsort(d[o])[:6]]:
            q=root(('A',int(X[m,3])))
            if q[0]!='T' or trunk[q[1]][4]>=MAXT:continue
            if clear(j,X[m,:3],r+g*.7):return done(i,j,r,kind,arm(j,X[m,:3].copy(),('A',int(X[m,3]))))
    return False
def on_trunk(i,cs,r,g,kind,far):
    if not trunk:return False
    p=P[i];X=np.array([t[:3] for t in trunk]);d=np.hypot(X[:,0]-p[0],X[:,1]-p[1])
    for t in np.argsort(d)[:8]:
        if d[t]>far:break
        if trunk[t][4]>=MAXT:continue
        for j in cs[:8]:
            w=np.hypot(X[t,0]-j[0],X[t,1]-j[1]);z=j[2]-max(w,.4)*1.05
            if z<RAFT+2 or z>X[t,2]-.3:continue
            e=np.array((X[t,0],X[t,1],z))
            if clear(j,e,r+g):return done(i,j,r,kind,arm(j,e,('T',int(t))))
    return False
def place(i,kind,slim=False):
    p=P[i];cs,r,g=cones(i,slim)
    if not cs:return False
    # 1 lean on something that already stands nearby
    if LIGHT and on_arm(i,cs,r,g,kind,3.) or on_trunk(i,cs,r,g,kind,8.5) or LIGHT and on_arm(i,cs,r,g,kind,7.):return True
    # 2 a trunk of its own, straight or after a slanted arm
    R=.5+(.1 if p[2]>40 else 0)+(.1 if p[2]>70 else 0)
    if slim:R=.4
    best=None
    for j in cs:
        if clear(j,np.array((j[0],j[1],RAFT)),R+g):best=(0,j,j);break
    if best is None:
        for j in cs[:10]:
            for tn in(.6,1.):
                for a in az:
                    for l in np.arange(1.5,22,1.5):
                        k=j+a*l+dn*(l/tn)
                        if k[2]<RAFT+1 or (best and l>=best[0]) or not clear(j,k,r+g):break
                        if clear(k,np.array((k[0],k[1],RAFT)),R+g):best=(l,j,k);break
    if best:
        l,j,k=best
        if trunk:      # almost on top of another trunk: run into it instead of growing a wall of posts
            X=np.array([t[:3] for t in trunk]);d=np.hypot(X[:,0]-k[0],X[:,1]-k[1]);t=int(np.argmin(d));z=min(X[t,2]-.3,k[2]-max(d[t],.3)*1.05)
            if d[t]<2.4 and z>RAFT+2 and clear(k,np.array((X[t,0],X[t,1],z)),r+g):
                q=arm(k,np.array((X[t,0],X[t,1],z)),('T',t));return done(i,j,r,kind,arm(j,k,q) if l else q)
        trunk.append([*k,R,0]);q=('T',len(trunk)-1);return done(i,j,r,kind,arm(j,k,q) if l else q)
    if LIGHT and on_trunk(i,cs,r,g,kind,16.):return True
    # 3 stand on a covered, upward facing spot of the part
    for j in cs:
        t=np.arange(0,j[2]-RAFT,.15);q_=j+dn*t[:,None];w=np.where(dist(q_)<.1)[0]
        if len(w)==0 or t[w[0]]<1.5:continue
        hit=q_[w[0]];w_=kc.find(hit)
        if w_[2]>2.2 or not(mv[w_[1]]<.35 or kind=='start'):continue
        b=hit+(0,0,1.2)
        if (dist(j+(b-j)*np.linspace(0,1,12)[:,None])>r*.6).all():feet_on.append((b,hit-(0,0,.1),r,float(mv[w_[1]])));return done(i,j,r,kind,arm(j,b,('P',len(feet_on)-1)))
    return False
rank={'start':0,'over':1,'anchor':2}
for i,kind in sorted(pts,key=lambda x:-P[x[0],2]):      # tall trunks first, lower tips lean on them
    if place(i,kind) or ((kind=='start' or LIGHT) and place(i,kind,True)):continue
    if kind=='start':      # a real start needs its tip close by: try the skin right next to it first
        q_=sorted(ka.find_range(P[i],.45),key=lambda x:x[2])[:40:3]
        if any(place(alt[x[1]],kind,s_) for s_ in(False,True) for x in q_):continue
    q_=[alt[x[1]] for x in ka.find_range(P[i],2.2 if kind!='start' else 1.4)];q_=[q_[k] for k in rng.permutation(len(q_))[:14]]
    if any(place(k,kind) for k in q_) or place(i,kind,True) or any(place(k,kind,True) for k in q_):continue
    if kind!='anchor':fail.append((i,kind))
# ---- load on the tips, layer by layer: peel on the solid area and on sealed pockets (suction), plus the weight that hangs below
hv=.5;l5=P.min(0)-1;n5=np.ceil((P.max(0)+1-l5)/hv).astype(int);S=winding(P,F,l5,hv,n5)>0;par=[];vol=[];lab=np.full(S.shape,-1,np.int32);apar=[];aopen=[];aprev=None;suck=0.;LY=[]
def find(par,i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for k in range(n5[2]):
    a=S[:,:,k];al,na=label(~a);ab=len(apar);apar+=list(range(ab,ab+na));acur=np.where(al>=0,al+ab,-1);aopen+=[False]*na;aopen[acur[0,0]]=True
    if aprev is not None:
        b=(acur>=0)&(aprev>=0)
        for i,j in np.unique(np.c_[acur[b],aprev[b]],axis=0):
            i,j=find(apar,i),find(apar,j)
            if i!=j:apar[j]=i;aopen[i]=aopen[i] or aopen[j]
    aprev=acur
    if not a.any():continue
    L,nl=label(a);base=len(par);par+=list(range(base,base+nl));ar=np.bincount(L[a],minlength=nl)*hv*hv;vol+=(ar*hv).tolist();cur=np.where(a,L+base,-1);lab[:,:,k]=cur
    if k:
        b=a&S[:,:,k-1]
        for i,j in np.unique(np.c_[cur[b],lab[:,:,k-1][b]],axis=0):
            i,j=find(par,i),find(par,j)
            if i!=j:par[i]=j;vol[j]+=vol[i]
    x,y=np.nonzero(a);l_=L[a];sx=np.bincount(l_,x,nl)*hv*hv;sy=np.bincount(l_,y,nl)*hv*hv
    as_=np.bincount(al[al>=0],minlength=na)*hv*hv
    for i in np.nonzero(as_>4)[0]:      # a pocket the resin cannot flow into pulls like solid area on the piece around it
        if aopen[find(apar,int(i)+ab)]:continue
        m=al==i;d=np.zeros_like(m);d[1:]|=m[:-1];d[:-1]|=m[1:];d[:,1:]|=m[:,:-1];d[:,:-1]|=m[:,1:];q=L[d&a]
        if len(q):q=np.bincount(q).argmax();X,Y=np.nonzero(m);ar[q]+=as_[i];sx[q]+=X.sum()*hv*hv;sy[q]+=Y.sum()*hv*hv;suck=max(suck,float(as_[i]))
    pr=np.arange(len(par))
    while (pr!=(q:=np.asarray(par)[pr])).any():pr=q
    rt=pr[base:];LY.append((k,[(int(q),float(ar[rt==q].sum()),sx[rt==q].sum()/ar[rt==q].sum()*hv+l5[0],sy[rt==q].sum()/ar[rt==q].sum()*hv+l5[1],vol[q]*1.08e-5) for q in np.unique(rt)],pr))
sol=np.argwhere(lab>=0);ks=tree(sol*hv+l5);piece=lambda ix:np.array([lab[tuple(sol[ks.find(x)[1]])] for x in (P[ix]-N[ix]*.4).tolist()],int)
ci=lambda:np.array([x[0] for x in con],int);seen=lambda ix:vis[ix]>.35
def stresses(neck):
    """worst stress per tip and the layer it happens in"""
    s=np.zeros(len(con));at=np.zeros(len(con),int);A=np.pi/4*neck**2;w=(0,0,0,0);bare=0.;b0=[]
    for n_,(k,cm,pr) in enumerate(LY):
        on=np.where((CK<=k+1)&(CI<len(pr)))[0];rt=pr[CI[on]];b1=[]
        for q,ar,cx,cy,wt in cm:
            i=on[rt==q];Fz=PEEL*ar+wt
            if not len(i):      # counts from the second layer on: a tip is only felt half a millimetre above the skin
                b1.append(q);bare=max(bare,ar if any(pr[z]==q for z in b0) else 0.);continue
            At=A[i].sum();m=np.array(((CP[i,0]*A[i]).sum(),(CP[i,1]*A[i]).sum()))/At;r=CP[i,:2]-m;J=(r*A[i,None]).T@r+np.eye(2)*At*4.;e=np.array((cx,cy))-m;q_=Fz*(1/At+r@np.linalg.solve(J,e));u=q_>s[i];s[i[u]]=q_[u];at[i[u]]=n_;w=max(w,(float(q_.max()),Fz,len(i),k*hv+l5[2]))
        b0=b1
    return s,at,w,bare
def size(neck,cap):
    for _ in range(14):
        s=stresses(neck)[0];new=np.clip(neck*np.sqrt(np.maximum(s,.01)/(ALLOW*.9)),NMIN,cap);new=np.maximum(new,neck*.93)
        if np.abs(new-neck).max()<.004:break
        neck=new
    neck=np.minimum(np.ceil(neck/STEP-1e-6)*STEP,cap);return neck,*stresses(neck)
def caps(hid=None):
    q=seen([x[0] for x in con]);return np.where(q,NVIS,hid or NMAX)
def state():
    global CP,CK,CI
    ix=ci();n_=len(CI);CP=P[ix];CK=(CP[:,2]-l5[2])/hv;CI=np.r_[CI,piece(ix[n_:])] if n_<len(ix) else CI
CI=np.zeros(0,int);state();neck,s,at,w,bare=size(np.full(len(con),NMIN),caps());n0=len(con);o0=int((s>ALLOW).sum())
# more tips where the load is too high, instead of thicker ones
CA=np.where(ok&(c>.5)&~face)[0]
if len(CA)>25000:CA=np.sort(rng.choice(CA,25000,replace=False))
CAi=piece(CA) if len(CA) else np.zeros(0,int);CAk=(P[CA][:,2]-l5[2])/hv;dead=np.zeros(len(CA),bool);tight=[]
if len(CA):gap=np.min([((P[CA]-x)**2).sum(1) for x in CP],0)**.5
much=lambda:float(np.maximum(s/ALLOW-1,0).sum());hist=[much()]
for rd in range(30):
    if not len(CA) or not (s>ALLOW).any() or (rd>6 and hist[-1]>hist[-7]*.93):break      # done, or more tips no longer help
    added=0;hot={}
    for i in np.where(s>ALLOW)[0]:k,cm,pr=LY[at[i]];hot.setdefault((at[i],int(pr[CI[i]])),[]).append(i)
    for (n_,q),ii in sorted(hot.items()):
        k,cm,pr=LY[n_];m=(CAk<=k+1)&(CAi<len(pr))&~dead&(gap>MINSP);m[m]=pr[CAi[m]]==q;want=int(np.clip(np.ceil((s[ii]/ALLOW-1).sum()),1,14));o=np.where(m)[0]
        if not len(o):continue
        near_=np.min([np.linalg.norm(P[CA[o]]-CP[i],axis=1) for i in ii],0);cost=np.maximum(near_-3,0)*.5-np.minimum(gap[o],3)+(6. if LIGHT else 1.5)*(vis[CA[o]]>.35);tries=0
        while want and tries<25 and np.isfinite(cost).any():
            b=int(cost.argmin());i=CA[o[b]];cost[b]=np.inf;tries+=1
            if place(i,'load') or place(i,'load',True):
                want-=1;added+=1;d=np.linalg.norm(P[CA]-P[i],axis=1);gap=np.minimum(gap,d);cost[gap[o]<=MINSP]=np.inf
            else:dead[o[b]]=True;x=np.linalg.norm(P[CA[o]]-P[i],axis=1)<.5;cost[x]=np.inf
    if not added:break
    state();neck,s,at,w,bare=size(np.r_[neck,np.full(len(con)-len(neck),NMIN)]*.9,caps());hist.append(much())
nl=len(con)-n0
if (s>ALLOW).any():      # nowhere left for another tip: only now thicker ones, on hidden skin
    neck,s,at,w,bare=size(neck,caps(HARD));thick=int((neck>NMAX+1e-6).sum())
else:thick=0
tot=max(sum(PEEL*c_[1]+c_[4] for c_ in cm) for _,cm,_ in LY);wt=max(sum(c_[4] for c_ in cm) for _,cm,_ in LY);A=np.pi/4*neck**2;f_tip=s*A
print('load: hardest layer %.0f N on the whole part (weight %.2f N of it, largest sealed pocket %.0f mm2), %d tips could carry %.0f N | highest tip stress %.1f MPa (layer pull %.1f N on %d tips, height %.0f mm), allowed %.0f'%(tot,wt,suck,len(con),ALLOW*A.sum(),*w,ALLOW))
over=np.where(s>ALLOW)[0];print('tips: %d, %d of them added for load (%d were over the limit before) | over the limit now %d'%(len(con),nl,o0,len(over)),[(round(float(s[i]),1),CP[i].round(1).tolist()) for i in over[np.argsort(-s[over])][:4]] if len(over) else '','| thicker than %.2f mm because no room was left: %d'%(NMAX,thick),'| necks',{round(float(q),3):int((neck==q).sum()) for q in np.unique(neck)},'| largest layer without any tip yet %.1f mm2'%bare)
if len(over):print('PROBLEM tips over the limit: another lean, a smaller or hollow part, or --style strong; more tips here would only build a wall')
# ---- arms and trunks carry the thickness: bending of the arms, buckling of the trunks between their braces
fa_=np.zeros(len(arms));ft=np.zeros(len(trunk))
for x,f_ in zip(con,f_tip):
    q=x[4]
    while q[0]=='A':fa_[q[1]]+=f_;q=arms[q[1]][2]
    if q[0]=='T':ft[q[1]]+=f_
jr=[ARM]*len(arms)
for x in con:
    if x[4][0]=='A':jr[x[4][1]]=x[2]
ra=[]
for (a,b,_),f_,r0 in zip(arms,fa_,jr):
    r1=float(np.clip((2*f_*np.hypot(*(b-a)[:2])/(np.pi*ALLOW))**(1/3),r0,.8));t=np.linspace(0,1,max(3,int(np.linalg.norm(b-a)/.3)))[:,None];D_=dist(a+(b-a)*t)
    while r1>r0 and not (D_>r0+(r1-r0)*t[:,0]+.12).all():r1=max(r0,r1-.05)
    ra.append((r0,r1))
br=[];TR=np.array([t[:4] for t in trunk]);hold=[[RAFT+1.,t[2]] for t in trunk]
for a in range(len(TR)):
    d=np.hypot(TR[:,0]-TR[a,0],TR[:,1]-TR[a,1]);k=0
    for b in np.argsort(d):
        if b==a or d[b]<2.2 or (b<a and (b,a) in [x[:2] for x in br]):continue
        if d[b]>13 or k>=2:break
        k+=1;zt=min(TR[a,2],TR[b,2]);zz=RAFT+3;s_=0
        if b<a:continue
        while zz+d[b]<zt-.5:
            A_1=np.array((*TR[a,:2],zz+(d[b] if s_ else 0)));B_1=np.array((*TR[b,:2],zz+(0 if s_ else d[b])))
            if clear(A_1,B_1,.65):br.append((a,b,A_1,B_1));hold[a].append(A_1[2]);hold[b].append(B_1[2])
            zz+=max(11. if LIGHT else 14.,d[b]+6);s_^=1
def need(t):
    z=np.sort(hold[t]);g=np.diff(z);m=int(g.argmax());return max((64*(.5*ft[t]*max(g[m],1.)**2/(np.pi**2*GREEN))/np.pi)**.25/2,(ft[t]/np.pi/ALLOW)**.5),float(g[m]),float(z[m]+g[m]/2)
for _ in range(4):      # long free stretches: a longer brace to any trunk within reach
    for t in range(len(TR)):
        n_,g_,zm=need(t)
        if n_<=TR[t,3]*1.02:continue
        d=np.hypot(TR[:,0]-TR[t,0],TR[:,1]-TR[t,1]);ok_=False
        for b in np.argsort(d)[1:12]:
            if d[b]>30 or ok_:break
            for dz in(0,-4,4,-8,8):
                for sg_ in(-1,1):
                    za=zm+dz;zb=za+sg_*d[b]*.8
                    if d[b]<1.5 or ok_ or abs(dz)>g_*.35 or zb<RAFT+1.5 or zb>TR[b,2]-.3:continue
                    A_1=np.array((*TR[t,:2],za));B_1=np.array((*TR[b,:2],zb))
                    if clear(A_1,B_1,.6):br.append((t,int(b),A_1,B_1));hold[t].append(za);hold[b].append(zb);ok_=True
weak=[];free=[]
for t,x in enumerate(trunk):
    nd,L,_=need(t);free.append(L);R=float(np.clip(nd,x[3],1.5));top_,bot=np.array(x[:3]),np.array((x[0],x[1],RAFT))
    while R>x[3] and not clear(top_,bot,R+.15):R-=.05
    R=max(R,x[3]);x[3]=R
    if nd>R*1.05:weak.append((round(float(nd/R),1),round(float(x[0])),round(float(x[1]))))
TR=np.array([t[:4] for t in trunk]);print('trunks: %d, %.1f-%.1f mm thick, most load %.1f N, longest stretch without a brace %.0f mm | too weak: %d'%(len(TR),2*TR[:,3].min(),2*TR[:,3].max(),ft.max(),max(free),len(weak)),weak[:4] if weak else '')
# ---- geometry
seg=[(a,b,r0,r1) for (a,b,_),(r0,r1) in zip(arms,ra)]+[(b,c_,r,.18) for b,c_,r,_ in feet_on];ball=[];mark=[]
for (i,j,r,_,_),d in zip(con,neck):
    rb=d/2+BALL;c_=P[i]+N[i]*(rb-DEP);ball.append((c_,rb));seg.append((c_,j,d/2,r));mark.append(2*(rb*rb-(rb-DEP)**2)**.5)
ball+=[(a,r0*1.02) for (a,b,_),(r0,r1) in zip(arms,ra)]+[(b,r1*1.02) for (a,b,_),(r0,r1) in zip(arms,ra)]+[(j,r*1.02) for _,j,r,_,_ in con]+[(np.array(x[:3]),x[3]*1.02) for x in trunk]      # round joints, no notches
for x in TR:seg.append((np.array(x[:3]),np.array((x[0],x[1],RAFT-.3)),x[3],x[3]));seg.append((np.array((x[0],x[1],RAFT-.3)),np.array((x[0],x[1],RAFT+1.)),x[3]+.5,x[3]))
seg+=[(a,b,.35,.35) for _,_,a,b in br];br=len(br);mark=np.array(mark);print('marks on the skin: %.2f-%.2f mm across, median %.2f, together %.1f mm2'%(mark.min(),mark.max(),np.median(mark),(np.pi/4*mark**2).sum()))
def struts(sg,k=10):
    V=[];T=[];t=np.arange(k)*2*np.pi/k;o_=0
    for a,b,ra,rb in sg:
        d=nrm(b-a);x=nrm(np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0)));y=np.cross(d,x);ring=x*np.cos(t)[:,None]+y*np.sin(t)[:,None];V.append(np.concatenate([a+ring*ra,b+ring*rb,[a,b]]))
        for i in range(k):
            j=(i+1)%k;T+=[(o_+i,o_+j,o_+k+j),(o_+i,o_+k+j,o_+k+i),(o_+j,o_+i,o_+2*k),(o_+k+i,o_+k+j,o_+2*k+1)]
        o_+=2*k+2
    return np.concatenate(V),np.array(T)
def balls(bs,k=12,m=7):
    th=np.arange(1,m)*np.pi/m;ph=np.arange(k)*2*np.pi/k;u=np.concatenate([[(0,0,1.)],*[np.stack([np.sin(a)*np.cos(ph),np.sin(a)*np.sin(ph),np.full(k,np.cos(a))],1) for a in th],[(0,0,-1.)]]);f=[];q=lambda a,b:1+a*k+b%k
    for b in range(k):
        f+=[(0,q(0,b),q(0,b+1)),(len(u)-1,q(m-2,b+1),q(m-2,b))]
        for a in range(m-2):f+=[(q(a,b),q(a+1,b),q(a+1,b+1)),(q(a,b),q(a+1,b+1),q(a,b+1))]
    f=np.array(f);return np.concatenate([c_+u*r for c_,r in bs]),np.concatenate([f+i*len(u) for i in range(len(bs))])
sv,sf=struts(seg);bv,bf=balls(ball)
if volume(sv,sf)<0:sf=sf[:,::-1]
if volume(bv,bf)<0:bf=bf[:,::-1]
# raft: one connected hexagon grid with a solid rim; the outer edge slopes under so that a scraper gets below all of it; every trunk stands on a solid pad
G=TR[:,:2];t=np.arange(16)*np.pi/8;q=np.unique(np.concatenate([g_+np.c_[np.cos(t),np.sin(t)]*(x+3.) for g_,x in zip(G,TR[:,3])]).round(4),axis=0);hu=[]
for pt in (q,q[::-1]):      # convex outline around all trunks (anticlockwise)
    ch=[]
    for x in pt:
        while len(ch)>1 and (ch[-1][0]-ch[-2][0])*(x[1]-ch[-2][1])-(ch[-1][1]-ch[-2][1])*(x[0]-ch[-2][0])<=0:ch.pop()
        ch.append(x)
    hu+=ch[:-1]
hu=np.array(hu);hr=.2;l2=np.array((*(hu.min(0)-2),-1.));nr=np.ceil((np.array((*(hu.max(0)+2),RAFT+1))-l2)/hr).astype(int);X=(l2[0]+np.arange(nr[0])*hr)[:,None];Y=(l2[1]+np.arange(nr[1])*hr)[None];rim=np.full(nr[:2],-1e3)
for a,b in zip(hu,np.roll(hu,-1,0)):
    u=(b-a)/np.linalg.norm(b-a);rim=np.maximum(rim,(X-a[0])*u[1]-(Y-a[1])*u[0])
def hexa(x,y,p):      # distance from the nearest cell centre, measured across flats
    d=[]
    for ox,oy in((0,0),(p/2,p*3**.5/2)):
        a=(x-ox+p/2)%p-p/2;b=(y-oy+p*3**.5/2)%(p*3**.5)-p*3**.5/2;d.append(np.maximum(np.abs(a),np.abs(a)/2+np.abs(b)*3**.5/2))
    return np.minimum(*d)
bars=HEX/2-hexa(X-G[:,0].mean(),Y-G[:,1].mean(),HEX)-HBAR/2;fill=np.minimum(bars,-rim-2.)
for g_,x in zip(G,TR[:,3]):
    fill=np.minimum(fill,np.hypot(X-g_[0],Y-g_[1])-x-1.)
    q=np.linspace(0,HEX*.6,30);bar=lambda x_,y_:HEX/2-hexa(np.asarray(x_-G[:,0].mean()),np.asarray(y_-G[:,1].mean()),HEX)-HBAR/2
    if float(bar(*g_))<x+.4:continue      # the pad already overlaps a bar by 0.6 mm or more
    for t in np.arange(3)*2*np.pi/3+np.pi/6:      # a pad in the middle of a cell gets three spokes that end in the bars
        a=np.array((np.cos(t),np.sin(t)));k=np.where(bar(g_[0]+q*a[0],g_[1]+q*a[1])<-.3)[0];s=np.clip((X-g_[0])*a[0]+(Y-g_[1])*a[1],0,q[k[0]] if len(k) else q[-1]);fill=np.minimum(fill,np.hypot(X-g_[0]-s*a[0],Y-g_[1]-s*a[1])-HBAR/2)
d2=np.maximum(rim,fill);Z=l2[2]+np.arange(nr[2])*hr;Q=np.maximum(np.maximum((rim[:,:,None]+.8*(RAFT-np.clip(Z,0,RAFT))[None,None])/1.28,fill[:,:,None]),np.abs(Z-RAFT/2)[None,None]-RAFT/2).astype(f32);gr=vdb.FloatGrid();gr.background=3.;gr.copyFromArray(np.clip(Q/hr,-3,3));rv,rq=gr.convertToQuads(isovalue=0.);rv=rv*hr+l2;rv[np.abs(rv[:,2])<.08,2]=0;rf=np.concatenate([rq[:,[0,1,2]],rq[:,[0,2,3]]]).astype(np.int64)
one=label(d2<-.1)[1]
if one>1:print('PROBLEM the raft is in %d pieces'%one)
print('raft: hexagon grid %.1f mm thick, cells %.0f mm, bars %.1f mm, %d piece(s), %.0f x %.0f mm'%(RAFT,HEX,HBAR,one,*np.ptp(hu,axis=0)))
if volume(rv,rf)<0:rf=rf[:,::-1]
SV=np.concatenate([sv,bv,rv]);SF=np.concatenate([sf,bf+len(sv),rf+len(sv)+len(bv)]).astype(np.int32);ix_=[x[0] for x in con];see=lambda t,m_:sum(vis[i]>t and m_(ny[i]) for i in ix_)
print('tips',len(con),'on',len(trunk),'trunks, braces',br,'| standing on the part',len(feet_on),'(on visible skin %d)'%sum(x[3]>.35 for x in feet_on),'| not reachable:',len(fail),[(k,P[i].round(1).tolist(),*['hangs %.2f'%s_[0] for s_ in st if s_[1]==i]) for i,k in sorted(fail,key=lambda x:x[1]!='start')][:8])
print('marks on visible skin (vis > .35): front',see(.35,lambda y:y<-.3),'side/under',see(.35,lambda y:abs(y)<=.3),'back',see(.35,lambda y:y>.3),'| raft area %.0f mm2'%((d2<0).sum()*hr*hr),'| support %.1f ml, raft %.1f ml of it | whole job %.0f x %.0f x %.0f mm'%(volume(sv,sf)+volume(bv,bf)+volume(rv,rf),volume(rv,rf),*np.ptp(np.concatenate([P,SV]),axis=0)))
con=[(x[0],) for x in con]
kp=tree(P[[x[0] for x in con]]);q=np.where((vis<5)&~hole&ov_&big&~face)[0]
if len(q):q=q[rng.choice(len(q),min(20000,len(q)),replace=False)];dq=np.array([kp.find(x)[2] for x in P[q].tolist()]);print('overhanging skin to nearest contact: median %.1f, 99%% %.1f mm'%(np.median(dq),np.percentile(dq,99)))
b_=os.path.splitext(A_[1])[0];np.savez(b_+'.sup.npz',v=SV,f=SF,con=P[[x[0] for x in con]],lift=LIFT,neck=neck);save(A_[1],np.concatenate([P0+(0,0,LIFT),SV]),np.concatenate([F0,SF+len(P0)]).astype(np.int32),'part with supports, mm');print('time %.0fs'%(time.time()-T0))

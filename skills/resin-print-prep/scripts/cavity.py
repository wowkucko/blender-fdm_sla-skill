"""Finds every inner room of a part, fills the sealed ones and checks whether resin gets out and washing liquid gets in.
-- part.stl [fixed.stl] [--lean 36 --turn -6] [--vis part.vis.npz] [--avoid pegs.json] [--drill] [--fill .5] [--dia 4] [--reach 25] [--px .3]
With only one file it just reports. With fixed.stl sealed voids up to --fill ml are made solid; bigger ones need holes, because filling them costs resin and peel force.
--drill also cuts the suggested holes (diameter --dia). --fill all makes every sealed void solid. --vis keeps new holes on covered skin; --avoid: pegs and sockets [[ax,ay,az,bx,by,bz,r],...].
--lean/--turn: print direction, as for hollow.py. Part coordinates everywhere; new holes go to fixed.drains.json (give it to support.py --avoid).
Rooms are rated by: openings, narrowest way out, what stays inside when the part is held still in the best of 64 positions, and how far a nook lies off the stream
between two openings (--reach mm, a rule of thumb). Geometry only: no viscosity, no surface tension. Openings of 8 mm and more count as open space."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *;import openvdb as vdb
A_,O=args();T0=time.time();V,F=load(A_[0]);out_=A_[1] if len(A_)>1 else None;U=frame(O.get('lean',0),O.get('turn',0))[2];RB=4.;RMIN=1.;REACH=float(O.get('reach',25));DIA=float(O.get('dia',4));FILL=1e9 if O.get('fill')=='all' else float(O.get('fill',.5));avoid=channels(O.get('avoid'))
if O.get('vis'):m_=np.load(O['vis']);KV=tree(m_['p']);VV=np.where(m_['cov'],0,m_['vis'])
k_=np.arange(64)+.5;z_=1-2*k_/64;a_=k_*2.399963;DIR=np.r_[[U],[-U],np.c_[np.sqrt(1-z_*z_)*np.cos(a_),np.sqrt(1-z_*z_)*np.sin(a_),z_]]      # the way down; first: hanging on the plate, second: standing as in the print pose
xyz=lambda p:'(%.0f, %.0f, %.0f)'%tuple(p)
def walk(ok,start,dist,off,limit=10**4):
    """steps from the start voxels through ok (flat arrays), 6 and 26 neighbours in turn: roughly round"""
    dist[start]=0;fr=start;k=0;mk=np.zeros(len(ok),np.int32)
    while len(fr) and k<limit:
        k+=1;q=np.concatenate([fr+o for o in off[k%2]]);q=q[ok[q]];q=q[dist[q]<0];i=np.arange(len(q));mk[q]=i;fr=q[mk[q]==i];dist[fr]=k
    return dist
def rooms(v,f,shift=0.):
    px=float(O.get('px',.3));s=np.ptp(v,axis=0)+2*(RB+2);h=max(px,(s.prod()/4e7)**(1/3));lo=v.min(0)-(RB+2)+h*shift;n=np.ceil(s/h).astype(int)+1;ny,nz=n[1],n[2];w=winding(v,f,lo,h,n);air=(w<=0).ravel();bad=int((w<0).sum());del w
    D=np.abs(dense(level(v,f,lo,h,(RB+.8)/h),n)).ravel()*h;P=lambda i:np.stack(np.unravel_index(i,n),-1)*h+lo;cc=h**3/1000
    n6=np.array([1,-1,nz,-nz,ny*nz,-ny*nz]);n26=np.array([a*ny*nz+b*nz+c for a in(-1,0,1) for b in(-1,0,1) for c in(-1,0,1) if a or b or c]);off=(n26,n6)
    L,nl=label3(air.reshape(n));L=L.ravel();size=np.bincount(L[L>=0],minlength=nl);o0=L[0];R=dict(h=h,lo=lo,n=n,bad=bad*cc,air=air,L=L,P=P,void=[],room=[],D=D)
    for c in np.argsort(-size):
        if c!=o0:R['void'].append(dict(c=int(c),ml=size[c]*cc))
    if nl>1:      # where they are
        i=np.flatnonzero((L>=0)&(L!=o0));g=L[i];q=P(i);m=np.stack([np.bincount(g,q[:,a],nl) for a in range(3)],1)/np.maximum(size,1)[:,None]
        for x in R['void']:x['at']=m[x['c']]
    e=air&(D>=RB)&(L==o0);E,_=label3(e.reshape(n));E=E.ravel();e=E==E[0];del E;d=np.full(len(air),-1,np.int16);d[e]=0;outd=walk(air,np.flatnonzero(e&(D<RB+2*h)),d,off,int(RB/h)+2)>=0;del d,e      # everything a ball of 8 mm sweeps from outside
    R['out']=outd;I=air&~outd&(L==o0);G,ng=label3(I.reshape(n));G=G.ravel();iv=np.flatnonzero(I);gi=G[iv];iv=iv[np.argsort(gi,kind='stable')];sz=np.bincount(gi,minlength=ng);en=np.cumsum(sz)
    for c in np.flatnonzero(sz*cc>.05):
        r=iv[en[c]-sz[c]:en[c]];nb=r[:,None]+n6;mo=outd[nb];wa=~air[nb];ro=mo.sum()/max(1,(mo|wa).sum())
        if ro>.25:continue      # a fold of the outside, not a room
        mv=r[mo.any(1)];g=groups(P(mv),2.01*h);op=[]
        for a in range(g.max()+1):
            j=mv[g==a];dm=2*float(D[j].max())
            if dm>=.8:op.append(dict(v=j,dia=dm,at=P(j).mean(0)))
        op.sort(key=lambda x:-x['dia']);x=dict(v=r,ml=sz[c]*cc,op=op,at=P(r).mean(0));ds=[]
        for q in op[:6]:t=np.full(len(air),-1,np.int16);ds.append(walk(I,q['v'],t,off)[r].astype(f32)*h)
        if not ds:ds=[np.full(len(r),99.,f32)]
        near=np.min(ds,0)
        if near.max()<6:continue      # shallow socket or dimple
        tour=near.copy()
        for a in range(len(op[:6])):
            for b in range(a):
                if op[b]['dia']>=2*RMIN and op[a]['dia']>=2*RMIN:tour=np.minimum(tour,(ds[a]+ds[b]-ds[a][np.isin(r,op[b]['v'],kind='sort')].min())/2)
        x.update(near=float(near.max()),tour=float(tour.max()),nook=P(r[tour.argmax()][None])[0],far=float((tour>REACH).sum()*cc))
        # narrowest way out, and chambers behind a passage under 2 mm
        q=np.stack(np.unravel_index(r,n),-1);a0,a1=q.min(0)-3,q.max(0)+4;s_=tuple(slice(a,b) for a,b in zip(a0,a1));Dc=D.reshape(n)[s_];oc=outd.reshape(n)[s_];mine=(G.reshape(n)[s_]==c)|oc;core=np.unravel_index(np.argmax(np.where(mine&~oc,Dc,-1)),Dc.shape);t0,t1=0.,RB
        for _ in range(6):
            t=(t0+t1)/2;K,_n=label3(mine&(Dc>=t));t0,t1=(t,t1) if K[core]>=0 and (oc&(K==K[core])).any() else (t0,t)
        x['throat']=2*t0;K,nk=label3(mine&(Dc>=RMIN));z=np.bincount(K[K>=0],minlength=nk);free=np.zeros(nk,bool);free[np.unique(K[oc&(K>=0)])]=True;x['cut']=[]
        for a in np.flatnonzero(~free&(z*h**3>2)):i=np.argwhere(K==a);x['cut'].append(dict(ml=z[a]*cc,at=((i+a0)*h+lo).mean(0)))
        # resin that stays when the part is held still: lowest rim on the way to an opening
        k=max(2,int(np.ceil((len(r)/14000)**(1/3))));b=q//k;m=b.max(0)+2;key,j,cn=np.unique((b[:,0]*m[1]+b[:,1])*m[2]+b[:,2],return_inverse=True,return_counts=True);j=j.ravel();N=len(key);pb=np.stack([np.bincount(j,p_,N) for p_ in P(r).T],1)/cn[:,None];bid=np.full(len(air),-1,np.int32);bid[r]=j;nt=np.full((N+1,6),N,np.int32)
        for a in range(6):y=bid[r+n6[a]];ok=(y>=0)&(y!=j);nt[j[ok],a]=y[ok]
        del bid;H=np.r_[-pb@DIR.T,np.full((1,len(DIR)),1e6)].astype(f32);S=np.full(H.shape,1e6,f32)
        for y in op:
            if y['dia']>=1.5:S[np.unique(j[np.isin(r,y['v'],kind='sort')])]=0
        S=np.where(S==0,H,1e6).astype(f32)      # H = height against the pull, S = level the resin must reach to run out
        while True:
            Q=S[nt[:,0]]
            for a in range(1,6):np.minimum(Q,S[nt[:,a]],out=Q)
            Q=np.minimum(S,np.maximum(Q,H));Q[N]=1e6
            if (Q==S).all():break
            S=Q
        left=[]
        for a in range(len(DIR)):
            u_,w_=np.unique(S[:N,a],return_inverse=True);w_=w_.ravel();dep=np.zeros(len(u_));np.maximum.at(dep,w_,S[:N,a]-H[:N,a]);left.append(float((cn*((dep[w_]>1.3*k*h)&(S[:N,a]>H[:N,a]+.01))).sum()*cc))
        a=int(np.argmin(left));x.update(left=left,best=DIR[a],keep=left[a]);R['room'].append(x)
    return R
def verdict(x):
    p=[];big=x['ml']>.3
    if x['cut']:p.append('%d chamber(s) behind a passage under %.0f mm: '%(len(x['cut']),2*RMIN)+', '.join('%.2f ml at %s'%(c['ml'],xyz(c['at'])) for c in x['cut'][:4]))
    if not x['op'] or x['throat']<2*RMIN:p.append('way out only %.1f mm wide'%x['throat'])
    if big and sum(o['dia']>=2*RMIN for o in x['op'])<2:p.append('fewer than two usable openings: no air in while resin runs out, no rinsing through')
    if x['tour']>REACH:p.append('nook %.0f mm off the stream at %s, %.1f ml lie farther than %.0f mm'%(x['tour'],xyz(x['nook']),x['far'],REACH))
    if x['keep']>max(.1,.03*x['ml']):p.append('%.2f ml stay inside even in the best position'%x['keep'])
    return p
def way(d):
    a=[('front','back',1),('right','left',0),('top','bottom',2)];t=['%s %.0f %%'%(n1 if d[i]>0 else n0,100*abs(d[i])) for n0,n1,i in((('front','back',1)),(('left','right',0)),(('bottom','top',2))) if abs(d[i])>.3];return '+'.join(t)
def report(R,sh):
    pr=0;vo=R['void'];print('grid %.2f mm | closed shells: %d outside, %d hollowed out, %d buried in solid'%(R['h'],*sh))
    if R['bad']>.001:pr+=1;print('PROBLEM %.2f ml is inside out: turn those faces round first'%R['bad'])
    if vo:pr+=1;print('PROBLEM sealed voids, resin locked in for ever: %d, together %.2f ml | biggest:'%(len(vo),sum(x['ml'] for x in vo)),', '.join('%.3f ml at %s'%(x['ml'],xyz(x['at'])) for x in vo[:6]))
    else:print('sealed voids: none')
    for i,x in enumerate(R['room']):
        print('room %d: %.1f ml at %s | openings:'%(i+1,x['ml'],xyz(x['at'])),', '.join('%.1f mm at %s'%(o['dia'],xyz(o['at'])) for o in x['op'][:6]) or 'none','| narrowest way out %.1f mm | farthest nook %.0f mm from an opening, %.0f mm off the stream | can stay inside: up to %.2f ml hanging on the plate, %.2f ml held still with the %s side down (the best position)'%(x['throat'],x['near'],x['tour'],x['left'][0],x['keep'],way(x['best'])))
        for t in verdict(x):pr+=1;print('  PROBLEM',t)
    if not R['room']:print('no room with openings under 8 mm')
    return pr
def kinds(v,f,R):
    """per closed shell: 0 outer, 1 hollowed out (turned inwards), 2 buried in solid"""
    e=edges(f);l=union(len(v),e[:,0],e[:,1]);u,s=np.unique(l[f[:,0]],return_inverse=True);s=s.ravel();a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];vol=np.bincount(s,np.einsum('ij,ij->i',a,np.cross(b,c)),len(u));m=(a+b+c)/3;nn=np.cross(b-a,c-a);nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12
    q=np.clip(np.round((m+nn*R['h']-R['lo'])/R['h']).astype(int),0,R['n']-1);ai=R['air'][np.ravel_multi_index(tuple(q.T),R['n'])];op=np.bincount(s,ai,len(u));big=np.bincount(s,minlength=len(u));return s,np.where(vol<0,1,np.where((op==0)&(big>3)&(len(u)>1),2,0)),vol/6000,q
def plug(R,c):
    """closed mesh of one void, reaching about one voxel into the walls but never outside"""
    n=R['n'];i=np.argwhere((R['L']==c).reshape(n));a,b=i.min(0)-4,i.max(0)+5;s=tuple(slice(x,y) for x,y in zip(a,b));m=(R['L'].reshape(n)[s]==c);o=R['air'].reshape(n)[s]&~m
    def g(t):
        r=t.copy()
        for x in range(3):p=[slice(None)]*3;q=[slice(None)]*3;p[x]=slice(1,None);q[x]=slice(None,-1);r[tuple(p)]|=t[tuple(q)];r[tuple(q)]|=t[tuple(p)]
        return r
    m=m|(g(m)&~g(o));k=vdb.FloatGrid();k.background=.5;k.copyFromArray((.5-m).astype(f32));p,q=k.convertToQuads(isovalue=0.);f=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]).astype(np.int32);p=(p+a)*R['h']+R['lo'];return (p,f[:,::-1]) if volume(p,f)<0 else (p,f)
def hole(R,vox,t,old):
    """shortest hidden way from near point t of a room (voxels vox) straight to the outside: [a,b,r]"""
    P=R['P'];p=P(vox);z=np.linalg.norm(p-t,axis=1);j=np.flatnonzero(z<z.min()+12);j=j[np.random.default_rng(2).permutation(len(j))[:700]];p=p[j];tight=5*np.maximum(DIA/2+.3-R['D'][vox[j]],0);best=None
    if R.get('sk') is None:
        n=R['n'];o=np.flatnonzero(R['out']);o=o[(R['D'][o]<1.2*R['h'])];o=o[np.random.default_rng(1).permutation(len(o))[:60000]];R['sp']=P(o);R['sk']=tree(R['sp'])
        R['sv']=np.array([VV[KV.find(x)[1]] for x in R['sp'].tolist()]) if O.get('vis') else np.zeros(len(o))
    for a,w_ in zip(p.tolist(),tight):      # tight: the mouth of the hole must not end in a corner
        for e,i,l in R['sk'].find_n(a,40)[::3]:
            if l>20:break
            e=np.array(e);a=np.array(a);u=(e-a)/max(l,1e-6);s=l+.4*np.linalg.norm(a-t)+15*R['sv'][i]+w_
            if best and s>=best[0] or l<.3:continue
            c=[*a,*e,DIA/2];q=a+(e-a)*np.linspace(0,1,9)[:,None]
            if len(avoid) and inside(q,avoid,DIA/2+1).any() or any(np.linalg.norm(np.array(k[3:6])-e)<DIA+2 for k in old):continue
            best=(s,c,R['sv'][i])
    return best and best[1:]
def plan(R):
    """where holes are missing"""
    C=[]
    for x in R['void']:
        if x['ml']<=FILL:continue
        vx=np.flatnonzero(R['L']==x['c']);p=R['P'](vx)
        for s in(1,-1):C.append((vx,p[np.argmin(s*(p@U))]))      # nearest to the plate first: that one also stops the suction
    for x in R['room']:
        for c in x['cut']:C.append((x['v'],c['at']))
        if not x['cut'] and any(('nook' in t or 'openings' in t or 'way out' in t or 'best position' in t) for t in verdict(x)):C.append((x['v'],x['nook']))
    H=[]
    for vx,t in C:
        y=hole(R,vx,t,H)
        if y:H.append(y[0]);print('suggested hole: %.1f mm at %s, %.1f mm through the wall'%(DIA,xyz(y[0][3:6]),np.linalg.norm(np.array(y[0][:3])-y[0][3:6])),'' if not O.get('vis') else 'on hidden skin' if y[1]<.35 else 'ON VISIBLE SKIN, plug it afterwards')
        else:print('no straight way out within 20 mm near',xyz(t))
    if H and not O.get('vis'):print('no --vis: look yourself whether these spots are hidden')
    return H
def drill(v,f,c):
    a,b=np.array(c[:3]),np.array(c[3:6]);u=(b-a)/np.linalg.norm(b-a);a=a-u*1.;b=b+u*1.5;x=np.cross(u,(1,0,0) if abs(u[0])<.8 else (0,1,0));x/=np.linalg.norm(x);y=np.cross(u,x);t=np.arange(32)*np.pi/16;r=np.outer(np.cos(t),x)*c[6]+np.outer(np.sin(t),y)*c[6];i=np.arange(32);j=(i+1)%32;k=np.arange(1,31)
    return boolean((v,f),(np.r_[a+r,b+r],np.r_[np.c_[i,j,j+32],np.c_[i,j+32,i+32],np.c_[0*k,k+1,k],np.c_[0*k+32,k+32,k+33]].astype(np.int32)),'DIFFERENCE')
R=rooms(V,F);s,K,vol,_=kinds(V,F,R);cnt=[int((K==i).sum()) for i in range(3)];print('==',os.path.basename(A_[0]),'%.1f ml of resin'%((~R['air']).sum()*R['h']**3/1000));pr=report(R,cnt);v,f=V,F;v0=float((~R['air']).sum()*R['h']**3/1000);made=[]
if not out_:plan(R)
else:
    for rd in range(4):
        big=np.array([x['c'] for x in R['void'] if x['ml']>FILL],int);small={x['c'] for x in R['void'] if x['ml']<=FILL};kill=np.zeros(len(K),bool);todo=set(small);C=np.isin(R['L'],list(small)) if small else np.zeros(1,bool)
        _,_,_,q=kinds(v,f,R);lab=R['L'][np.ravel_multi_index(tuple(q.T),R['n'])]
        for k in range(len(K)):
            t=lab[s==k];t=set(t[t>=0].tolist())
            if K[k]==2:kill[k]=True
            elif K[k]==1 and (t<=small if t else abs(vol[k])*1000<2):kill[k]=True;todo-=t      # the void's own wall: without it the place is simply solid
        g=f[~kill[s]];M=[(v,g)]
        # voids between overlapping pieces, or with more than one wall: a plug that overlaps the walls
        left=[c for c in small if c in todo]
        for c in left:M.append(plug(R,c))
        n0=0;vv=[];ff=[]
        for a,b in M:vv.append(a);ff.append(b+n0);n0+=len(a)
        v,f=np.concatenate(vv),np.concatenate(ff).astype(np.int32);u=np.unique(f);mp=np.full(len(v),-1);mp[u]=np.arange(len(u));v,f=v[u],mp[f].astype(np.int32)
        print('round %d: %d sealed void(s) made solid (%d inner walls removed, %d plugs), %d buried shell(s) removed'%(rd+1,len(small),int((kill&(K==1)).sum()),len(left),int((kill&(K==2)).sum())));H=plan(R) if O.get('drill') or rd==0 else [];dr=bool(O.get('drill')) and len(H)>0
        if dr:
            for c in H:v,f=drill(v,f,c);made.append([float(x) for x in c])
        if not (dr or kill.any() or left):break
        R=rooms(v,f,.37);s,K,vol,_=kinds(v,f,R)
        if not R['void'] and not (O.get('drill') and any(verdict(x) for x in R['room'])):break
    save(out_,v,f,'cavities checked, mm');b_=os.path.splitext(out_)[0]
    if made:json.dump(made,open(b_+'.drains.json','w'))
    v,f=load(out_);R=rooms(v,f,.61);_,K,_,_=kinds(v,f,R);print('== after the repair, measured again on a shifted grid: %.1f -> %.1f ml, size %s -> %s'%(v0,(~R['air']).sum()*R['h']**3/1000,np.ptp(V,axis=0).round(2),np.ptp(v,axis=0).round(2)));o_,m_,t_=soundness(v,f)[1:];print('mesh: open edges %d, edges with more than two faces %d, wrongly turned %d'%(o_,m_,t_));pr=report(R,[int((K==i).sum()) for i in range(3)])
print('CAVITIES','OK' if not pr else 'NOT OK, %d problem(s)'%pr,'| time %.0fs'%(time.time()-T0))

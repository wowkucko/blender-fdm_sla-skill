"""Turns a part into its print pose, centred, z=0 on the plate.   -- part.stl out.stl --lean 36 --turn -6 [--vis part.vis.npz]
Writes out.stl, out.pose.json (p' = R p - o) and out.vis.npz."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rlib import *
P,o=args();v,f=load(P[0]);F=frame(o.get('lean',0),o.get('turn',0));p=v@F.T;z=lambda t:np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]]);b=min(np.radians(range(180)),key=lambda t:np.prod(np.ptp((p[::50]@z(t).T)[:,:2],axis=0)));R=z(b)@F;p=v@R.T
if np.ptp(p[:,0])<np.ptp(p[:,1]):R=z(np.pi/2)@R;p=v@R.T
c=np.array([(p[:,0].min()+p[:,0].max())/2,(p[:,1].min()+p[:,1].max())/2,p[:,2].min()]);b=os.path.splitext(P[1])[0];save(P[1],p-c,f,'print pose, mm');json.dump(dict(R=R.tolist(),o=c.tolist()),open(b+'.pose.json','w'))
q=o.get('vis')
if q:m=np.load(q);np.savez(b+'.vis.npz',p=m['p']@R.T-c,n=m['n']@R.T,vis=m['vis'],cov=m['cov'],ny=m['ny'])
print('on the plate %.0f x %.0f, height %.0f mm'%tuple(np.ptp(p,axis=0)))

import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import binom
P='../第二阶段第三十九部分/'
p=pd.read_csv(P+'启动/mask.csv')
v=p[['x','y']].values;x,y=v[126:].T;a,b=v[:126].T
d=84*np.sign(x)
# T55 130us x2, 150us x2; 3 intermediate segments
C=560+np.sqrt(10/np.sqrt(3)/.023186)*(np.sqrt(abs(x-d))[:,None]+np.sqrt(abs(y[:,None]-b))+np.sqrt(abs(d[:,None]-a)))
cam=pd.read_csv(P+'camera.csv')
def optical(eta,bg=3,photons=900):
 row=cam[(cam.eta==eta)&(cam.bg==bg)&(cam.photons==photons)].iloc[0];return row.miss,row['false']
def boot(q=.75,eta=.03,move=.995,hold=.999,pre=.999,post=.999,N=12000,seed=561):
 # pre exposure survival 1 ; post survival after frame2. post also includes cooling
 rng=np.random.default_rng(seed);fn,fp=optical(eta)
 rows=[];gmask=[]
 for i in range(N):
  a=rng.random(192)<q
  seen=rng.random(192)<np.where(a,1-fn,fp)
  t=500+200+40+10+10 # MOT+D1+frame1+magnet/lock+clear
  enough=int(a.sum()>=126);loaded=int(a.sum())
  if seen.sum()<126:
   rows.append((t,loaded,enough,0,0,0,-1,-1,0));continue
  a&=rng.random(192)<pre
  holes=np.where(~seen[:126])[0];side=np.where(seen[126:])[0]
  r,c=linear_sum_assignment(C[side][:,holes])
  t+=5+(C[side[r],holes[c]].sum()+1100*(len(side)-len(holes))+100*len(side))/1000+40
  targets=a[:126].copy()&(rng.random(126)<hold)
  targets[holes[c]]=a[126+side[r]]&(rng.random(len(r))<move)&~a[holes[c]]
  # missed side atoms still there, cleaning successes assumed for seen sites
  extra=(a[126:]&~seen[126:]).sum()
  accepted=(rng.random(126)<np.where(targets,1-fn,fp)).all() and (rng.random(66)>=np.where(a[126:]&~seen[126:],1-fn,fp)).all()
  if accepted:
   t+=20+5 # RPGC and pump/stabilize
   targets&=rng.random(126)<post
   gmask.append(np.packbits(~targets[:98]).tobytes().hex())
  rows.append((t,loaded,enough,1,int(accepted),len(r),98-targets[:98].sum(),126-targets.sum(),extra))
 d=pd.DataFrame(rows,columns='ms loaded enough sorted accepted nmove missing98 missing126 extra'.split())
 ok=d.accepted==1
 return d,gmask,dict(N=N,q=q,eta=eta,move=move,hold=hold,pre=pre,post=post,exact=binom.sf(125,192,q),enough=d.enough.mean(),sorted=d.sorted.mean(),accepted=ok.mean(),true98=(ok&(d.missing98==0)).mean(),true126=(ok&(d.missing126==0)&(d.extra==0)).mean(),attempt_ms=d.ms.mean(),cost=d.ms.sum()/ok.sum() if ok.any() else np.inf,missing=d.loc[ok,'missing98'].mean()/98 if ok.any() else np.nan)
if __name__=='__main__':
 rows=[]
 for name,kw in [('base',{}),('few',{'q':.60}),('dim',{'eta':.01}),('good',{'eta':.04772575,'post':.9999,'pre':.9999,'move':.999,'hold':.9999}),('postloss',{'post':.995}),('middle',{'q':.675})]:
  t,g,z=boot(**kw)
  if name in ['base','postloss','good']:
   pd.DataFrame({'lossbits':g}).to_csv(name+'_mask.csv',index=False)
  t.to_csv(name+'_log.csv.gz',index=False)
  rows.append(dict(case=name,**z))
  print(name,z['accepted'],z['true98'],z['cost'],flush=True)
 pd.DataFrame(rows).to_csv('launch.csv',index=False)


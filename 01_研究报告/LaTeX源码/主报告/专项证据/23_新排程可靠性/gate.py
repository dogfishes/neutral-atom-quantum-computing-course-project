from review import *
from scipy.special import ndtr,ndtri,erf
import numpy as np
pi=np.pi
old=base.parents[1]/'01_原件/新增'
src=(old/'第二阶段第三十八部分/gate/sim.py').read_text(encoding='utf-8-sig')
fit=np.loadtxt(old/'第二阶段第三十一部分/gate/fit.csv',delimiter=',',skiprows=1)[1]
exec(src[src.index('def field'):src.index('def sample')])
Y=np.arange(-256,256,.0625)
exec(src[src.index('def pupil'):src.index('rows=[]',src.index('def pupil'))].replace('25**2','15**2'))
xy={int(r['wire']):(float(r['x']),float(r['y'])) for r in read(plan/'mapping.csv')}
pos=[];d=[]
for r,l in zip([e for e in ev if e['op']=='gate'],ly):
 mob=dict(zip(parse(r['wires']),parse(r['start_xy'])))
 for pair in parse(l['pairs']):
  pos.append([mob.get(j,xy[j]) for j in pair]);d.append([.98945 if j in mob else .45265 for j in pair])
assert len(pos)==169
x,y=np.array(pos).reshape(-1,2).T
sc=omega(x,y,88,.1).reshape(-1,2)
f=fit[-1]/4.6/.42373
B=450*(2/2.5)**6/f
ref=score(sc,n=640,B=B)[0]
print('ratio,scale range,field-only mean/max',f,sc.min(),sc.max(),ref.mean(),ref.max())
def power(t,arm):
 out=1
 for r in read(plan/'dips.csv'):
  if r['arm']!=arm:continue
  s=.144/(2*ndtri(.9));u=t-float(r['center_us']);a=float(r['width_us'])/2
  out*=1-float(r['drop_fraction'])*(ndtr((u+a)/s)-ndtr((u-a)/s))
 return out
for arm,dep in [('SLM',.45265),('AOD',.98945)]:
 t=np.linspace(0,60,60001)
 area=np.trapezoid(1-power(t,arm),t)
 print(arm,area,area*2*pi*4.8759*dep/1000)
for offset in [0,.02,.05,.1]:
 t=30+offset+np.linspace(-.42373/2,.42373/2,4001)
 p=power(t,'SLM')
 assert np.max(abs(p-power(t,'AOD')))<1e-12
 avg=np.trapezoid(p,t)/.42373
 # Duhamel norm <= integrated operator norm of detuning
 bound=2*pi*20.83662*sum(d[0])*.42373*avg
 print('offset us,peak,mean,norm scale',offset,max(p),avg,bound)

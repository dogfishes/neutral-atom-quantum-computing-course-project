import pandas as pd, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
d=Path(__file__).resolve().parent
def old(i):return d.parent/('第二阶段'+i+'部分')
p=pd.read_csv(old('第五十三')/'echo.csv')
win=pd.read_csv(old('第五十二')/'原始奇偶敏感窗.csv')
a=pd.read_csv(old('第三十八')/'traps/swept.csv')
s=pd.read_csv(old('第三十五')/'sites.csv').iloc[:98].set_index('id45')
st=cKDTree(pd.read_csv(old('第三十九')/'启动/mask.csv')[['x','y']].values)
K=2.34e-4*1.380649e-23/6.62607015e-34*1e-3
R=1/0.042/2
pts=[];details=[];wr=[]
for axis in 'XZ':
 g=pd.read_csv(old('第四十五')/'motion'/('a'+axis+'.csv'))
 gates=g[g.resource.isin(['Raman','trap_blank+gate'])]
 seq=p[p.axis==axis].copy()
 seq.center_us=(seq.center_us+np.where(seq.trip>=3,np.where(seq.n<3,110,-110),0)).round(1)
 assert len(seq)==28
 for trip,u in seq.groupby('trip'):
  c=u.center_us.to_numpy()
  for i,j in c.reshape(2,2):
   assert not ((gates.start_us<j+21)&(gates.end_us>i-21)).any()
 for row in win[win.axis==axis].itertuples():
  rem=row.ms*1000-2*sum(max(0,min(j,row.end_us)-max(i,row.start_us)) for i,j in seq.center_us.values.reshape(-1,2))
  wr.append([axis,row.id45,row.ms,rem,(1+np.expm1(2/3)*(rem/3800)**2)**-1.5])
 for r in seq.itertuples():
  gap=np.maximum(gates.start_us-r.center_us,r.center_us-gates.end_us).min()-21
  assert gap>100
  vals=[]
  for dt in np.linspace(-21,21,9):
   time=r.center_us+dt
   u=g[(g.start_us<=time)&(g.end_us>time)].iloc[0]
   kind,_,n=u.action.split()
   block=a[(a.kind==kind)&(a.segment==int(n))].set_index('id')
   f=(time-u.start_us)/(u.end_us-u.start_us)
   f=f**3*(10-15*f+6*f**2)
   xy=(1-f)*block[['x0','y0']].values+f*block[['x1','y1']].values
   pos=s[['x_um','y_um']].copy()
   pos.loc[block.index[block.index!=0]]=xy[block.index!=0]
   pts.extend(pos.values)
   D=.45265*np.exp(-2*st.query(pos.values)[0]**2)+.98945*np.exp(-2*cKDTree(xy).query(pos.values)[0]**2)
   vals.extend(D)
  lo,hi=np.min(vals),np.max(vals)
  delta=(hi-lo)*K/2/1000
  eps=1-np.sin(np.pi/2*np.sqrt(1+(delta/R)**2))**2/(1+(delta/R)**2)
  details.append([axis,r.trip,r.n,r.center_us,r.relative_phase_deg,gap,lo,hi,delta,eps])
D=pd.DataFrame(details,columns='axis trip n center_us phase_deg margin_us min_mK max_mK halfspan_kHz single_detuning_proxy'.split())
D.to_csv(d/'波形核对.csv',index=False,encoding='utf-8-sig')
l,h=D.min_mK.min(),D.max_mK.max()
print('min margin, lo hi, K, halfspan, error',D.margin_us.min(),l,h,K,(h-l)*K/2,D.single_detuning_proxy.max())
print('T70 peak to peak um',np.ptp(pts,axis=0),'B peak axis at1W',np.sqrt(60*10)/.10/299792458*1e6,'uT')
print('nominal shift center Hz',575.15*8.6**2-(l+h)*K/2)
w=pd.DataFrame(wr,columns='axis id45 ms residual_us C38'.split())
print(w.groupby('axis').C38.min())
w.to_csv(d/'敏感窗口.csv',index=False,encoding='utf-8-sig')
for n in [52,53]:
 for q in [2.6548849,2.6416737]:
  nu=3289842*abs(1/(53-3.1311804)**2-1/(n-q)**2)
  print('GHz',n,q,nu,abs(nu-6.835))



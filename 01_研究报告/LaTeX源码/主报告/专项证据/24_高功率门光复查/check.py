import sys
from pathlib import Path
D0=Path(__file__).resolve().parent
src=next(D0.parent.glob('13_*'))
sys.path.insert(0,str(src))
from exp import *
print(P)
masks=z.make_own_bare_2site_masks()[0],z.make_exact_d3_34site_masks()[0],np.load(r.P09/'a_masks_A3c_LocalPatch3_126Slow.npz')['masks'].astype(bool)
with open(D0/'cz.csv','w',newline='') as f:
 w=csv.writer(f); w.writerow('table p2 axis code sign n bad seed'.split())
 for u,t in enumerate([pool(data()),data()]):
  r._load_sites_table=lambda *a:t
  setup(0,True,0)
  for i,p in enumerate([P[2],.001825,0]):
   gates=[P[0],P[1],p]
   for ax in 'XZ':
    for j,code in enumerate(['bare_compact','d3','d5']):
     mask=masks[j];args=code,ax,ctrl,'mild'
     hp=z.p_hole_prior_for_policy(mask,r.get_code_spec(code,ax)[0])
     if j==1:pre=r.build_d3_fwht_pre_model(*args,*gates,basis='three_diff')
     for sg in [0,1]:
      n=2048;seed=6210000+u*100000+i*10000+j*1000+100*(ax=='X')+sg
      obs,ab,h,d=r.sample_shots(*args,sg,'push5',mask,n,seed,*gates)
      par=d['pz'],d['po'],d['pl'],d['fp'],hp,False
      if j==0:pred=r.decode_bare_observable(obs,seed+77)
      elif j==1:pred=r.decode_d3_exact_ml_soft(obs,code,ax,pre,*par)
      else:pred=r.decode_dem_mwpm_soft(obs,*args,*gates,*par,basis='two')
      w.writerow([u,p,ax,code,sg,n,int((pred^sg).sum()),seed]);f.flush()

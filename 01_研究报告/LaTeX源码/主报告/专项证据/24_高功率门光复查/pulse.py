from pathlib import Path
import sys,json
p=Path('../../01_原件/新增/第二阶段第四十四部分/独立审核').resolve()
sys.path.insert(0,str(p))
import C_sim_rydberg_cz as c
b=json.loads((p/'C_results_cz.json').read_text())['pulses']['c_cz_1']
for a,r in [(275,39500/275),(350,158),(350,210),(350,280),(350,350),(350,460)]:
 ratio=39500/(a*r)
 for seed in [42,43]:
  v=c.evaluate_cz_config('probe',a,r,-6500,b['params'],b['T_ns']*ratio,R_um=2.5,Ta_uK=26,N_MC=64,seed=seed,t_rise_ns=20*ratio)
  print(a,r,round(10*(r/143.64)**2*1.361/1.652,2),round(b['T_ns']*ratio,2),seed,round(125*v['infid_CZ'],4),flush=True)

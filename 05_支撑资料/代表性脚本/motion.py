from pathlib import Path
import os,sys
import pandas as pd
d=Path(__file__).resolve().parent
q=d.parent/'第二阶段第四十三部分'/'联演'
def read(n):return (q/n).read_text(encoding='utf-8-sig')
(d/'motion').mkdir(exist_ok=True);os.chdir(d/'motion')
for axis in 'XZ':
 df=pd.read_csv(q/('v3.5_1_512'+axis+'.csv'))
 dur=(df.end_us-df.start_us)*(1+.4*(df.resource=='transport'))
 df.end_us=dur.cumsum();df.start_us=df.end_us-dur
 df.to_csv('a'+axis+'.csv',index=False)
tag='a';sign=1;count=int(sys.argv[1]);step=float(sys.argv[2]);T0=float(sys.argv[3])
source=read('heat10.py').split('if __name__')[0]
source=source.replace('set_num_threads(6)','set_num_threads(3)').replace('depth=2*fac','depth=.98945*fac').replace('stat-O,blank,','stat-O,blank*(.73555-(.73555-.45265)*fac if kind else .73555),').replace('0,1,r.start_us','0,.73555,r.start_us').replace('>=.001*K/h','>=.00073555*K/h').replace('+.001*(1-np','+.00073555*(1-np')
ch=read('chirp.py')
exec(ch[ch.index("source=source.replace"):ch.index("s=Path('pulse.py')")])
# update trap at recapture and during swapped readout
term=(Path.cwd().parents[1]/'第二阶段第四十部分/terminal.py').read_text(encoding='utf-8-sig').split("if __name__")[0]
exec(term.replace('K*.001*math.exp','K*.00073555*math.exp'))
ps=read('pulse.py')
ps=ps[ps.index('from scipy.special'):].replace('calc(.11)','').replace('calc(.24,.3303)','').replace('.26424','.42373').replace('[1,2]','[.45265,.98945]').replace("'release'",'tag').replace('A=propagate','A=curved').replace('(512,6)','(count,6)').replace(',.05)',',step)').replace('K*15e-6','K*T0*1e-6').replace('np.sqrt(.001*K)','np.sqrt(.00073555*K)').replace('g,15,','g,T0,').replace('np.save(g+b','np.save(str(step)+str(T0)+g+b').replace("'erf.csv'","str(step)+'_'+str(T0)+'.csv'").replace('T/n,x/n,y/n,wide/n','T/max(1,n),x/max(1,n),y/max(1,n),wide/max(1,n)')
exec(ps)


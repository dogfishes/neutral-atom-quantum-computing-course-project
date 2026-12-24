from pathlib import Path
import csv,json,math
p=Path(__file__).resolve().parent
def rows(f):
    with f.open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
s=p.parents[1]/'01_原件/新增/第二阶段第四十四部分/独立审核'
d=json.loads((s/'C_results_d1.json').read_text(encoding='utf8'))
print('D1 min %, eps, detuning MHz',min((v,d['scan_2d_eps'][i],d['scan_2d_delta_MHz'][j]) for i,row in enumerate(d['scan_2d_miss_pct']) for j,v in enumerate(row)))
print('gate model',rows(next(p.parent.glob('08_*/gate.csv')))[1])
print('H max infidelity, residual budget, coherent reduction factor',.0005/1.5,.0005/1.5-.00009-.000059,.002395/(.0005/1.5-.00009-.000059))
for arm,a,b,q,m in [('420',275,670,.02701,.05356),('1015',143.64,460,1.361,1.652)]:
    need=q*(b/a)**2
    print(arm,'W, ratio, maximum MHz',need,need/m,a*math.sqrt(m/q))
print('effective MHz at budget, same -6500MHz', math.sqrt(.75)*275*143.64*math.sqrt(.05356/.02701*1.652/1.361)/13000)
print('estimated uK for thermal-only target',4.54*16.08/15.2)
print('blockade ratio proxy',117.9648/17,950/17)
bom=rows(next(p.parent.glob('04_*/器件清单.csv')))
ids='OP-01 OP-02 OP-18 OP-31 S16-03 S18-01 S18-02 S19-01 S19-02 S19-10 F11 S20-04 S21-01 S21-02 S21-03 S22-01 S22-02 S08-01'.split()
sub=[r for r in bom if r['编号'] in ids]
assert set(ids)=={r['编号'] for r in sub}
with (p/'沿用器件索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=bom[0]);w.writeheader();w.writerows(sub)

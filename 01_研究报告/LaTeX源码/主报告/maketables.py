from pathlib import Path
import csv
D=Path(__file__).resolve().parent
def data(glob):
    f,=D.parents[1].glob(glob)
    with f.open(encoding="utf-8-sig",newline="") as fp:return list(csv.DictReader(fp))
def emit(name,lines):
    (D/(name+'.tex')).write_text('\n'.join(lines)+'\n',encoding='utf8')
site=data('01_原件/新增/*三十五部分/sites.csv')
a=[r'\begin{tikzpicture}[x=.049cm,y=.049cm]']
for x in site:
    color=dict(D='ink',X='sea',Z='sun',R='gray')[x['role']]
    a.append(r'\fill[%s] (%s,%s) circle (1.65mm);'%(color,x['x_um'],x['y_um']))
a.extend([r'\draw[thick](-81,-44)--(-57,-44)node[right]{24 $\mu$m};',r'\node[right,ink] at (90,0){A、B 数据，各25};',r'\node[right,sea] at (90,-87){X 辅助 24};',r'\node[right,sun] at (90,-112){Z 辅助 24};',r'\node[right] at (90,-150){储备 28};',r'\end{tikzpicture}'])
emit('sites',a)
z=[]
for tag,label in zip(['base','CZ','meas','H','wait','loss','init'],['全开','关闭 CZ 错误','关闭判读错误','关闭 H 错误','关闭等待相位噪声','关闭缺位与损失','关闭初态错误']):
    a=data('09_收尾/11*/'+tag+'.csv')
    ns=[sum(int(x['bad']) for x in a if x['code']==c) for c in ('bare_compact','d3','d5')]
    assert len(a)==12 and all(int(x['n'])==4096 for x in a)
    z.append(label+'&'+'&'.join('%.2f'%(n/163.84) for n in ns)+'&%+.2f'%((ns[2]-ns[0])/163.84)+r'\\')
emit('effects',z+[r'\bottomrule'])
a=data('09_收尾/16*/B5主表.csv')
for par,stub in [('冻结输入','stock'),('假设改善','better')]:
    z=[]
    for group in ['分组','逐位']:
        for ax in 'XZ':
            values=[float(x['判错率%']) for x in a if (x['参数'],x['读出'],x['基'])==(par,group,ax)]
            assert len(values)==4
            z.append(group+' & '+ax+'&'+'&'.join('%.2f'%v for v in values)+r'\\')
    emit(stub,z+[r'\bottomrule'])

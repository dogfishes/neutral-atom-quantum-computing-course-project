from pathlib import Path
import pandas as pd,numpy as np, json, struct, math,itertools
from scipy.spatial import cKDTree
d=Path(__file__).resolve().parent
src=lambda n:d.parent/('第二阶段'+n+'部分')
base=src('第五十');t=src('第五十三')
def save(a,name):a.to_csv(d/(name+'.csv'),encoding='utf-8-sig',index=False)
c=pd.read_csv(src('第五十一')/'整机清单.csv',dtype=str).fillna('').set_index('编号')
a=pd.read_csv(t/'备选微波增量.csv',dtype=str).set_index('编号')
s='S19-01'
def cost():return round(c.预算贡献USD.astype(float).sum(),2)
start=cost()
c.loc[s,['用途','采用配置','预算贡献USD','规格与尺寸或索引','合演核对','本轮处理','T66装配ID']]=['A 路拉曼调制，B 路钟态翻转','R&S SMW200A B120+B220+B13T+2×B10+1×K22',str(111111+55556+5556),'435×192×460 mm。A/B各最高20 GHz，B10各64 Msample。K22仅B路','共同触发和时基，B路内I/Q加脉冲调制，ALC off，独立校准相位、功率和延迟','原111111 + 双路升级55556 + K22规划5556（原机预算5%，非报价）。整套询价，旧B13不重计','S19-01']
c.loc[s,'依据']+=' | https://assets-us-01.kc-usercontent.com/ecb176a6-5a2e-0000-8943-84491e5fc8d1/c3eff83e-6c52-4164-a138-620195c8f445/RS-SMW200A_datasheet.pdf#page=22'
for k,row in a.drop(index=s).iterrows():
 c.loc[k,['专题','用途','采用配置','数量','预算贡献USD','类别','规格与尺寸或索引','依据','合演核对','追溯','取得方式','T66装配ID','本轮处理']]=['微波回波',dict(MW02='B路功放',MW03='磁场沿x',MW04='功放独立电源',MW05='功放到喇叭',MW06='B口到功放',MW07='支架与供电线束')[k],row.iloc[1],'1',row.iloc[3],row.iloc[0],row.iloc[2],row.iloc[-1],'见T70接线及验收','T69→T70',row.iloc[4],k,'冻结']
c.loc['MW02','规格与尺寸或索引']='BN1327 带散热器，散热片图C91.44 D190.50，本体A49.78 B61.72 mm，安装留120×140×200。+15 V，2–8 GHz，7 GHz典型增益35.29 dB'
c.loc['MW02','依据']+=' | https://www.minicircuits.com/WebStore/dashboardPdf?model=ZVE-3W-83%2B#page=6'
c.loc['MW06',['采用配置','规格与尺寸或索引','依据','取得方式']]=['Mini-Circuits CBL-2FT-SMSM+ ×1','0.61m 双SMA公 DC–18GHz，与B口2.92 mm母配接',c.loc['MW05','依据'],'按MW05估算']
c.loc['MW04','规格与尺寸或索引']+='。安装预留230×420×150 mm，15 V独立输出'
c.loc['MW07','规格与尺寸或索引']='6061支架含夹座立柱56×36×308 mm及夹臂52×162×12 mm预留，底面z=-340。电源绞线1.5 m及功放固定角件，按实物孔位加工并留出后端同轴接头通路'
c.loc['MW08']=['微波回波','B路标记回接K22','Pomona 2249-C-24','1','31.01','厂配或产品','50 Ω，BNC双公 RG58，609.6 mm','https://www.tequipment.net/Pomona/2249-C-24/Cables-Misc/','B基带T/M 2至USER 4，先核接收幅度、终端、时延','T70','页面参考价','MW08','增配']
c=c.fillna('').rename(columns={'T66装配ID':'装配ID'})
assert len(c)==410 and cost()==round(start+63840.68+5556+31.01,2)
save(c.reset_index(),'正式器件清单')
save(c.loc[[s]+['MW%02d'%i for i in range(2,9)]].reset_index(),'微波器件及预算')
print('BOM',len(c),start,cost(),cost()-start)
# Central table and adjacent existing equipment counter, mm. Boxes represent reserved envelopes.
df=pd.read_csv(base/'装配坐标.csv').fillna('')
new={'MW03':[0,-127,0,27,57,20],'MW07':[0,-233,-186,28,18,154],'MW07-arm':[0,-170,-26,26,81,6],
'MW02':[-228,-443,-240,60,70,100],s:[-655,-952,-244,217.5,230,96],
'MW04':[-242,-928,-265,115,210,75]}
for k,val in new.items():df.loc[len(df)]=[k,*val,0,k,'T70']
save(df,'装配坐标')
B={r.id:(np.array([r.x,r.y,r.z]),np.array([r.rx,r.ry,r.rz]),math.radians(r.yaw)) for r in df.itertuples()}
code=(src('第四十五')/'fit.py').read_text(encoding='utf-8-sig')
exec(code[code.index('def mat'):code.index('log=[]')])
l=[]
exec(code[code.index('for i,j in itertools.combinations'):code.index('df=pd.DataFrame(l,')])
g=pd.DataFrame(l,columns=['a','b','gap'])
save(g,'机械间隙')
print('pairs',len(g),g.gap.min(),g[(g.a.isin(new)|g.b.isin(new))].nsmallest(5,'gap'))
assert g.gap.min()>-1e-6
wires={'MW05':[[-168,-443,-240],[-110,-443,-240],[-57,-440,-200],[-37,-411,-68],[0,-370,15],[0,-314,32],[0,-244,0],[0,-184,0]],
'MW06':[[-534,-722,-235],[-534,-654,-235],[-465,-536,-236],[-369,-443,-240],[-288,-443,-240]],
'MW07dc':[[-220,-1138,-243],[-71,-1176,-230],[-66,-700,-180],[-100,-563,-180],[-164,-544,-217],[-228,-513,-217]],
'MW08':[[-714,-1182,-222],[-714,-1250,-222],[-637,-1275,-220],[-557,-1250,-222],[-557,-1182,-222]]}
ends={'MW05':['MW02','MW03'],'MW06':[s,'MW02'],'MW07dc':['MW04','MW02'],'MW08':[s]}
routes=[]
for k,v in wires.items():
 u=np.array(v,float);L=np.linalg.norm(np.diff(u,axis=0),axis=1).sum()
 stock=dict(MW05=609.6,MW06=609.6,MW07dc=1500,MW08=609.6)[k]
 pts=np.vstack([np.linspace(x,y,int(np.linalg.norm(y-x))+2) for x,y in zip(u,u[1:])])
 nearest=min((np.linalg.norm(np.maximum(abs((pts-x)@mat(a))-b,0),axis=1).min()-6,i) for i,(x,b,a) in B.items() if i not in ends[k])
 print(k,round(L,1),round(stock-L,1),nearest)
 assert L<stock and nearest[0]>0
 routes.append([k,stock,L,stock-L,*nearest,str(v)])
save(pd.DataFrame(routes,columns='id 线长mm 折线mm 余量mm 至其他盒净距mm 邻近件 坐标mm'.split()),'走线')
# New envelopes vs all existing displayed optical segments
opt=pd.read_csv(base/'通光.csv')
ax=pd.read_csv(base/'光轴.csv')
pos={k:v[0] for k,v in B.items()}
pos.update({r.装配ID:np.array([r.x,r.y,r.z]) for r in ax.itertuples()})
pos['origin']=np.zeros(3)
clear=[]
for r in opt.itertuples():
 x=pos[r.start];y=pos[r.end]
 pts=np.linspace(x,y,int(np.linalg.norm(y-x))+2)
 for k in new:
  m,b,a=B[k]
  clear.append([r.start,r.end,k,np.linalg.norm(np.maximum(abs(pts-m)-b,0),axis=1).min()-r.radius-1])
print('new vs rays',min(x[-1] for x in clear));assert min(x[-1] for x in clear)>0
save(pd.DataFrame(clear,columns=['start','end','box','mm']),'新增通光复查')
old=(src('第四十六')/'mech.py').read_text(encoding='utf-8-sig')
exec(old[old.index('paths=[]',old.index('# cold beams')):old.index('w=[]',old.index('# cold beams'))])
paths+=[('axial',[ -153.52,0,0],[153.52,0,0],12,[])]
for name,x,y,r,ignore in paths:
 pts=np.linspace(x,y,1600)
 for k in new:
  m,b,a=B[k]
  clear.append([name,'beam',k,np.linalg.norm(np.maximum(abs(pts-m)-b,0),axis=1).min()-r-1])
print('all vs new',min(clear,key=lambda j:j[-1]));assert min(x[-1] for x in clear)>0
save(pd.DataFrame(clear,columns=['start','end','box','mm']),'新增通光复查')
# Routing check to coil bundles and between cable centrelines; model short slack separately.
cables={}
for k,v in wires.items():
 u=np.array(v,float)
 pts=np.vstack([np.linspace(x,y,int(np.linalg.norm(y-x))+2) for x,y in zip(u,u[1:])])
 cables[k]=pts
 near=min((cKDTree(c).query(pts)[0].min()-h-7,i) for i,(c,h) in coils.items())
 print('wire vs coil',k,near)
 assert near[0]>0
for i,j in itertools.combinations(cables,2):
 gapwire=cKDTree(cables[i]).query(cables[j])[0].min()-13
 print('wire-wire',i,j,round(gapwire,1))
 assert gapwire>0
# Preserve the original optical model byte buffer; append microwave parts.
blob=(base/'S126-R_T66.glb').read_bytes()
ln=struct.unpack_from('<I',blob,12)[0]
G=json.loads(blob[20:20+ln])
raw=bytearray(blob[28+ln:])
run=(base/'make.py').read_text(encoding='utf-8-sig')
exec(run[run.index('import matplotlib'):run.index('G=dict(')])
colors.update(mw='#067064',cable='#de722f',mount='#344665',air='#30a6bd')
exec(run[run.index('def add('):run.index('for h in colors')])
exec(run[run.index('for h in colors'):run.index('for y in [0,2225]')].replace('in colors.values()', 'in list(colors.values())[-4:]'))
exec(run[run.index('def tubes('):run.index('for k,(pts,h)')])
G['asset']['generator']='S126-R T70'
for k in new:
 if k!='MW03':box(k,*B[k],'mount' if k.startswith('MW07') else 'mw')
box('Existing service bench reserved',[-538,-988,-370],[462,330,30],0,'base')
box('MW03-feed',[0,-162,0],[18,22,11],0,'mw')
for i in [-1,1]:
 for j in [0,1]:
  q=np.array([[i*26,-70,-19],[i*26,-70,19],[i*18,-140,11],[i*18,-140,-11]]) if j==0 else np.array([[-26,-70,i*19],[26,-70,i*19],[18,-140,i*11],[-18,-140,i*11]])
  add('MW03 flare '+str((i,j)),q[[0,1,2,0,2,3]],'mw')
for k,v in wires.items():tubes(k,np.array(v,float),3,'cable')
tubes('MW reference only',np.array([[0.,-70,0],[0.,-11,0]]),1.5,'air')
exec(run[run.index('js=json.dumps'):run.index('plt.rcParams')].replace('T66.glb','T70.glb'))
print('GLB nodes',len(G['nodes']))
# Two sheet assembly record, mm
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image
plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'axes.unicode_minus':False})
with PdfPages(d/'正式装配图.pdf') as pdf:
 fig=plt.figure(figsize=(14,9))

 left=fig.add_axes([.045,.12,.45,.735]);top=fig.add_axes([.55,.53,.415,.32]);side=fig.add_axes([.55,.12,.415,.29])
 for ax,lim,limy,title in [(left,(-1090,600),(-1370,405),'01   主台与仪器台    /    XY'),(top,(-255,255),(-285,68),'02   科学池前方    /    XY'),(side,(-310,52),(-360,80),'03   夹臂与支柱    /    YZ')]:
  ax.set_facecolor('#f3f6fa');ax.set(xlim=lim,ylim=limy,aspect='equal');ax.set_title(title,loc='left',fontsize=11);ax.tick_params(labelsize=8)
  ax.grid(alpha=.12)
  for k,(m,h,ang) in B.items():
   if ax==side:
    if abs(m[0])>h[0]+1:continue
    xy,wh=(m-h)[1:],h[1:]*2
   else:
    if ax==top and abs(m[2])>h[2]+5:continue
    xy,wh=(m-h)[:2],h[:2]*2
   color=('#31425d' if k.startswith('MW07') else '#00796c') if k in new else '#8fa7b9'
   ax.add_patch(Rectangle(xy,*wh,color=color,alpha=.9 if k in new else .38) if ax==side or not ang else Polygon(corners(k)[:,:2],color=color,alpha=.42))
  if ax==left:
   ax.axhline(-600,ls='--',c='#687c89')
   ax.add_patch(Rectangle((-1000,-1318),924,660,fill=False,ls='--',ec='#687c89'))
   for k,txt in [('S19-01','S19-01   /   SMW200A'),('MW02','MW02'),('MW04','MW04')]:
    xx,yy=B[k][0][:2];ax.text(xx,yy,txt,color='white',ha='center',va='center',fontsize=8)
   for k,v in wires.items():
    x,y,z=np.array(v).T;ax.plot(x,y,lw=1.8,color='#bd5b19' if k!='MW07dc' else '#743f83')
   for x,y,txt in [(-400,-628,'MW06'),(-165,-355,'MW05'),(-538,-1260,'MW08'),(-380,-1340,'设备台预留')]:ax.text(x,y,txt,fontsize=8)
  if ax==top:
   ax.plot([0,0],[-70,0],ls='--',color='#cc481a');ax.scatter(0,0,color='#cc481a')
   ax.text(38,-64,'70 mm',fontsize=9);ax.text(38,-138,'MW03',fontsize=9)
   ax.text(38,-239,'MW07',fontsize=9)
  if ax==side:
   for k,(cloud,h) in coils.items():
    for pt in cloud[np.abs(cloud[:,0])<.01]:ax.add_patch(plt.Circle(pt[1:],h,color='#c87527',alpha=.43))
   ax.axhline(-340,c='#738197');ax.text(-183,-155,'支柱与线圈\n净距 ≥ 8.9 mm',fontsize=8)
 fig.text(.045,.936,'S126-R    /    T70      微波搬运保护与整机装配',fontsize=19,color='#183753')
 fig.text(.045,.894,'冻结设计    ·    尺寸单位 mm    ·    绿色为微波件，深蓝为支承，橙线为射频和门控，紫线为直流',fontsize=10)
 fig.text(.045,.035,'坐标原点为原子阵列中心。设备台为实验室既有设施预留。图示安装包络和线缆路径，订货孔位及弯曲半径按到货件复核。',fontsize=9)
 pdf.savefig(fig);fig.savefig(d/'微波装配.png',dpi=160)
 im=Image.open(d/'微波装配.png');im.thumbnail((560,360));im.save(d/'preview.png')
 plt.close(fig)
 fig=plt.figure(figsize=(14,9));ax=fig.add_axes([0,0,1,1]);ax.imshow(Image.open(base/'装配图.png'));ax.axis('off');pdf.savefig(fig);plt.close(fig)


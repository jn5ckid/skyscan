import csv, json, sys, numpy as np, pandas as pd, pvlib, subprocess
epw=sys.argv[1]
rows=list(csv.reader(open(epw)))[8:]
dni=[int(round(float(r[14]))) for r in rows]; dhi=[int(round(float(r[15]))) for r in rows]
lat,lon=37.5045,126.957
# reference rows
ts=[(2026,m,d,h,mi) for (m,d) in [(3,20),(6,21),(9,23),(12,21)] for (h,mi) in [(9,0),(12,30),(15,0)]]+[(2026,12,15,10,0)]
idx=pd.DatetimeIndex([pd.Timestamp(year=y,month=m,day=d,hour=h,minute=mi,tz='Asia/Seoul') for y,m,d,h,mi in ts])
sp=pvlib.solarposition.spa_python(idx,lat,lon,altitude=0,pressure=101325,temperature=12)
ref=[{"t":list(t),"alt":round(float(a),4),"az":round(float(z),4)} for t,a,z in zip(ts,sp.apparent_elevation,sp.azimuth)]
# full-year hourly comparison via node
yi=pd.date_range('2026-01-01 00:30','2026-12-31 23:30',freq='h',tz='Asia/Seoul')
sy=pvlib.solarposition.spa_python(yi,lat,lon,altitude=0,pressure=101325,temperature=12)
ms=yi.tz_convert('UTC').as_unit('ms').asi8.tolist()
import os; js=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'src.html')).read()
fn=js[js.index('const norm='):js.index('const dAng')]+js[js.index('function sunPos'):js.index('const lt2ms')]
open('/tmp/sp.js','w').write("const D2R=Math.PI/180,R2D=180/Math.PI;"+fn+"const ms=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(ms.map(m=>{const s=sunPos(m,%f,%f);return[s.alt,s.az]})))"%(lat,lon))
out=json.loads(subprocess.run(['node','/tmp/sp.js'],input=json.dumps(ms),capture_output=True,text=True,check=True).stdout)
a=np.array(out); up=sy.apparent_elevation.values>0
da=np.abs(a[up,0]-sy.apparent_elevation.values[up]); dz=np.abs((a[up,1]-sy.azimuth.values[up]+180)%360-180)
summary=f"2026년 해가 떠 있는 {up.sum():,}시간 전체(매시 30분) 비교: 고도 최대 {da.max():.3f}°·평균 {da.mean():.4f}°, 방위 최대 {dz.max():.3f}°·평균 {dz.mean():.4f}°. 고도 5° 이상에서는 고도 최대 {da[sy.apparent_elevation.values[up]>5].max():.3f}°."
print(summary)
s=js.replace('__DNI__',','.join(map(str,dni))).replace('__DHI__',','.join(map(str,dhi))).replace('__REF__',json.dumps({"rows":ref,"summary":summary},ensure_ascii=False))

open('index.html','w').write(s)
print(len(s))

"""Read-only comparison of a known straight CAD span with YJK text output."""
from pathlib import Path
import argparse, math
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("file",type=Path)
ap.add_argument("xy",type=float,nargs=4,help="local x1 y1 x2 y2 in mm")
ap.add_argument("--tol",type=float,default=150,help="lateral tolerance in mm")
a=ap.parse_args()
x,y,X,Y=a.xy
length=math.hypot(X-x,Y-y)
if length<=0 or a.tol<0:
    ap.error("invalid span or tolerance")
u,v=(X-x)/length,(Y-y)/length
data=a.file.read_bytes()
try:
    text=data.decode("utf-8-sig")
except UnicodeDecodeError:
    text=data.decode("gb18030")
spans=[]
seen=False
for group in text.split("类型:"):
    lines=group.splitlines()
    if not lines or lines[0].strip() not in ("填充墙","幕墙","承重墙"):
        continue
    seen=True
    for line in lines[2:]:
        if not line.strip():
            continue
        x1,y1,x2,y2=map(float,line.split(",")[1:5])
        if max(abs((i-x)*v-(j-y)*u) for i,j in [(x1,y1),(x2,y2)])>a.tol:
            continue
        if abs((x2-x1)*v-(y2-y1)*u)>0.02*math.hypot(x2-x1,y2-y1):
            continue
        l,r=sorted(((x1-x)*u+(y1-y)*v,(x2-x)*u+(y2-y)*v))
        if min(length,r)>max(0,l):
            spans.append((max(0,l),min(length,r)))
if not seen:
    ap.error("unsupported text layout")
end=covered=0
for l,r in sorted(spans):
    covered+=max(0,r-max(end,l))
    end=max(end,r)
print(f"检索线段 {length:.0f} mm，平行墙线投影覆盖 {covered:.0f} mm，未覆盖 {length-covered:.0f} mm。仅供定位，不能证明房间闭合。")

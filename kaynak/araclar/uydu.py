# Uydu görüntüsü: oyun koordinatı (x, z) çevresinden Esri World Imagery karoları (3×3) indirir, isteğe bağlı çokgen çizer.
# Projeksiyon (stadyumla doğrulandı): lat = 41.105 - z/111100, lon = 29.024 + x/83900  -> işaret = -1
# Kullanım: python3 kaynak/araclar/uydu.py -1 <x> <z> <zoom 18-19> <cikti.jpg> ['[[x,z],...]']
# Gerekenler: Pillow (pip install pillow), server.arcgisonline.com erişimi.
import math, urllib.request, io, sys, json
from PIL import Image, ImageDraw
lat0,lon0,mLat,mLon=41.105,29.024,111100,83900
isaret=float(sys.argv[1]); cx,cz=float(sys.argv[2]),float(sys.argv[3]); Z=int(sys.argv[4]); out=sys.argv[5]
poly=json.loads(sys.argv[6]) if len(sys.argv)>6 else []
toLL=lambda x,z:(lat0 + isaret*z/mLat, lon0 + x/mLon)
n=2**Z
def frac(la,lo): return ((lo+180)/360*n,(1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*n)
fx,fy=frac(*toLL(cx,cz)); tx,ty=int(fx),int(fy)
M=Image.new('RGB',(256*3,256*3))
for dy in (-1,0,1):
    for dx in (-1,0,1):
        u=f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{ty+dy}/{tx+dx}"
        im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read())).convert('RGB')
        M.paste(im,((dx+1)*256,(dy+1)*256))
def px(x,z):
    X,Y=frac(*toLL(x,z)); return ((X-(tx-1))*256,(Y-(ty-1))*256)
if poly: ImageDraw.Draw(M).polygon([px(*p) for p in poly],outline=(255,40,40))
M.save(out); print(out, toLL(cx,cz))

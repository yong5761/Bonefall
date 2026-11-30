import sys; sys.path.insert(0,'.')
from key_split import key
import numpy as np, math, random
from PIL import Image, ImageDraw
a=key('parts/slabs_raw.png').astype(float)
_r,_g,_b=a[...,0],a[...,1],a[...,2]
_m=(_r>80)&(_b>80)&(_g<0.55*np.minimum(_r,_b))
a[_m,3]=0
_d=(a[...,3]>0)&(_r>_g+25)&(_b>_g+25)&(_b>0.6*_r)
a[_d,0]=40;a[_d,1]=22;a[_d,2]=12
from scipy import ndimage as _nd
_al=a[...,3]>0
_holes=_nd.binary_fill_holes(_al)&~_al
a[_holes]=(40,22,12,255)
a[a[...,3]==0,:3]=(40,22,12)
SL={'stone':(74,220,103,1435),'wood':(309,449,103,1433),'ice':(538,724,101,1436),'metal':(779,930,101,1436)}
T=80
def slab(name):
    y0,y1,x0,x1=SL[name]; return a[y0:y1,x0:x1].copy()
def seamless(strip,w,ov):
    out=strip[:, :w].copy()
    t=np.linspace(0,1,ov)[None,:,None]
    out[:, :ov]=strip[:, w:w+ov]*(1-t)+strip[:, :ov]*t
    return out
def make_set(name):
    s=slab(name); H,W=s.shape[:2]
    w=H  # square in raw px
    ov=max(8,w//6)
    mid0=W//2-w//2
    mid=seamless(s[:, mid0:mid0+w+ov],w,ov)
    end=int(w*0.35)
    left=mid.copy(); lseg=s[:, :end]
    tt=np.ones(end); bl=10; tt[end-bl:]=np.linspace(1,0,bl)
    left[:, :end]=lseg*tt[None,:,None]+left[:, :end]*(1-tt[None,:,None])
    right=mid.copy(); rseg=s[:, W-end:]
    tr=np.ones(end); tr[:bl]=np.linspace(0,1,bl)
    right[:, w-end:]=rseg*tr[None,:,None]+right[:, w-end:]*(1-tr[None,:,None])
    single=left.copy(); single[:, w-end:]=right[:, w-end:]
    def fin(arr):
        im=Image.fromarray(np.clip(arr,0,255).astype('uint8'))
        return im.resize((T,T),Image.LANCZOS)
    return [fin(left),fin(mid),fin(right),fin(single)]
def breaking(mid_img,k):
    S=4; im=mid_img.resize((T*S,T*S),Image.LANCZOS); arr=np.array(im)
    rnd=random.Random(7)
    xs=[160+rnd.uniform(-18,18) for _ in range(9)]
    ys=np.linspace(0,320,9)
    split=np.interp(np.arange(320),ys,xs)
    left=arr.copy(); right=arr.copy()
    for y in range(320):
        left[y,int(split[y]):,3]=0; right[y,:int(split[y]),3]=0
    gap=[0,6,18,34][k]; sag=[0,6,16,30][k]; rot=[0,3,8,15][k]
    L=Image.fromarray(left).rotate(-rot,center=(0,0),resample=Image.BICUBIC)
    R=Image.fromarray(right).rotate(rot,center=(320,0),resample=Image.BICUBIC)
    out=Image.new('RGBA',(320,320))
    out.alpha_composite(L,(-gap//2,0) if False else (0,0))
    Ra=Image.new('RGBA',(320,320)); Ra.alpha_composite(R)
    La=Image.new('RGBA',(320,320)); La.alpha_composite(L)
    out=Image.new('RGBA',(320,320))
    out.paste(La,(-gap//2,sag),La); out.paste(Ra,(gap//2,sag),Ra)
    d=ImageDraw.Draw(out)
    pts=[(split[int(y)],y) for y in range(0,320,40)]+[(split[-1],319)]
    if k==0:
        d.line(pts[:5],fill=(35,18,8,255),width=6)
    return out.resize((T,T),Image.LANCZOS)
sets={n:make_set(n) for n in SL}
sheet=Image.new('RGBA',(T*20,T))
order=sets['stone']+sets['wood']+[breaking(sets['wood'][1],k) for k in range(4)]+sets['ice']+sets['metal']
for i,im in enumerate(order): sheet.alpha_composite(im,(i*T,0))
sheet.save('tiles_new.png')
from PIL import ImageEnhance
_rgb=ImageEnhance.Brightness(ImageEnhance.Color(sheet.convert('RGB')).enhance(0.72)).enhance(0.86).convert('RGBA'); _rgb.putalpha(sheet.split()[3]); _rgb.save('tiles_final.png')
# preview: a platform row of 5 + floor
pv=Image.new('RGBA',(T*2*8,T*2*5),(45,38,40,255))
def row(idx_base,n,y):
    for i in range(n):
        f=idx_base+(3 if n==1 else 0 if i==0 else 2 if i==n-1 else 1)
        pv.alpha_composite(sheet.crop((f*T,0,f*T+T,T)).resize((2*T,2*T),Image.NEAREST),(i*2*T,y))
row(0,4,0); row(4,3,160); row(12,5,320); row(16,3,480); row(0,1,640)
for k in range(4): pv.alpha_composite(sheet.crop(((8+k)*T,0,(9+k)*T,T)).resize((2*T,2*T)),(800+k*2*T,640) if 800+k*160<1280 else (0,0))
pv.save('tiles_preview.png')
_fin=Image.open('tiles_final.png')
_out=Image.new('RGBA',_fin.size)
for _i in range(20):
    _t=_fin.crop((_i*80,4,_i*80+80,80)).resize((80,80),Image.LANCZOS)
    _out.paste(_t,(_i*80,0))
_out.save('tiles_final.png')

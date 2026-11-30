import sys; sys.path.insert(0,'..'); sys.path.insert(0,'.')
from key_split import key
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
a=key('../parts/bombs_gpt_raw.png') if False else key('parts/bombs_gpt_raw.png')
lab,n=ndimage.label(a[...,3]>0)
objs=ndimage.find_objects(lab)
balls=[]
for idx in (1,2,3):
    sl=objs[idx-1]
    sub=a[sl].copy(); sub[lab[sl]!=idx,3]=0
    balls.append(sub)
fl_sl=(slice(625,990),slice(630,925))
flame=a[fl_sl].copy()
names=['push','pull','ice']
def analyze(b):
    H,W=b.shape[:2]
    al=b[...,3]>0
    r,g,bb=b[...,0].astype(int),b[...,1].astype(int),b[...,2].astype(int)
    bottom=np.nonzero(al.any(1))[0].max()
    cols=np.nonzero(al[bottom-150])[0]
    cx=(cols.min()+cols.max())/2
    ci=int(cx)
    cap_top=next(y for y in range(H) if al[y,ci-40] and al[y,ci+40])
    cap_bot=cap_top+60
    return cap_top,cap_bot,bottom,cx
def geodesic(mask,seeds):
    dist=np.full(mask.shape,np.inf); from collections import deque
    q=deque()
    for y,x in seeds: dist[y,x]=0; q.append((y,x))
    while q:
        y,x=q.popleft()
        for dy,dx in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            ny,nx=y+dy,x+dx
            if 0<=ny<mask.shape[0] and 0<=nx<mask.shape[1] and mask[ny,nx] and dist[ny,nx]==np.inf:
                dist[ny,nx]=dist[y,x]+1; q.append((ny,nx))
    return dist
FR=100
out={}
flame_img=Image.fromarray(flame.astype('uint8')); flame_img=flame_img.crop(flame_img.getbbox())
for name,b in zip(names,balls):
    cap_top,cap_bot,bottom,cx=analyze(b)
    H,W=b.shape[:2]
    al=b[...,3]>0
    cord=al.copy(); cord[cap_top:]=False
    seeds=[(cap_top-1,x) for x in np.nonzero(cord[cap_top-1])[0]]
    dist=geodesic(cord,seeds)
    L=np.nanmax(np.where(np.isfinite(dist),dist,np.nan))
    ballD=(bottom-cap_bot)*2*0.98  # approx
    width_ball=np.nonzero(al[bottom-150])[0]; 
    d_px=(np.nonzero(al.any(0))[0].max()-np.nonzero(al.any(0))[0].min())
    s=52.0/d_px
    out[name]=dict(b=b,dist=dist,L=L,cap_top=cap_top,cx=cx,bottom=bottom,s=s)
def frame(name,keep,flame_size,bright=0.0,scale=1.0,flick=0.0):
    o=out[name]; b=o['b'].copy()
    m=np.isfinite(o['dist'])&(o['dist']>keep*o['L'])
    b[m,3]=0
    if bright>0:
        b[...,:3]=np.clip(b[...,:3]*(1-bright)+255*bright,0,255)
    im=Image.fromarray(b.astype('uint8'))
    s=o['s']*scale
    W,H=im.size
    im2=im.resize((max(1,round(W*s)),max(1,round(H*s))),Image.LANCZOS)
    canvas=Image.new('RGBA',(FR,FR))
    ox=round(50-o['cx']*s); oy=round(92-o['bottom']*s)
    canvas.alpha_composite(im2,(ox,oy))
    if flame_size>0:
        d=o['dist']; kept=np.isfinite(d)&(d<=keep*o['L'])
        ys,xs=np.nonzero(kept)
        k=np.argmax(d[kept]); tx,ty=xs[k]*s+ox, ys[k]*s+oy
        fs=flame_size/flame_img.size[1]
        f2=flame_img.resize((max(1,round(flame_img.size[0]*fs*(1+0.08*flick))),max(1,round(flame_img.size[1]*fs))),Image.LANCZOS)
        canvas.alpha_composite(f2,(int(tx-f2.size[0]/2),int(ty-f2.size[1]*0.78)))
    return canvas
def hud(name):
    o=out[name]; b=o['b'].copy()
    m=np.isfinite(o['dist']); b[m,3]=0
    im=Image.fromarray(b.astype('uint8')); im=im.crop(im.getbbox())
    s=64.0/im.size[0]; im=im.resize((64,round(im.size[1]*s)),Image.LANCZOS)
    c=Image.new('RGBA',(72,102)); top=102-im.size[1]-2
    d=ImageDraw.Draw(c)
    d.rectangle([33,6,39,top+4],fill=(42,24,16,255)); d.rectangle([34.5,6,37.5,top+4],fill=(205,165,85,255))
    d.ellipse([30,2,42,14],fill=(42,24,16,255)); d.ellipse([32,4,40,12],fill=(225,180,70,255))
    c.alpha_composite(im,(4,top))
    return c
import os; os.makedirs('bombgen/out2',exist_ok=True)
sheet=Image.new('RGBA',(600,100))
for i,nm in enumerate(names):
    for j in range(2):
        sheet.alpha_composite(frame(nm,1.0,22 if j==0 else 17,flick=1 if j else -1),((i*2+j)*100,0))
sheet.save('bombgen/out2/bombs.png')
for nm in names:
    fs=Image.new('RGBA',(1300,100))
    for f in range(13):
        t=f/12
        fs.alpha_composite(frame(nm,1.0-0.85*t,16+14*t,0.0 if f<10 else (f-9)*0.18,1.0 if f<10 else 1+(f-9)*0.03,flick=(f%3)-1),(f*100,0))
    fs.save(f'bombgen/out2/bomb_{nm}_fuse.png')
    hud(nm).save(f'bombgen/out2/ui_bomb_{nm}.png')

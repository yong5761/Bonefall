from PIL import Image, ImageEnhance
import numpy as np, math
import os
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'parts')+os.sep
def key(name):
    im=np.asarray(Image.open(P+name).convert('RGB')).astype(int)
    r,g,b=im[...,0],im[...,1],im[...,2]
    mag=(r>170)&(b>170)&(g<120)
    a=np.where(mag,0,255).astype('uint8')
    # soften edge: pinkish fringe pixels -> darken toward outline
    fringe=(~mag)&(r>150)&(b>120)&(g<110)
    rgb=im.copy(); rgb[fringe]=[70,40,25]
    return Image.fromarray(np.dstack([rgb.astype('uint8'),a]))
def scaled(img,s):
    return img.resize((max(1,int(round(img.width*s))),max(1,int(round(img.height*s)))),Image.LANCZOS)
def place(cv,img,pivot,dest,ang,sy=1.0):
    if sy!=1.0:
        img=img.resize((img.width,max(1,int(img.height*sy))),Image.LANCZOS); pivot=(pivot[0],pivot[1]*sy)
    big=Image.new('RGBA',(img.width*3,img.height*3)); ox,oy=img.width,img.height
    big.paste(img,(ox,oy)); px,py=ox+pivot[0],oy+pivot[1]
    r=big.rotate(ang,center=(px,py),resample=Image.BICUBIC)
    cv.alpha_composite(r,(int(round(dest[0]-px)),int(round(dest[1]-py))))
def rot(p,c,ang):
    a=math.radians(ang); dx,dy=p[0]-c[0],p[1]-c[1]
    return (c[0]+dx*math.cos(a)+dy*math.sin(a), c[1]-dx*math.sin(a)+dy*math.cos(a))
def dark(img,f=0.6): return ImageEnhance.Brightness(img).enhance(f)
def lowest_y(img):
    a=np.asarray(img)[...,3]; ys=np.nonzero(a.max(1)>20)[0]; return ys.max() if len(ys) else 0
def sheet(frames,size):
    out=Image.new('RGBA',(size*len(frames),size))
    for i,f in enumerate(frames): out.alpha_composite(f.resize((size,size),Image.LANCZOS),(i*size,0))
    return out

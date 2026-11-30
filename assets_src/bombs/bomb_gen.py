import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
S=8
OUT=(42,24,16)
rng=np.random.default_rng(3)

def noise(h,w,scale=40,amp=1.0):
    n=rng.random((h//scale+2,w//scale+2))
    im=Image.fromarray((n*255).astype('uint8')).resize((w,h),Image.BICUBIC)
    a=np.array(im).astype(float)/255-0.5
    fine=rng.random((h,w))-0.5
    return a*amp+fine*amp*0.35

def ball_layer(W,H,cx,cy,r,base,kind,bright=0.0):
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    dx=(xx-cx)/r; dy=(yy-cy)/r; d2=dx*dx+dy*dy
    inside=d2<=1
    nz=np.sqrt(np.clip(1-d2,0,1))
    L=np.array([-0.55,-0.6,0.58]); L/=np.linalg.norm(L)
    lam=np.clip(dx*L[0]+dy*L[1]+nz*L[2],0,1)
    base=np.array(base,float)
    tex=noise(H,W,scale=6*S,amp=0.10)
    shade=0.42+0.75*lam+tex
    rim=np.clip((np.sqrt(d2)-0.78)/0.22,0,1)
    shade-=0.25*rim
    col=base[None,None,:]*shade[...,None]
    # specular
    sx,sy=cx-0.38*r,cy-0.42*r
    sd=np.sqrt((xx-sx)**2+(yy-sy)**2)/(0.26*r)
    spec=np.clip(1-sd,0,1)**1.6
    col=col+spec[...,None]*np.array([255,255,255])*0.55
    # bounce light bottom right
    bl=np.clip((dx*0.5+dy*0.8)-0.35,0,1)*np.clip(1-np.sqrt(d2),0,1)*2
    col=col+bl[...,None]*base*0.25
    if kind=='ice':
        facets=noise(H,W,scale=12*S,amp=0.35)
        col=col*(1+0.25*np.sign(facets)[...,None]*0.5)
        frost=np.clip(rng.random((H,W))-0.93,0,1)*12
        col=col+frost[...,None]*255*0.4
    col=col*(1-bright)+255*bright
    a=np.zeros((H,W,4),np.uint8)
    a[...,:3]=np.clip(col,0,255).astype(np.uint8)
    a[...,3]=(inside*255).astype(np.uint8)
    return Image.fromarray(a)

def outline(img,th):
    al=np.array(img)[...,3]>0
    from scipy import ndimage
    dil=ndimage.binary_dilation(al,iterations=th)
    o=np.zeros(al.shape+(4,),np.uint8); o[dil]=(*OUT,255)
    out=Image.fromarray(o); out.alpha_composite(img); return out

def symbol(W,H,cx,cy,r,kind):
    sym=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(sym)
    white=(246,240,228,255)
    if kind in('push','pull'):
        for k in range(4):
            ang=math.radians(45+90*k); ux,uy=math.cos(ang),math.sin(ang)
            if kind=='push':
                tip=0.62; tail=0.18
            else:
                tip=0.16; tail=0.6
            tx,ty=cx+ux*r*tip,cy+uy*r*tip; bx,by=cx+ux*r*tail,cy+uy*r*tail
            d.line([(bx,by),(tx,ty)],fill=white,width=int(0.11*r))
            # head
            hx,hy=(ux,uy) if kind=='push' else (-ux,-uy)
            px,py=-hy,hx
            hl=0.2*r; hw=0.17*r
            p=[(tx+hx*hl*0.35,ty+hy*hl*0.35),(tx-hx*hl+px*hw,ty-hy*hl+py*hw),(tx-hx*hl-px*hw,ty-hy*hl-py*hw)]
            d.polygon(p,fill=white)
    else:
        for k in range(3):
            ang=math.radians(90+60*k); ux,uy=math.cos(ang),math.sin(ang)
            d.line([(cx-ux*r*0.55,cy-uy*r*0.55),(cx+ux*r*0.55,cy+uy*r*0.55)],fill=white,width=int(0.1*r))
            for sgn in(1,-1):
                bx,by=cx+sgn*ux*r*0.36,cy+sgn*uy*r*0.36
                for t in(1,-1):
                    a2=ang+t*math.radians(45)
                    vx,vy=math.cos(a2),math.sin(a2)
                    d.line([(bx,by),(bx+sgn*vx*r*0.17,by+sgn*vy*r*0.17)],fill=white,width=int(0.07*r))
    al=np.array(sym)[...,3]>0
    from scipy import ndimage
    dil=ndimage.binary_dilation(al,iterations=int(0.045*r))
    o=np.zeros(al.shape+(4,),np.uint8); o[dil]=(40,30,40,200)
    base=Image.fromarray(o); base.alpha_composite(sym)
    # shade the symbol by sphere lighting
    return base

def cap(W,H,cx,top,w,h):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    x0,x1=cx-w/2,cx+w/2
    for i in range(int(w)):
        t=i/w; v=0.55+0.6*math.sin(t*math.pi)*(1-0.4*t)
        c=(int(190*v),int(140*v),int(60*v),255)
        d.line([(x0+i,top),(x0+i,top+h)],fill=c)
    d.rectangle([x0,top+h*0.62,x1,top+h*0.78],fill=(110,75,35,255))
    return im

def fuse(W,H,p0,ctrl,p1,length,width):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    pts=[]
    n=60
    for i in range(n+1):
        t=i/n*length
        x=(1-t)**2*p0[0]+2*(1-t)*t*ctrl[0]+t*t*p1[0]
        y=(1-t)**2*p0[1]+2*(1-t)*t*ctrl[1]+t*t*p1[1]
        pts.append((x,y))
    for i in range(len(pts)-1):
        c=(205,170,115,255) if (i//4)%2==0 else (150,110,65,255)
        d.line([pts[i],pts[i+1]],fill=c,width=width)
    for p in pts: d.ellipse([p[0]-width/2,p[1]-width/2,p[0]+width/2,p[1]+width/2],fill=None)
    return im,pts[-1]

def flame(W,H,x,y,size,flick=0):
    im=Image.new('RGBA',(W,H))
    glow=Image.new('RGBA',(W,H)); gd=ImageDraw.Draw(glow)
    R=size*1.6; gd.ellipse([x-R,y-R,x+R,y+R],fill=(255,170,60,110)); glow=glow.filter(ImageFilter.GaussianBlur(size*0.6))
    im.alpha_composite(glow)
    d=ImageDraw.Draw(im)
    def drop(s,col,lift=0.0):
        h=s*1.9; w=s
        top=(x+flick*s*0.25,y-h-lift*s)
        poly=[top]
        for k in range(0,181,15):
            a=math.radians(k); poly.append((x+math.cos(a)*w*0.5*(1) , y-s*0.15+math.sin(a)*w*0.45))
        poly=[top,(x+w*0.5,y-s*0.35)]+[(x+math.cos(math.radians(k))*w*0.5,y-s*0.3+math.sin(math.radians(k))*w*0.5) for k in range(0,181,20)]+[(x-w*0.5,y-s*0.35)]
        d.polygon(poly,fill=col)
    drop(size,(240,110,30,255)); drop(size*0.72,(255,190,50,255)); drop(size*0.42,(255,250,220,255))
    return im

def make_bomb(kind,fuse_len=1.0,flame_size=0.0,bright=0.0,scale=1.0,flick=0,hud=False):
    W=H=100*S
    cx,cy=50*S,66*S; r=25*S*scale
    base={'push':(52,104,205),'pull':(200,48,60),'ice':(150,215,235)}[kind]
    if hud:
        W,H=72*S,102*S; cx,cy=36*S,68*S; r=31*S
    img=Image.new('RGBA',(W,H))
    b=ball_layer(W,H,cx,cy,r,base,kind,bright)
    sym=symbol(W,H,cx,cy+0.04*r,r,kind)
    sa=np.array(sym); ba=np.array(b); sa[...,3]=np.minimum(sa[...,3],ba[...,3]); 
    if bright>0: sa[...,:3]=np.clip(sa[...,:3]*(1-bright)+255*bright,0,255)
    b.alpha_composite(Image.fromarray(sa))
    capw,caph=0.42*r,0.26*r; captop=cy-r-caph*0.55
    c=cap(W,H,cx,captop,capw,caph)
    tip=None
    if hud:
        fz,tip=fuse(W,H,(cx,captop+2*S),(cx,captop-10*S),(cx,6*S),1.0,int(4.2*S))
    elif fuse_len>0:
        fz,tip=fuse(W,H,(cx,captop+2*S),(cx+2*S,captop-14*S),(cx+12*S,captop-26*S),fuse_len,int(4.0*S))
    body=Image.new('RGBA',(W,H))
    if tip is not None: body.alpha_composite(fz)
    body.alpha_composite(c); body.alpha_composite(b)
    body=outline(body,int(3.4*S))
    if hud:
        d=ImageDraw.Draw(body); k=5*S; d.ellipse([cx-k,6*S-k,cx+k,6*S+k],fill=(*OUT,255)); k2=3.6*S; d.ellipse([cx-k2,6*S-k2,cx+k2,6*S+k2],fill=(225,175,70,255))
    if flame_size>0:
        tx,ty=tip if tip is not None else (cx,captop)
        body.alpha_composite(flame(W,H,tx,ty+S,flame_size*S,flick))
    return body.resize((W//S,H//S),Image.LANCZOS)

if __name__=='__main__':
    import os; os.makedirs('out',exist_ok=True)
    kinds=['push','pull','ice']
    sheet=Image.new('RGBA',(600,100))
    for i,k in enumerate(kinds):
        for j in range(2):
            sheet.alpha_composite(make_bomb(k,1.0,8.0 if j==0 else 6.5,flick=(1 if j else -1)),((i*2+j)*100,0))
    sheet.save('out/bombs.png')
    for k in kinds:
        fs=Image.new('RGBA',(1300,100))
        for f in range(13):
            t=f/12
            fl=1.0-0.85*t
            bright=0.0 if f<10 else (f-9)*0.18
            sc=1.0 if f<10 else 1.0+(f-9)*0.03
            fs.alpha_composite(make_bomb(k,fl,6.0+6.0*t,bright,sc,flick=(f%3)-1),(f*100,0))
        fs.save(f'out/bomb_{k}_fuse.png')
        make_bomb(k,hud=True).save(f'out/ui_bomb_{k}.png')

from common import *
import os
OUTDIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets')
OUT=260; GROUND=244
cr=key('cart_body_raw.png'); cbb=cr.getbbox(); cr=cr.crop(cbb)
S=232/cr.width
cart=scaled(cr,S)
HOLES=[((511-cbb[0])*S,(800-cbb[1])*S),((955-cbb[0])*S,(800-cbb[1])*S)]
wr=key('wheel_a_raw.png'); wbb=wr.getbbox(); wr=wr.crop(wbb)
WD=260*S; ws=WD/wr.width
wheel=scaled(wr,ws); WC=((627-wbb[0])*ws,(626-wbb[1])*ws)
def pose(wang,tilt=0,pivot='front',W=700,H=600,ox=230,oy=200):
    cv=Image.new('RGBA',(W,H))
    layer=Image.new('RGBA',(W,H))
    layer.alpha_composite(cart,(ox,oy))
    for hx,hy in HOLES:
        place(layer,wheel,WC,(ox+hx,oy+hy),wang)
    if tilt:
        b=layer.getbbox()
        c=(b[2]-30,b[3]) if pivot=='front' else (b[0]+30,b[3])
        layer=layer.rotate(tilt,center=c,resample=Image.BICUBIC)
    cv.alpha_composite(layer); return cv
def ground(cv,cx):
    a=np.asarray(cv)[...,3]; ys=np.nonzero(a.max(1)>40)[0]; low=ys.max()
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((int(cx-OUT/2),int(low-GROUND),int(cx-OUT/2)+OUT,int(low-GROUND)+OUT))); return fr
b=pose(0).getbbox(); CX=(b[0]+b[2])/2
walk=[ground(pose(-120*i/16),CX).transform((OUT,OUT),Image.AFFINE,(1,0,0,0,1,(1 if i%4<2 else 0)),resample=Image.BICUBIC) for i in range(16)]
col=[]
for i in range(21):
    u=min(1.0,i/10); e=u*u*(3-2*u)
    wob=(1-u)*0 + (4*math.sin(i*0.9)*(1 if i>10 else 0)*0.5)
    cv=pose(-40*i/20*(1-e*0.7),tilt=-24*e+wob); bb2=cv.getbbox()
    col.append(ground(cv,CX*(1-e)+((bb2[0]+bb2[2])/2)*e))
fall=[]
base=pose(0)
bb=base.getbbox(); c=((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)
for i in range(9):
    r=base.rotate(-40*i,center=c,resample=Image.BICUBIC)
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(r.crop((int(c[0]-OUT/2),int(c[1]-OUT/2),int(c[0]-OUT/2)+OUT,int(c[1]-OUT/2)+OUT))); fall.append(fr)
sheet(walk,200).save(OUTDIR+'/cart_walk.png'); sheet(col,200).save(OUTDIR+'/cart_collapse.png'); sheet(fall,200).save(OUTDIR+'/cart_fall.png')
for nm,fs in (('walk',walk),('collapse',col),('fall',fall)):
    e=[i for i,f in enumerate(fs) if (np.asarray(f)[...,3][:,[0,-1]]>0).any() or (np.asarray(f)[...,3][[0,-1],:]>0).any()]
    print(nm,'edge',e)

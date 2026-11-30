from common import *
import os
OUTDIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets')
OUT=200
bodyr=key('bat_body_raw.png'); bb=bodyr.getbbox(); bodyr=bodyr.crop(bb)
wingr=key('bat_wing_raw.png'); wb=wingr.getbbox(); wingr=wingr.crop(wb)
SB=78/bodyr.width
body=scaled(bodyr,SB); BK=(271*SB,233*SB)
SW=SB*0.8
wing=scaled(wingr.transpose(Image.FLIP_LEFT_RIGHT),SW); WK=((wingr.width-53)*SW,376*SW)
fwing=dark(wing,0.55)
def pose(ang,sy=1.0,body_ang=0,far_off=(6,-4),W=600,H=600,bx=None,by=None):
    cv=Image.new('RGBA',(W,H))
    bx=W/2-body.width/2 if bx is None else bx; by=H/2-body.height/2 if by is None else by
    bc=(bx+body.width/2,by+body.height/2)
    k=rot((bx+BK[0],by+BK[1]),bc,body_ang)
    place(cv,fwing,WK,(k[0]+far_off[0],k[1]+far_off[1]),ang*0.85+8+body_ang,sy)
    place(cv,body,(body.width/2,body.height/2),bc,body_ang)
    place(cv,wing,WK,k,ang+body_ang,sy)
    return cv
def crop_center(cv,cx,cy):
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((int(cx-OUT/2),int(cy-OUT/2),int(cx-OUT/2)+OUT,int(cy-OUT/2)+OUT))); return fr
fly=[]
for i in range(12):
    t=2*math.pi*i/12
    ang=-25+50*math.sin(t)
    sy=0.8+0.2*abs(math.cos(t))
    bob=-6*math.sin(t)
    cv=pose(ang,sy)
    fly.append(crop_center(cv,300,300+bob-12))
GROUND=184
col=[]
for i in range(21):
    u=min(1.0,i/12); e=u*u*(3-2*u)
    flail=(1-e)*30*math.sin(i*1.6)
    ang=-60+80*e+flail
    cv=pose(ang,1.0-0.25*e,body_ang=-25*e)
    a=np.asarray(cv)[...,3]; ys=np.nonzero(a.max(1)>40)[0]; low=ys.max()
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((200,int(low-GROUND),400,int(low-GROUND)+OUT))); col.append(fr)
fall=[]
for i in range(9):
    cv=pose(-35+30*math.sin(i*1.9),0.75,body_ang=-40*i)
    b=cv.getbbox(); fall.append(crop_center(cv,(b[0]+b[2])/2,(b[1]+b[3])/2))
sheet(fly,200).save(OUTDIR+'/bat_fly.png'); sheet(col,200).save(OUTDIR+'/bat_collapse.png'); sheet(fall,200).save(OUTDIR+'/bat_fall.png')
for nm,fs in (('fly',fly),('collapse',col),('fall',fall)):
    e=[i for i,f in enumerate(fs) if (np.asarray(f)[...,3][:,[0,-1]]>0).any() or (np.asarray(f)[...,3][[0,-1],:]>0).any()]
    print(nm,'edge',e)

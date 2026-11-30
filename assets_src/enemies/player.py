from common import *
import os
OUTDIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets')
OUT=200; GROUND=184
SB,SL,SA=0.1313,0.0856,0.083
bodyr=key('player_body_raw.png'); body=scaled(bodyr,SB)
ARMK=(440*SB,745*SB); LEGK=[(525*SB,948*SB),(755*SB,948*SB)]
legr=key('player_leg_raw.png'); armr=key('player_arm_raw.png')
def split(img,cy,up_pad,down_pad):
    a=np.asarray(img).copy(); b=a.copy()
    a[int(cy)+up_pad:,:,3]=0; b[:int(cy)-down_pad,:,3]=0
    return Image.fromarray(a),Image.fromarray(b)
lt,ls=split(legr,800,18,40); lt,ls=scaled(lt,SL),scaled(ls,SL)
HIP=(512*SL,410*SL); KNEE=(518*SL,800*SL)
au,af=split(armr,670,16,34); au,af=scaled(au,SA),scaled(af,SA)
SHO=(628*SA,390*SA); ELB=(630*SA,670*SA)
def limb(cv,top,low,P,J,base,a1,a2,d=False):
    if d: top,low=dark(top,0.7),dark(low,0.7)
    j=rot((base[0]+J[0]-P[0],base[1]+J[1]-P[1]),base,a1)
    place(cv,low,J,j,a1+a2); place(cv,top,P,base,a1)
def pose(back_leg=(0,0),front_leg=(0,0),arm=(0,0),body_ang=0,body_dy=0,W=500,H=500,ox=None,oy=None):
    cv=Image.new('RGBA',(W,H))
    ox=W/2-body.width/2 if ox is None else ox; oy=200 if oy is None else oy
    bc=(ox+body.width/2,oy+body.height/2+body_dy)
    def bp(p): return rot((ox+p[0],oy+p[1]+body_dy),bc,body_ang)
    limb(cv,lt,ls,HIP,KNEE,bp(LEGK[0]),back_leg[0]+body_ang,back_leg[1],d=True)
    limb(cv,lt,ls,HIP,KNEE,bp(LEGK[1]),front_leg[0]+body_ang,front_leg[1])
    place(cv,body,(body.width/2,body.height/2),bc,body_ang)
    limb(cv,au,af,SHO,ELB,bp(ARMK),arm[0]+body_ang,arm[1])
    return cv
def ground(cv,cx=250):
    a=np.asarray(cv)[...,3]; ys=np.nonzero(a.max(1)>40)[0]; low=ys.max()
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((int(cx-OUT/2),int(low-GROUND),int(cx-OUT/2)+OUT,int(low-GROUND)+OUT))); return fr
REF=pose(); a=np.asarray(REF)[...,3]; LOW=np.nonzero(a.max(1)>40)[0].max()
def anchored(cv,cx=250):
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((int(cx-OUT/2),int(LOW-GROUND),int(cx-OUT/2)+OUT,int(LOW-GROUND)+OUT))); return fr
def gait(t,amp=24,knee=55):
    return (amp*math.sin(t), -knee*max(0.0,math.cos(t))**1.5)
idle=[]
for i in range(16):
    t=2*math.pi*i/16
    idle.append(ground(pose(back_leg=(-3,0),front_leg=(3,0),arm=(4*math.sin(t),-6),body_dy=1.5*math.sin(t))))
walk=[]
for i in range(16):
    t=2*math.pi*i/16
    walk.append(ground(pose(back_leg=gait(t+math.pi),front_leg=gait(t),arm=(-22*math.sin(t),-15),body_dy=-2*abs(math.sin(t)))))
jump=[]
for i in range(21):
    if i<4:
        e=i/3; jump.append(ground(pose(back_leg=(-25*e,60*e*-1),front_leg=(25*e,-60*e),arm=(-30*e,-20),body_dy=0)))
    elif i<8:
        e=(i-4)/3; jump.append(anchored(pose(back_leg=(-25+20*e,-60+60*e),front_leg=(25-25*e,-60+60*e),arm=(-30-120*e,-10),body_dy=-10*e)))
    elif i<17:
        e=(i-8)/8; s=math.sin(e*math.pi)
        jump.append(anchored(pose(back_leg=(-10+30*s,-40-50*s),front_leg=(30+30*s,-60-40*s),arm=(-150+40*s,-30),body_dy=-10)))
    else:
        e=(i-17)/3; jump.append(anchored(pose(back_leg=(-10*(1-e),-20*(1-e)),front_leg=(15*(1-e),-25*(1-e)),arm=(-110+100*e,-20),body_dy=-10*(1-e))))
plant=[]
for i in range(13):
    if i<5: e=i/4; arm=(-50*e,-60*e)
    elif i<8: e=(i-5)/2; arm=(-50+170*e,-60+60*e)
    else: e=(i-8)/4; arm=(120-120*e,0-10*e)
    lean=4*math.sin(min(1,i/7)*math.pi)
    plant.append(ground(pose(back_leg=(-8,0),front_leg=(10,-10),arm=arm,body_ang=-lean)))
blast=[]
for i in range(21):
    e=i/20; tilt=30*math.sin(min(1,i/6)*math.pi/2)*(1-max(0,(i-12)/8))
    fl=math.sin(i*1.3)
    blast.append(anchored(pose(back_leg=(25+15*fl,-40),front_leg=(40-15*fl,-60),arm=(-140+30*fl,-40),body_ang=tilt,body_dy=-8)))
os.makedirs(OUTDIR,exist_ok=True)
for nm,fs in (('player_idle',idle),('player_walk',walk),('player_jump',jump),('player_plant',plant),('player_blast',blast)):
    sheet(fs,200).save(OUTDIR+'/'+nm+'.png')
    e=[i for i,f in enumerate(fs) if (np.asarray(f)[...,3][:,[0,-1]]>0).any() or (np.asarray(f)[...,3][[0,-1],:]>0).any()]
    print(nm,len(fs),'edge',e)

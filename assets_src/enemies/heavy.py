from common import *
import os
OUTDIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets')
K=0.64
SB,SH,SL=0.195*K,0.18*K,0.115*K
body=scaled(key('heavy_body_raw.png'),SB)
head=scaled(key('heavy_head_raw.png'),SH); HK=(290*SH,675*SH)
legraw=key('heavy_leg_raw.png')
KX,KY=484.5,740
ta=np.asarray(legraw).copy(); ta[int(KY)+10:,:,3]=0
sa=np.asarray(legraw).copy(); sa[:int(KY)-45,:,3]=0
thigh=scaled(Image.fromarray(ta),SL); shin=scaled(Image.fromarray(sa),SL)
HIP=(510*SL,330*SL); KNEE=(KX*SL,KY*SL)
NECK=(1320*SB,420*SB); FL=(1080*SB,790*SB); BL=(485*SB,775*SB)
def leg(cv,hip,ha,ka,d=False):
    th,sh=(dark(thigh),dark(shin)) if d else (thigh,shin)
    k=rot((hip[0]+KNEE[0]-HIP[0],hip[1]+KNEE[1]-HIP[1]),hip,ha)
    place(cv,sh,KNEE,k,ha+ka); place(cv,th,HIP,hip,ha)
def pose(legs,head_ang=15,head_dy=0,body_ang=0,body_dy=0,W=600,H=500,ox=150,oy=150):
    cv=Image.new('RGBA',(W,H))
    bc=(ox+body.width/2,oy+body.height/2+body_dy)
    def bp(p): return rot((ox+p[0],oy+p[1]+body_dy),bc,body_ang)
    f1,f2=bp(FL),bp(BL)
    leg(cv,(f1[0]+8,f1[1]-3),*legs['ffl'],d=True); leg(cv,(f2[0]+8,f2[1]-3),*legs['fbl'],d=True)
    place(cv,body,(body.width/2,body.height/2),bc,body_ang)
    n=bp(NECK); place(cv,head,HK,(n[0],n[1]+head_dy),head_ang)
    leg(cv,f1,*legs['fl']); leg(cv,f2,*legs['bl'])
    return cv
OUT=260; GROUND=244
def frame_from(cv,cx):
    a=np.asarray(cv)[...,3]; ys=np.nonzero(a.max(1)>40)[0]; low=ys.max()
    fr=Image.new('RGBA',(OUT,OUT))
    fr.alpha_composite(cv.crop((int(cx-OUT/2),int(low-GROUND),int(cx-OUT/2)+OUT,int(low-GROUND)+OUT)))
    return fr
def gait(t):
    return (20*math.sin(t), -50*max(0.0,math.cos(t))**1.5)
# center x from neutral pose bbox
neutral=pose({k:(0,0) for k in ('fl','bl','ffl','fbl')})
bb=neutral.getbbox(); CX=(bb[0]+bb[2])/2
walk=[]
for i in range(16):
    t=2*math.pi*i/16
    L={'fl':gait(t),'bl':gait(t+math.pi),'ffl':gait(t+math.pi),'fbl':gait(t)}
    walk.append(frame_from(pose(L,head_ang=15+2*math.sin(2*t)),CX))
col=[]
for i in range(21):
    u=min(1.0,i/14); e=u*u*(3-2*u)
    L={'fl':(70*e,-110*e),'bl':(-70*e,110*e) ,'ffl':(60*e,-100*e),'fbl':(-60*e,100*e)}
    col.append(frame_from(pose(L,head_ang=15-35*e,head_dy=18*e,body_ang=-6*e),CX))
fall=[]
base=pose({'fl':(70,-110),'bl':(-70,110),'ffl':(60,-100),'fbl':(-60,100)},head_ang=-20,head_dy=18,body_ang=-6)
bb=base.getbbox(); c=((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)
for i in range(9):
    fr=Image.new('RGBA',(OUT,OUT))
    r=base.rotate(-25*i,center=c,resample=Image.BICUBIC)
    fr.alpha_composite(r.crop((int(c[0]-OUT/2),int(c[1]-OUT/2),int(c[0]-OUT/2)+OUT,int(c[1]-OUT/2)+OUT)))
    fall.append(fr)
sheet(walk,200).save(OUTDIR+'/heavy_walk.png'); sheet(col,200).save(OUTDIR+'/heavy_collapse.png'); sheet(fall,200).save(OUTDIR+'/heavy_fall.png')
print('done',CX)

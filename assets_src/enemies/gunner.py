from common import *
import os
OUTDIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out_gunner')
OUT=200; GROUND=184
SBD,SH,ST,SL=0.106,0.104,0.064,0.08
from gear import fitted, HELM, BELT
_b,_c=fitted('raptor_body_raw.png','gunner_belt_raw.png',**BELT); _b.alpha_composite(_c)
body=scaled(_b,SBD)
NECK=(1110*SBD,300*SBD); TAILK=(505*SBD,600*SBD); HIPK=(625*SBD,725*SBD)
_h,_hc=fitted('raptor_head_raw.png','gunner_helmet_raw.png',**HELM); _h.alpha_composite(_hc)
head=scaled(_h,SH); HK=(395*SH,630*SH)
tail=scaled(key('raptor_tail_raw.png'),ST); TK=(1095*ST,550*ST)
legr=key('raptor_leg_raw.png')
a=np.asarray(legr).copy(); b=a.copy(); a[770+16:,:,3]=0; b[:770-34,:,3]=0
thigh=scaled(Image.fromarray(a),SL); shin=scaled(Image.fromarray(b),SL)
HIP=(505*SL,470*SL); KNEE=(500*SL,770*SL)
def leg(cv,base,ha,ka,d=False):
    th,sh=(dark(thigh,0.65),dark(shin,0.65)) if d else (thigh,shin)
    k=rot((base[0]+KNEE[0]-HIP[0],base[1]+KNEE[1]-HIP[1]),base,ha)
    place(cv,sh,KNEE,k,ha+ka); place(cv,th,HIP,base,ha)
def pose(near=(0,0),far=(0,0),head_ang=0,tail_ang=0,body_ang=0,body_dy=0,head_dy=0,W=500,H=500,ox=180,oy=200):
    cv=Image.new('RGBA',(W,H))
    bc=(ox+body.width/2,oy+body.height/2+body_dy)
    def bp(p): return rot((ox+p[0],oy+p[1]+body_dy),bc,body_ang)
    h=bp(HIPK)
    leg(cv,(h[0]+5,h[1]-2),far[0]+body_ang,far[1],True)
    place(cv,tail,TK,bp(TAILK),tail_ang+body_ang)
    place(cv,body,(body.width/2,body.height/2),bc,body_ang)
    n=bp(NECK); place(cv,head,HK,(n[0],n[1]+head_dy),head_ang+body_ang)
    leg(cv,h,near[0]+body_ang,near[1])
    return cv
REF=pose(); bb=REF.getbbox(); CX=(bb[0]+bb[2])/2
def ground(cv):
    a=np.asarray(cv)[...,3]; ys=np.nonzero(a.max(1)>40)[0]; low=ys.max()
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(cv.crop((int(CX-OUT/2),int(low-GROUND),int(CX-OUT/2)+OUT,int(low-GROUND)+OUT))); return fr
def gait(t): return (26*math.sin(t), -55*max(0.0,math.cos(t))**1.5)
walk=[]
for i in range(16):
    t=2*math.pi*i/16
    walk.append(ground(pose(near=gait(t),far=gait(t+math.pi),head_ang=3*math.sin(2*t),tail_ang=6*math.sin(t),body_dy=-2*abs(math.sin(t)))))
col=[]
for i in range(21):
    u=min(1.0,i/13); e=u*u*(3-2*u)
    col.append(ground(pose(near=(80*e,-165*e),far=(70*e,-160*e),head_ang=-22*e,head_dy=14*e,tail_ang=-16*e,body_ang=-10*e,body_dy=0)))
fall=[]
base=pose(near=(80,-165),far=(70,-160),head_ang=-22,head_dy=14,tail_ang=-16,body_ang=-10)
bb=base.getbbox(); c=((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)
for i in range(9):
    r=base.rotate(-20*i,center=c,resample=Image.BICUBIC)
    fr=Image.new('RGBA',(OUT,OUT)); fr.alpha_composite(r.crop((int(c[0]-OUT/2),int(c[1]-OUT/2),int(c[0]-OUT/2)+OUT,int(c[1]-OUT/2)+OUT))); fall.append(fr)
os.makedirs(OUTDIR,exist_ok=True)
for nm,fs in (('gunner_walk',walk),('gunner_collapse',col),('gunner_fall',fall)):
    sheet(fs,200).save(OUTDIR+'/'+nm+'.png')
    e=[i for i,f in enumerate(fs) if (np.asarray(f)[...,3][:,[0,-1]]>0).any() or (np.asarray(f)[...,3][[0,-1],:]>0).any()]
    print(nm,len(fs),'edge',e, f'bbox0', fs[0].getbbox())

from common import *
def fitted(base_name,acc_name,s,left,top,rot=0):
    base=key(base_name); acc=key(acc_name); acc=acc.crop(acc.getbbox())
    acc=scaled(acc,s)
    if rot: acc=acc.rotate(rot,expand=True,resample=Image.BICUBIC)
    cv=Image.new('RGBA',base.size); cv.alpha_composite(acc,(left,top)); return base,cv
HELM=dict(s=0.55,left=440,top=272)
BELT=dict(s=0.5,left=615,top=360)
if __name__=='__main__':
    import sys
    for bn,an,p,o in [('raptor_head_raw.png','gunner_helmet_raw.png',HELM,'../g_head.png'),('raptor_body_raw.png','gunner_belt_raw.png',BELT,'../g_body.png')]:
        b,c=fitted(bn,an,**p); bg=Image.new('RGBA',b.size,(60,60,70,255)); bg.alpha_composite(b); bg.alpha_composite(c)
        bb=b.getbbox(); bg.crop((bb[0]-150,bb[1]-300,bb[2]+150,bb[3]+150)).save(o)

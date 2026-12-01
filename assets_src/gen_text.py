import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from scipy import ndimage
F='/mnt/user-data/uploads/project/assets/fonts/Galmuri11.ttf'
STYLES={
 'gold':((255,247,200),(255,196,60),(214,96,20),(255,170,60)),
 'ice':((240,252,255),(140,220,255),(40,120,210),(110,200,255)),
 'red':((255,235,210),(255,120,70),(190,30,30),(255,90,50)),
 'white':((255,255,255),(236,232,225),(170,160,150),(255,220,150)),
}
def make(text,style,scale,out,glow=True):
    top,mid,bot,gl=STYLES[style]
    font=ImageFont.truetype(F,24)
    tmp=Image.new('L',(800,80)); d=ImageDraw.Draw(tmp); d.text((4,4),text,font=font,fill=255)
    a=np.array(tmp)>100
    ys,xs=np.nonzero(a); a=a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    a=np.pad(a,2); a=ndimage.binary_dilation(a,structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
    pad=7
    m=np.pad(a,pad)
    h,w=m.shape
    fill=np.zeros((h,w,4),np.uint8)
    rows=np.nonzero(m.any(1))[0]; r0,r1=rows.min(),rows.max()
    for y in range(h):
        t=min(1,max(0,(y-r0)/max(1,r1-r0)))
        c=[top[i]*(1-t*2)+mid[i]*(t*2) if t<0.5 else mid[i]*(1-(t-0.5)*2)+bot[i]*((t-0.5)*2) for i in range(3)]
        fill[y][m[y]]=[*map(int,c),255]
    hi=m & ~np.roll(m,1,axis=0)
    hi[(r0+r1)//2:]=False
    fill[hi]=[255,255,235,255]
    o1=ndimage.binary_dilation(m,iterations=2,structure=np.ones((3,3)))
    o2=ndimage.binary_dilation(m,iterations=4,structure=np.ones((3,3)))
    base=np.zeros((h,w,4),np.uint8)
    base[o2]=[30,14,8,255]; base[o1&~m]=[70,34,16,255]
    sh=np.zeros((h,w),bool); sh[3:,2:]=o2[:-3,:-2]
    base2=np.zeros((h,w,4),np.uint8); base2[sh]=[0,0,0,200]
    img=Image.fromarray(base2); img.alpha_composite(Image.fromarray(base)); img.alpha_composite(Image.fromarray(fill))
    img=img.resize((w*scale,h*scale),Image.NEAREST)
    if glow:
        G=scale*6
        cv=Image.new('RGBA',(img.width+2*G,img.height+2*G))
        g=Image.new('RGBA',cv.size); al=img.split()[3]
        gl_img=Image.new('RGBA',img.size,(*gl,0)); gl_img.putalpha(al.point(lambda v:150 if v>0 else 0))
        g.paste(gl_img,(G,G)); g=g.filter(ImageFilter.GaussianBlur(G*0.6))
        cv.alpha_composite(g); cv.alpha_composite(img,(G,G)); img=cv
    img.save(out); print(out,img.size)
J=[('STAGE CLEAR','gold',4,'txt_clear.png'),('VICTORY!','gold',5,'txt_victory.png'),
   ('DOUBLE!','ice',3,'txt_double.png'),('TRIPLE!','gold',3,'txt_triple.png'),('MULTI!','red',3,'txt_multi.png'),
   ('OUT!','white',2,'txt_out.png'),('THE END','gold',6,'txt_end.png')]
for t,s,sc,o in J: make(t,s,sc,o)

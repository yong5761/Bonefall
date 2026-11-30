from PIL import Image
import numpy as np
from scipy import ndimage
def key(path):
    im=np.array(Image.open(path).convert('RGBA')).astype(int)
    r,g,b=im[...,0],im[...,1],im[...,2]
    mag=(r>170)&(b>170)&(g<120)
    im[mag,3]=0
    edge=ndimage.binary_dilation(mag,iterations=2)&~mag
    sp=edge&(r>g+50)&(b>g+50)
    m=np.minimum(r,b)
    im[sp,0]=np.minimum(r,g+40)[sp]; im[sp,2]=np.minimum(b,g+60)[sp]
    return im
def crop(im,y0,y1,x0,x1,pad=8):
    sub=im[y0:y1,x0:x1].copy()
    img=Image.fromarray(sub.astype('uint8'))
    bb=img.getbbox(); img=img.crop(bb)
    out=Image.new('RGBA',(img.size[0]+2*pad,img.size[1]+2*pad),(0,0,0,0)); out.paste(img,(pad,pad)); return out

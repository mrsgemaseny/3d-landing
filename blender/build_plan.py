import numpy as np, json
from scipy import ndimage as nd
g=np.load('grid.npy')[80:720,350:840].astype(np.uint8)  # local grid; crop px(2x)/2 = local
H,W=g.shape
wall=np.isin(g,[1,2,3])
# drop thin lines (door leaves, furniture): opening 3x3
wall=nd.binary_opening(wall,structure=np.ones((3,3)))
lab,n=nd.label(wall); sz=nd.sum(wall,lab,range(1,n+1))
wall=np.isin(lab,1+np.where(sz>=60)[0])
def C(x,y): return int(round(x/2)),int(round(y/2))   # crop(2x) coords -> local
def hline(y,x0,x1,gaps=(),t=4):
    y,_=C(0,y)[1],0; a=C(x0,0)[0]; b=C(x1,0)[0]
    for x in range(a,b):
        if any(C(g0,0)[0]<=x<C(g1,0)[0] for g0,g1 in gaps): continue
        wall[y-t//2:y+t-t//2,x]=True
def vline(x,y0,y1,gaps=(),t=4):
    x=C(x,0)[0]; a=C(0,y0)[1]; b=C(0,y1)[1]
    for y in range(a,b):
        if any(C(0,g0)[1]<=y<C(0,g1)[1] for g0,g1 in gaps): continue
        wall[y,x-t//2:x+t-t//2]=True
# partitions from dotted lines (free planning -> sensible default)
vline(345,165,493)                         # bedroom1 | kitchen
hline(493,345,625,gaps=[(372,446)])        # kitchen | corridor, door
vline(335,493,545)                         # wardrobe 2.92 | corridor
hline(810,195,465,gaps=[(208,282),(378,446)])  # corridor | bedroom2, wardrobe 3.28
vline(325,810,970)                         # bedroom2 | wardrobe 3.28
vline(463,810,970)                         # wardrobe 3.28 | entry
hline(140,300,395,t=3); vline(300,18,140,t=3); vline(545,18,140,t=3)
openings={ 'glass_balc':('glass',(298,12,552,40)),
 # kind, crop-coord rect (x0,y0,x1,y1)
 'win_bed1':('window',(122,128,275,160)),
 'win_balc':('balcony',(392,128,545,160)),
 'win_living':('window',(700,22,856,52)),
 'win_bed2':('window',(118,1208,272,1240)),
 'door_entry':('entry',(600,838,632,922)),
}
O={}
for k,(kind,(x0,y0,x1,y1)) in openings.items():
    a,b=C(x0,y0); c,d=C(x1,y1); O[k]=(kind,a,b,c,d)
# interior door headers: 1D closing up to 40 cells
def close1d(m,axis,maxgap=40):
    out=m.copy(); mm=m if axis==1 else m.T; oo=out if axis==1 else out.T
    for i in range(mm.shape[0]):
        idx=np.where(mm[i])[0]
        for p,q in zip(idx[:-1],idx[1:]):
            if 1<q-p<=maxgap: oo[i,p+1:q]=True
    return out
hdr=(close1d(wall,1)|close1d(wall,0))&~wall
# keep only thin header strips (thickness <=16 perpendicular) -> remove filled rooms-ish areas
lab,n=nd.label(hdr)
keep=np.zeros_like(hdr)
for i,sl in enumerate(nd.find_objects(lab),1):
    h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
    if min(h,w)<=16 and max(h,w)>=20 and max(h,w)<=44: keep[lab==i]=True
# remove headers that fall into window/entry openings
for kind,a,b,c,d in O.values(): keep[b:d,a:c]=False
hdr=keep
blk=wall|hdr
for kind,a,b,c,d in O.values(): blk[b:d,a:c]=True
outside=~nd.binary_fill_holes(blk)
lab,n=nd.label(hdr)
for i in range(1,n+1):
    m=lab==i
    ys,xs=np.where(m)
    if (nd.binary_dilation(m,iterations=4)&outside).any() or (abs(xs.mean()-170)<6 and 245<ys.mean()<275):
        wall|=m; hdr&=~m
# interior / floor: block = walls + headers + openings, flood exterior
block=wall|hdr
for kind,a,b,c,d in O.values(): block[b:d,a:c]=True
ext=nd.binary_fill_holes(block)  # inside incl walls
floor=ext&~block
# drop balcony from floor area count but keep as separate region
lab,n=nd.label(floor)
for i in range(1,n+1):
    ys,xs=np.where(lab==i); print(i,len(ys),int(xs.mean()*2),int(ys.mean()*2))
np.savez('plan_masks.npz',wall=wall,hdr=hdr,floor=floor,g=g)
json.dump({k:list(v) for k,v in O.items()},open('openings.json','w'))
from PIL import Image
img=np.full((H,W,3),255,np.uint8); img[floor]=(235,215,170); img[wall]=(40,40,40); img[hdr]=(30,160,60)
for kind,a,b,c,d in O.values(): img[b:d,a:c]=(60,120,240)
Image.fromarray(img).resize((W*2,H*2),Image.NEAREST).save('plan_check.png')

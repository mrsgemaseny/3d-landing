import numpy as np, json
from scipy import ndimage as nd
M=np.load('plan_masks.npz'); wall=M['wall'].copy(); hdr=M['hdr']; floor=M['floor']; g=M['g']
O=json.load(open('openings.json'))
# sanitary boxes (blue) -> walls
blue=nd.binary_opening(g==4,structure=np.ones((2,2))); wall|=blue
wall[270:330,200:262]=False  # '3 / 112,1 m2' badge
S=0.0259
H,W=wall.shape
lab,n=nd.label(floor)
def reg(px,py):
    return lab[int(py/2),int(px/2)]
R={'balcony':reg(418,84),'bath':reg(122,676)}
blk=wall|hdr
for k,v in O.items(): blk[v[2]:v[4],v[1]:v[3]]=True
inside=nd.binary_fill_holes(blk)
bal=nd.binary_dilation(lab==R['balcony'],iterations=3)&inside
bath=nd.binary_dilation(lab==R['bath'],iterations=3)&inside&~bal
shaft=np.isin(lab,[reg(581,94),reg(547,99)])
main=inside&~bal&~bath
def rects(m):
    m=m.copy(); out=[]
    H,W=m.shape
    for y in range(H):
        x=0
        while x<W:
            if m[y,x]:
                x0=x
                while x<W and m[y,x]: x+=1
                y1=y+1
                while y1<H and m[y1,x0:x].all() and (x>=W or not m[y1,x]) and (x0==0 or not m[y1,x0-1]): y1+=1
                m[y:y1,x0:x]=False; out.append((x0,y,x,y1))
            else: x+=1
    return out
ys,xs=np.where(inside); cx=(xs.min()+xs.max())/2; cy=(ys.min()+ys.max())/2
def tr(rs): return [[round((a-cx)*S,4),round(-(d-cy)*S,4),round((c-cx)*S,4),round(-(b-cy)*S,4)] for a,b,c,d in rs]  # x0,y0,x1,y1 in metres (y up)
data={'walls':tr(rects(wall)),'hdr':tr(rects(hdr)),'floor_main':tr(rects(main)),'floor_bath':tr(rects(bath)),
 'floor_bal':tr(rects(bal)),'ceil':tr(rects(inside)),
 'open':{k:[v[0]]+tr([(v[1],v[2],v[3],v[4])])[0] for k,v in O.items()}}
print({k:len(v) for k,v in data.items()})
print('size m', (xs.max()-xs.min())*S, (ys.max()-ys.min())*S)
json.dump(data,open('scene_data.json','w'))

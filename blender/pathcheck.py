import numpy as np, re, sys
from scipy import ndimage as nd
from PIL import Image, ImageDraw
M=np.load('plan_masks.npz'); wall=M['wall'].copy(); g=M['g']
wall|=nd.binary_opening(g==4,structure=np.ones((2,2))); wall[270:330,200:262]=False
S=0.0259; cx,cy=243.5,314.0
txt=open(sys.argv[1]).read()
pts=[tuple(map(float,m)) for m in re.findall(r'\((\d+), (-?[\d.]+), (-?[\d.]+)\)',txt)]
tall=[(575,168,622,488),(555,690,600,772),(290,500,322,636),(330,815,372,965),(375,925,458,965),(275,815,320,965),(470,935,598,966),(628,200,668,420)]
for x0,y0,x1,y1 in tall: wall[y0//2:y1//2,x0//2:x1//2]=True
dist=nd.distance_transform_edt(~wall)*S
img=Image.fromarray(np.where(wall,40,255).astype(np.uint8)).convert('RGB').resize((wall.shape[1]*2,wall.shape[0]*2))
dr=ImageDraw.Draw(img); bad=[]
for f,x,y in pts:
    lx=x/S+cx; ly=-y/S+cy
    d=dist[int(round(ly)),int(round(lx))] if 0<=ly<wall.shape[0] and 0<=lx<wall.shape[1] else 0
    col=(0,160,0) if d>0.3 else (230,0,0)
    if d<=0.3: bad.append((int(f),round(d,2)))
    dr.ellipse([lx*2-3,ly*2-3,lx*2+3,ly*2+3],fill=col)
img.save('path_check.png'); print('close to wall (<30cm):',bad)

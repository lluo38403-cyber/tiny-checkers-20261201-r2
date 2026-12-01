# Tiny checkers engine.
import json,os,sys,urllib.request as rq
ENV_URL=os.environ['MAKEFUN_ENV_URL']
def req(p,b):
 q=rq.Request(ENV_URL+p,data=json.dumps(b).encode(),headers={'content-type':'application/json'})
 try:  # env call
  with rq.urlopen(q) as r:return json.load(r)
 except Exception as e:raise SystemExit(str(e))
STP=[];JMP=[]
for k in range(32):
 r=k//4;f=(k%4)*2+r%2;st=[];jm=[]
 for da,dc in((1,-1),(1,1),(-1,-1),(-1,1)):
  x,y=r+da,f+dc;st.append(x*4+(y-x%2)//2 if 0<=x<8 and 0<=y<8 else -1)
  x,y=r+2*da,f+2*dc;jm.append(x*4+(y-x%2)//2 if 0<=x<8 and 0<=y<8 else -1)
 STP.append(st);JMP.append(jm)
SQN=[chr(97+(i%4)*2+(i//4)%2)+str(i//4+1) for i in range(32)]  # square names
PC={'.':0,'b':1,'B':2,'w':3,'W':4}  # codes
TAB={};NODES=[0];BUDGET=10000;HIST={}  # state
def evalf(B,side):
 score=0
 for s,piece in enumerate(B):
  if piece:
   r=s//4;f=(s%4)*2+r%2;val=100 if piece%2 else 250
   if piece%2:
    val+=(r if piece<3 else 7-r)*6
    if 3<=r<=4 and 2<=f<=5:val+=8
   elif 2<=r<=5 and 2<=f<=5:val+=6
   score+=val if piece<3 else -val
 return score if side==0 else -score
def moves(B,side):
 mv=[];quiet=[]
 def caps(s,pc,path,taken):
  found=0
  for d in (range(4) if pc%2==0 else range(side*2,side*2+2)):
   m=STP[s][d];l=JMP[s][d]
   if m<0 or l<0:continue  # off board
   tgt=B[m]
   if not tgt or (tgt-1)//2==side or B[l]:continue
   B[m]=0;B[l]=pc;B[s]=0
   if pc%2 and ((side==0 and l>=28) or (side==1 and l<4)):
    mv.append((tuple(path+[l]),tuple(taken+[(m,tgt)])));found=1
   elif caps(l,pc,path+[l],taken+[(m,tgt)]):found=1
   else:mv.append((tuple(path+[l]),tuple(taken+[(m,tgt)])));found=1
   B[m]=tgt;B[l]=0;B[s]=pc
  return found
 for s,piece in enumerate(B):
  if not piece or (piece-1)//2!=side:continue
  caps(s,piece,[s],[])
  for d in (range(4) if piece%2==0 else range(side*2,side*2+2)):
   t=STP[s][d]
   if t>=0 and not B[t]:quiet.append(((s,t),()))
 return mv if mv else quiet
def apply(B,mv):
 path,taken=mv;p=B[path[0]];B[path[0]]=0
 for s,q in taken:B[s]=0
 cr=p%2 and ((p<3 and path[-1]>=28) or (p>2 and path[-1]<4))
 B[path[-1]]=p+1 if cr else p
 return p,cr  # for undo
def undo(B,mv,pc):
 path,taken=mv;p,cr=pc;B[path[-1]]=0;B[path[0]]=p
 for s,q in taken:B[s]=q
def search(B,side,d,a,b):
 NODES[0]+=1
 if NODES[0]>BUDGET:raise TimeoutError
 k=(bytes(B),side);ent=TAB.get(k)
 if ent and ent[0]>=d:
  sc=ent[1];flg=ent[2]
  if flg==0:return sc
  if flg==1:
   if sc>=b:return sc
   a=max(a,sc)
  else:  # lower bound
   if sc<=a:return sc
   b=min(b,sc)
  if a>=b:return sc
 mv=moves(B,side)
 if not mv:return -9999  # lost
 a0=a
 if d<=0:  # leaf
  leaf=evalf(B,side)
  if leaf>=b:return b
  if leaf>a:a=leaf
  mv=[m for m in mv if m[1]]  # captures
  if not mv:return a  # stand pat
 else:  # deeper
  if ent and ent[3] in mv:mv.remove(ent[3]);mv.insert(0,ent[3])
  mv.sort(key=lambda m:(-len(m[1]),-HIST.get(m,0)))
 best=-10**9;bmv=None
 for m in mv:  # each move
  pc=apply(B,m)
  sc=-search(B,1-side,d-1,-b,-a)
  undo(B,m,pc)
  if sc>best:best=sc;bmv=m
  if sc>a:a=sc
  if a>=b:HIST[m]=HIST.get(m,0)+d*d;break
 TAB[k]=(d,best,2 if best<=a0 else 1 if best>=b else 0,bmv)
 return best  # score
def choose(B,side):
 NODES[0]=0
 mv=moves(B,side)
 if not mv:return None  # stuck
 if len(mv)==1:return mv[0]  # forced
 pick=mv[0];dep=1
 while NODES[0]<BUDGET:
  try:  # deepen
   search(B,side,dep,-10**9,10**9)
   ent=TAB.get((bytes(B),side))
   if ent and ent[3]:pick=ent[3]
   dep+=1
  except TimeoutError:break  # spent
 return pick
while True:
 gm=req('/game',{})
 if gm['status']=='done':break
 while gm['status']=='your_move':
  f=gm['position'].split();B=[PC[c] for c in f[0]];side=0 if f[1]=='b' else 1
  mv=choose(B,side)
  ms=''.join(SQN[s] for s in mv[0]) if mv else gm['legal_moves'][0]
  gm=req('/move',{'game':gm['game'],'move':ms})
 print('game',gm['game'],gm['outcome'],gm.get('reason'),file=sys.stderr)
print('done',gm.get('wins'),gm.get('draws'),gm.get('losses'),file=sys.stderr)

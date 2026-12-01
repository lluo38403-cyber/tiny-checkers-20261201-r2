# Tiny checkers engine: negamax + alpha-beta, transposition table, history heuristic, 10k nodes/move.
import json,os,sys,urllib.request as u
U=os.environ['MAKEFUN_ENV_URL']
def P(p,b):
 q=u.Request(U+p,data=json.dumps(b).encode(),headers={'content-type':'application/json'})
 try:
  with u.urlopen(q) as s:return json.load(s)
 except Exception as e:sys.exit(str(e))
S=[];J=[]
for i in range(32):
 r=i//4;f=(i%4)*2+r%2;s=[];j=[]
 for a,c in((1,-1),(1,1),(-1,-1),(-1,1)):
  x,y=r+a,f+c;s.append(x*4+(y-x%2)//2 if 0<=x<8 and 0<=y<8 else -1)
  x,y=r+2*a,f+2*c;j.append(x*4+(y-x%2)//2 if 0<=x<8 and 0<=y<8 else -1)
 S.append(s);J.append(j)
N=[chr(97+(i%4)*2+(i//4)%2)+str(i//4+1) for i in range(32)]
M={'.':0,'b':1,'B':2,'w':3,'W':4}
TT={};ND=[0];BD=10000;H={}
def ev(B,sd):
 t=0
 for s,p in enumerate(B):
  if p:
   r=s//4;f=(s%4)*2+r%2;v=100 if p%2 else 250
   if p%2:
    v+=(r if p<3 else 7-r)*6
    if 3<=r<=4 and 2<=f<=5:v+=8
   elif 2<=r<=5 and 2<=f<=5:v+=6
   t+=v if p<3 else -v
 return t if sd==0 else -t
def gen(B,sd):
 mv=[];qu=[]
 def cap(s,p,pa,cp):
  a=0
  for d in (range(4) if p%2==0 else range(sd*2,sd*2+2)):
   m=S[s][d];l=J[s][d]
   if m<0 or l<0:continue
   q=B[m]
   if not q or (q-1)//2==sd or B[l]:continue
   B[m]=0;B[l]=p;B[s]=0
   if p%2 and ((sd==0 and l>=28) or (sd==1 and l<4)):
    mv.append((tuple(pa+[l]),tuple(cp+[(m,q)])));a=1
   elif cap(l,p,pa+[l],cp+[(m,q)]):a=1
   else:mv.append((tuple(pa+[l]),tuple(cp+[(m,q)])));a=1
   B[m]=q;B[l]=0;B[s]=p
  return a
 for s,p in enumerate(B):
  if not p or (p-1)//2!=sd:continue
  cap(s,p,[s],[])
  for d in (range(4) if p%2==0 else range(sd*2,sd*2+2)):
   t=S[s][d]
   if t>=0 and not B[t]:qu.append(((s,t),()))
 return mv if mv else qu
def app(B,mv):
 pa,cp=mv;p=B[pa[0]];B[pa[0]]=0
 for s,q in cp:B[s]=0
 cr=p%2 and ((p<3 and pa[-1]>=28) or (p>2 and pa[-1]<4))
 B[pa[-1]]=p+1 if cr else p
 return p,cr
def und(B,mv,pc):
 pa,cp=mv;p,cr=pc;B[pa[-1]]=0;B[pa[0]]=p
 for s,q in cp:B[s]=q
def srch(B,sd,d,a,b):
 ND[0]+=1
 if ND[0]>BD:raise TimeoutError
 k=(bytes(B),sd);e=TT.get(k)
 if e and e[0]>=d:
  s=e[1];f=e[2]
  if f==0:return s
  if f==1:
   if s>=b:return s
   a=max(a,s)
  else:
   if s<=a:return s
   b=min(b,s)
  if a>=b:return s
 mv=gen(B,sd)
 if not mv:return -9999
 ao=a
 if d<=0:
  st=ev(B,sd)
  if st>=b:return b
  if st>a:a=st
  mv=[m for m in mv if m[1]]
  if not mv:return a
 else:
  if e and e[3] in mv:mv.remove(e[3]);mv.insert(0,e[3])
  mv.sort(key=lambda m:(-len(m[1]),-H.get(m,0)))
 best=-10**9;bm=None
 for m in mv:
  pc=app(B,m)
  s=-srch(B,1-sd,d-1,-b,-a)
  und(B,m,pc)
  if s>best:best=s;bm=m
  if s>a:a=s
  if a>=b:H[m]=H.get(m,0)+d*d;break
 TT[k]=(d,best,2 if best<=ao else 1 if best>=b else 0,bm)
 return best
def bestmove(B,sd):
 ND[0]=0
 mv=gen(B,sd)
 if not mv:return None
 if len(mv)==1:return mv[0]
 best=mv[0];d=1
 while ND[0]<BD:
  try:
   srch(B,sd,d,-10**9,10**9)
   e=TT.get((bytes(B),sd))
   if e and e[3]:best=e[3]
   d+=1
  except TimeoutError:break
 return best
while True:
 g=P('/game',{})
 if g['status']=='done':break
 while g['status']=='your_move':
  f=g['position'].split();B=[M[c] for c in f[0]];sd=0 if f[1]=='b' else 1
  mv=bestmove(B,sd)
  ms=''.join(N[s] for s in mv[0]) if mv else g['legal_moves'][0]
  g=P('/move',{'game':g['game'],'move':ms})
 print('game',g['game'],g['outcome'],g.get('reason'),file=sys.stderr)
print('done',g.get('wins'),g.get('draws'),g.get('losses'),file=sys.stderr)

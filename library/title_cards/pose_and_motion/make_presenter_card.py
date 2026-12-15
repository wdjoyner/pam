from PIL import Image, ImageDraw, ImageFont,ImageOps
import json, subprocess, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
poses=json.load(open('muybridge_keypoints.json'))['frames']
ink='#301e20'; brown='#994922'; gold='#c18135'; pink='#fb1274'; lime='#bcf532'; paper='#fff2d6'
def add(p,x,y):return p[0]+x,p[1]+y
def mid(p,q):return tuple((x+y)//2 for x,y in zip(p,q))
def build(p):
 im=Image.new('RGB',(824,476),paper);d=ImageDraw.Draw(im)
 def oval(p,x,y,c):
  a,b=p;d.ellipse((a-x,b-y,a+x,b+y),c)
 def line(c,w,*pts):
  d.line(pts,c,w,joint='curve')
  for pt in pts:oval(pt,w//2,w//2,c)
 def poly(c,*pts):d.polygon(pts,c)
 def taper(a,b,r,s,c):
  x,y=b[0]-a[0],b[1]-a[1];l=max(1,math.hypot(x,y))
  def edge(o,w):return add(o,-w*y/l,w*x/l)
  poly(c,edge(a,r),edge(b,s),edge(b,-s),edge(a,-r))
  oval(a,r,r,c);oval(b,s,s,c)
 h,f,t,u,a,n,r,b,s,g=[tuple(p[k]) for k in 'hip shoulder root tail poll nose head shoulderR seat hand'.split()]
 rig=dict(head=a,neck=mid(a,f),spine_front=f,spine_mid=mid(h,f),spine_rear=h,tail=u)
 oval((411,449),269,8,'#eed9b9')
 def leg(i,name,c):
  rear=i in 'AB';o=h if rear else f
  k=tuple(p[('hind' if rear else 'front')+i]);e=tuple(p['foot'+i])
  j=add(o,0,22)
  rig.update({name+'_hip':j,name+'_knee':k,name+'_paw':e})
  taper(j,k,30 if rear else 21,10,c);taper(k,e,10,6,c)
  poly(ink,add(e,-8,-6),add(e,7,-7),add(e,17,4),add(e,-8,5))
 leg('A','rr','#58291e');leg('C','fr','#58291e')
 m=add(mid(u,t),0,-7)
 line(ink,23,h,t,m,add(u,12,0));taper(m,u,14,2,ink)
 line('#673322',4,t,add(m,0,-6),add(u,0,-4))
 line(brown,116,h,f);oval(h,68,61,brown);oval(f,65,66,brown)
 oval(add(mid(h,f),0,21),104,46,brown)
 leg('B','rl',brown);leg('D','fl',brown)
 line(ink,40,add(f,-37,-26),add(a,-32,0),a)
 taper(f,a,62,34,brown)
 for x in [-16,4]:poly(ink,add(a,x,-13),add(a,x-9,-54),add(a,x+16,-17))
 taper(a,n,36,22,brown);oval(n,23,20,'#653423');oval(add(n,10,-6),5,4,ink)
 eye=add(a,13,0);oval(eye,10,10,'white');oval(add(eye,4,1),6,7,ink)
 line(ink,4,add(eye,-10,-13),add(eye,9,-10))
 line(ink,5,add(a,-19,-22),add(n,-22,14),add(n,-10,-21))
 d.line([add(n,-21,14),add(mid(n,g),0,25),g],ink,4)
 oval(add(s,-10,4),64,19,ink);line(gold,5,add(s,-60,8),add(s,32,10))
 knee=add(s,47,40); boot=add(s,18,98)
 line(ink,34,s,knee,boot);line('#fffaf0',26,s,knee,mid(knee,boot))
 line(ink,22,boot,add(boot,24,0));line(gold,5,add(boot,0,11),add(boot,27,11))
 line(ink,49,b,s);line(pink,42,b,s);line(lime,10,add(s,-18,-11),add(s,20,-5))
 elbow=add(b,22,28)
 line(ink,23,b,elbow,g);line(lime,17,b,elbow,g);oval(elbow,11,11,pink);oval(g,10,10,ink)
 line(ink,17,add(r,0,13),b)
 oval(r,27,29,ink);oval(add(r,5,3),22,23,'#e99d67')
 line(ink,10,add(r,-19,0),add(r,24,0));oval(add(r,15,1),10,9,ink);oval(add(r,18,-2),4,3,'white')
 d.pieslice((r[0]-29,r[1]-33,r[0]+29,r[1]+10),180,360,pink)
 line(lime,8,add(r,-26,-11),add(r,39,-11));oval(add(r,0,-33),7,7,lime)
 return im,{k:[(x-412)/240,(445-y)/240,0] for k,(x,y) in rig.items()}
art,rig=zip(*(build(p) for p in poses))
assert all(len(x)==18 for x in rig)
json.dump(rig,open('pam_poses.json','w'),indent=2)
def smooth(v):
 v=min(1,max(0,v));return v*v*(3-2*v)
def title(y,txt,size,style,col):
 font=ImageFont.truetype('fonts/PlayfairDisplay_'+style+'.ttf',size)
 D.text((956,y),txt,font=font,anchor='mm',fill=col)
bg=Image.new('RGB',(1280,720),paper);D=ImageDraw.Draw(bg)
title(252,'Pose and Motion',68,'700Bold',ink)
title(345,'P I C T U R E S',42,'400Regular',brown)
D.line((830,414,1082,414),gold,2)
D.polygon([(946,414),(956,404),(966,414),(956,424)],gold)
title(468,'presents',42,'400Regular_Italic',ink)
photos=[Image.open(f'base{i}.png').convert('RGB') for i in range(11)]
bones=[Image.open(f'pose{i}.png').convert('RGB') for i in range(11)]
def render(file,N,skip):
 proc=subprocess.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - -c:v libx264 -threads 4 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart {file}'.split(),stdin=subprocess.PIPE)
 for j in range(N):
  i=j//2%11;t=j/30+skip
  move=smooth((t-3.15)/.85)
  photo=Image.blend(photos[i],bones[i],smooth((t-1.5)/1.0))
  card=Image.blend(photo,art[i],smooth((t-3.0)/1.0))
  canvas=Image.new('RGB',bg.size,paper)
  w=int(1040-397*move);x=int(120*(1-move))
  canvas.paste(card.resize((w,round(w*476/824)),Image.Resampling.LANCZOS),(x,round(360-w*238/824)))
  reveal=int(640+640*smooth((t-4.0)/1.0))
  if reveal>640:canvas.paste(bg.crop((640,0,reveal,720)),(640,0))
  fade=min(smooth(j/6),smooth((N-1-j)/14))
  if fade<1:canvas=Image.blend(Image.new('RGB',bg.size,'black'),canvas,fade)
  proc.stdin.write(canvas.tobytes())
 proc.stdin.close();assert proc.wait()==0
render('PAM-presenter.mp4',240,0)
render('PAM-short.mp4',120,5)

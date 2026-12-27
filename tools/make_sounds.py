"""Generates every sound from scratch: python3 tools/make_sounds.py sounds"""
import math,random,struct,sys,wave
R=44100; random.seed(11)
def lp(x,fc):
    k=1-math.exp(-2*math.pi*fc/R); y=0; o=[]
    for v in x: y+=k*(v-y); o.append(y)
    return o
def norm(x,peak):
    m=max(map(abs,x)) or 1; return [v*peak/m for v in x]
def save(n,x,peak):
    x=norm(x,peak)
    with wave.open(f"{sys.argv[1]}/{n}.wav","wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(R); f.writeframes(b"".join(struct.pack("<h",int(v*32000)) for v in x))
def key(d=.06,body=210,bright=2600,thump=1.0,rnd=0):
    "plastic key: short noise strike + damped case resonances"
    j=1+random.uniform(-rnd,rnd); n=int(d*R)
    strike=lp(lp([random.uniform(-1,1)*math.exp(-i/R*650) for i in range(n)],bright*j),bright*j)
    modes=[(body*j,70,.5*thump),(body*2.7*j,120,.28),(1150*j,300,.16)]
    return [2.2*strike[i]+sum(a*math.exp(-i/R*q)*math.sin(2*math.pi*f*i/R) for f,q,a in modes) for i in range(n)]
def mix(parts,d):
    o=[0.]*int(d*R)
    for t,g,p in parts:
        for i,v in enumerate(p,int(t*R)):
            if i<len(o): o[i]+=g*v
    return o
def flat(f,d):   # small dull speaker tone
    n=int(d*R); return lp([(1 if math.sin(2*math.pi*f*i/R)>0 else -1)*min(1,i/150,(n-i)/300) for i in range(n)],f*2.2)
save("hover",key(.03,320,1900,.4),.10)
save("select",mix([(0,1,key(.08,170,2400,1.3)),(.062,.45,key(.05,260,2000,.7))],.14),.55)
t,p=0,[]
while t<.6: p.append((t,random.uniform(.65,1),key(.028,380,1700,.35,.06))); t+=.031+random.uniform(-.003,.003)
save("type",mix(p,.65),.20)
save("bad",mix([(0,.5,key(.08,150,2000,1.3)),(.05,1,flat(135,.34))],.42),.32)
save("good",mix([(0,.5,key(.08,170,2400,1.2)),(.05,.8,flat(520,.2))],.28),.28)
n=int(1.3*R); hum=[min(1,i/(.25*R),(n-i)/(.8*R))*(math.sin(2*math.pi*60*i/R)+.5*math.sin(2*math.pi*120*i/R)+.2*math.sin(2*math.pi*180*i/R)) for i in range(n)]
save("boot",mix([(0,1.4,key(.12,95,1500,1.8)),(.04,.22,hum)],1.35),.5)
R=22050; n=R*10   # looping monitor hum
save("hum",[min(1,i/(.5*R),(n-i)/(.5*R))*(math.sin(2*math.pi*60*i/R)+.5*math.sin(2*math.pi*120*i/R)+.18*math.sin(2*math.pi*240*i/R))*(1+.08*math.sin(2*math.pi*.5*i/R)) for i in range(n)],.11)
R=44100; tone=lambda f,d:[v*math.exp(-i/R*3.2) for i,v in enumerate(flat(f,d))]   # quest done: relay clunk and three dull rising tones
save("quest",mix([(0,.6,key(.08,150,2200,1.3)),(.07,.7,tone(294,.2)),(.24,.75,tone(370,.2)),(.41,.9,tone(440,.75))],1.25),.30)
R=44100; save("thump",mix([(0,1,key(.3,62,500,3)),(.004,.35,key(.12,240,1600,.8)),(.09,.18,key(.1,330,2200,.4))],.4),.6)   # a fist on the casing

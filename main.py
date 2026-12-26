#!/usr/bin/env python3
"""BOT & BLOOM - a robot florist's shopfront, 600x800 portrait.

Pure standard library. Draws at 2x with simple raster primitives,
box-downscales for anti-aliasing, writes a PNG to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png, or ./entry.png as a fallback).
The building IS the idea: a friendly robot whose head is the shop,
antenna blooming into a sunflower, eyes are flower-filled windows,
mouth is the door, torso is the flower display.
"""
import math, os, struct, zlib

W, H, SS = 600, 800, 2
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)

# palette
NAVY=(38,42,78); CREAM=(255,243,214); MINT=(140,232,205); MINT_D=(84,199,175)
TEAL=(20,140,150); CORAL=(255,107,107); PINK=(255,158,181); YEL=(255,209,61)
ORANGE=(255,150,60); GREEN=(64,178,110); GREEN_D=(38,135,82); BROWN=(122,74,42)
GLASS=(190,240,250); WHITE=(255,255,255); LAV=(196,186,232); PURPLE=(122,92,196)

def put(x,y,c):
    if 0<=x<CW and 0<=y<CH:
        i=(y*CW+x)*3; px[i],px[i+1],px[i+2]=c

def blend(x,y,c,a):
    if 0<=x<CW and 0<=y<CH:
        i=(y*CW+x)*3
        px[i]=int(px[i]*(1-a)+c[0]*a); px[i+1]=int(px[i+1]*(1-a)+c[1]*a); px[i+2]=int(px[i+2]*(1-a)+c[2]*a)

def S(v): return int(round(v*SS))

def rect(x,y,w,h,c):
    x0,y0,x1,y1=S(x),S(y),S(x+w),S(y+h)
    row=bytes(c)*max(0,x1-x0)
    for yy in range(max(0,y0),min(CH,y1)):
        i=(yy*CW+max(0,x0))*3; px[i:i+len(row)]=row

def circle(cx,cy,r,c):
    ellipse(cx,cy,r,r,c)

def ellipse(cx,cy,rx,ry,c):
    cx,cy,rx,ry=S(cx),S(cy),S(rx),S(ry)
    for yy in range(max(0,cy-ry),min(CH,cy+ry+1)):
        t=(yy-cy)/max(1,ry); dx=int(rx*math.sqrt(max(0,1-t*t)))
        x0,x1=max(0,cx-dx),min(CW,cx+dx+1)
        i=(yy*CW+x0)*3; px[i:i+(x1-x0)*3]=bytes(c)*(x1-x0)

def poly(pts,c):
    pts=[(S(x),S(y)) for x,y in pts]
    ys=[p[1] for p in pts]
    for yy in range(max(0,min(ys)),min(CH,max(ys)+1)):
        xs=[]
        for i in range(len(pts)):
            x1,y1=pts[i]; x2,y2=pts[(i+1)%len(pts)]
            if (y1<=yy<y2) or (y2<=yy<y1):
                xs.append(x1+(yy-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            x0,x1=max(0,int(xs[i])),min(CW,int(xs[i+1])+1)
            if x1>x0:
                j=(yy*CW+x0)*3; px[j:j+(x1-x0)*3]=bytes(c)*(x1-x0)

def rrect(x,y,w,h,r,c):
    rect(x+r,y,w-2*r,h,c); rect(x,y+r,w,h-2*r,c)
    for cx,cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
        circle(cx,cy,r,c)

def line(x1,y1,x2,y2,w,c):
    d=math.hypot(x2-x1,y2-y1); n=max(2,int(d*SS/2))
    for i in range(n+1):
        t=i/n; circle(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, c)

def arc(cx,cy,r,a0,a1,w,c):
    n=max(8,int(abs(a1-a0)*r*SS/3))
    for i in range(n+1):
        a=a0+(a1-a0)*i/n
        circle(cx+r*math.cos(a), cy+r*math.sin(a), w/2, c)

def ring(cx,cy,r,w,c): arc(cx,cy,r,0,2*math.pi,w,c)

# ---- stroke font (unit box, y down) ----
G={
'A':[[(0,1),(.5,0),(1,1)],[(.22,.65),(.78,.65)]],
'B':[[(0,0),(0,1)],[(0,0),(.62,0),(.85,.18),(.85,.34),(.62,.5),(0,.5)],[(0,.5),(.68,.5),(.92,.68),(.92,.84),(.68,1),(0,1)]],
'C':[[(.95,.2),(.7,0),(.3,0),(0,.3),(0,.7),(.3,1),(.7,1),(.95,.8)]],
'D':[[(0,0),(0,1)],[(0,0),(.55,0),(.95,.3),(.95,.7),(.55,1),(0,1)]],
'E':[[(.9,0),(0,0),(0,1),(.9,1)],[(0,.5),(.7,.5)]],
'F':[[(.9,0),(0,0),(0,1)],[(0,.48),(.68,.48)]],
'G':[[(.95,.2),(.7,0),(.3,0),(0,.3),(0,.7),(.3,1),(.75,1),(.95,.8),(.95,.58),(.6,.58)]],
'H':[[(0,0),(0,1)],[(1,0),(1,1)],[(0,.5),(1,.5)]],
'I':[[(.5,0),(.5,1)],[(.15,0),(.85,0)],[(.15,1),(.85,1)]],
'L':[[(0,0),(0,1),(.9,1)]],
'M':[[(0,1),(0,0),(.5,.55),(1,0),(1,1)]],
'N':[[(0,1),(0,0),(1,1),(1,0)]],
'O':[[(.5,0),(.9,.12),(1,.5),(.9,.88),(.5,1),(.1,.88),(0,.5),(.1,.12),(.5,0)]],
'P':[[(0,1),(0,0),(.65,0),(.95,.2),(.95,.42),(.65,.6),(0,.6)]],
'R':[[(0,1),(0,0),(.65,0),(.95,.2),(.95,.42),(.65,.6),(0,.6)],[(.5,.6),(1,1)]],
'S':[[(.9,.15),(.65,0),(.3,0),(0,.2),(0,.4),(.3,.52),(.7,.58),(1,.72),(1,.85),(.7,1),(.3,1),(0,.85)]],
'T':[[(0,0),(1,0)],[(.5,0),(.5,1)]],
'U':[[(0,0),(0,.72),(.25,1),(.75,1),(1,.72),(1,0)]],
'W':[[(0,0),(.22,1),(.5,.35),(.78,1),(1,0)]],
'Y':[[(0,0),(.5,.45),(1,0)],[(.5,.45),(.5,1)]],
'&':[[(.8,.85),(.35,.45),(.2,.25),(.35,.05),(.6,.05),(.65,.25),(.3,.65),(.25,.9),(.5,1),(.85,.75),(1,1)]],
'7':[[(0,0),(1,0),(.45,1)]],
' ':[],
'.':[[(.5,.95),(.52,.95)]],
}
def text(s,cx,cy,h,c,w=None):
    w=w or h*0.16
    adv=h*0.72; total=adv*len(s)-h*0.14
    x=cx-total/2
    for ch in s:
        for stroke in G.get(ch,[]):
            for i in range(len(stroke)-1):
                (ax,ay),(bx,by)=stroke[i],stroke[i+1]
                line(x+ax*h*0.58, cy-h/2+ay*h, x+bx*h*0.58, cy-h/2+by*h, w, c)
        x+=adv

def flower(cx,cy,r,petal,center=YEL):
    for k in range(6):
        a=k*math.pi/3
        ellipse(cx+r*0.72*math.cos(a),cy+r*0.72*math.sin(a),r*0.55,r*0.55,petal)
    circle(cx,cy,r*0.48,center)

def tulip(cx,cy,s,c):
    poly([(cx-9*s,cy),(cx-9*s,cy-16*s),(cx-3*s,cy-9*s),(cx,cy-18*s),(cx+3*s,cy-9*s),(cx+9*s,cy-16*s),(cx+9*s,cy)],c)
    line(cx,cy,cx,cy+22*s,4*s,GREEN_D)
    ellipse(cx-8*s,cy+14*s,8*s,3.5*s,GREEN)

def bouquet(cx,cy,s=1.0):
    cols=[CORAL,PINK,YEL,PURPLE,ORANGE,WHITE]
    for i,(dx,dy) in enumerate([(-26,-6),(0,-20),(26,-6),(-14,12),(14,12),(0,2)]):
        line(cx,cy+34*s,cx+dx*s,cy+dy*s,3.5*s,GREEN_D)
        flower(cx+dx*s,cy+dy*s,13*s,cols[i%len(cols)])
    poly([(cx-20*s,cy+26*s),(cx+20*s,cy+26*s),(cx+12*s,cy+52*s),(cx-12*s,cy+52*s)],TEAL)

def draw():
    # sky gradient: turquoise -> peach
    top=(86,196,230); bot=(255,214,170)
    for y in range(H):
        t=y/H
        c=tuple(int(top[i]*(1-t)+bot[i]*t) for i in range(3))
        rect(0,y,W,1,c)
    # sun + clouds
    circle(512,92,40,YEL); ring(512,92,52,5,(255,235,160))
    for cx,cy,s in [(92,86,1),(452,150,.7),(120,168,.65)]:
        for dx,dy,r in [(-34,6,24),(0,-8,32),(36,6,26),(0,10,30)]:
            circle(cx+dx*s,cy+dy*s,r*s,WHITE)
    # birds
    for cx,cy in [(150,120),(196,98),(420,72)]:
        arc(cx-11,cy,11,math.pi*1.05,math.pi*1.95,3.5,NAVY)
        arc(cx+11,cy,11,math.pi*1.05,math.pi*1.95,3.5,NAVY)
    # pavement
    rect(0,668,W,132,(176,170,196))
    rect(0,668,W,14,(140,134,168))
    for i in range(7):
        line(i*100-40,800,i*88+30,682,4,(150,144,178))
    line(0,724,W,724,4,(150,144,178)); line(0,766,W,766,4,(150,144,178))
    ellipse(300,694,232,17,(152,146,182))  # ground shadow
    # antenna + sunflower (behind head top)
    line(300,178,300,112,10,TEAL)
    ellipse(268,138,26,11,GREEN); ellipse(334,128,26,11,GREEN_D)
    for k in range(12):
        a=k*math.pi/6
        ellipse(300+44*math.cos(a),82+44*math.sin(a),24,13,YEL)
    circle(300,82,34,BROWN); circle(300,82,27,(160,104,58))
    for dx,dy in [(-12,-8),(0,-14),(12,-8),(-14,6),(0,2),(14,6),(-6,14),(8,14)]:
        circle(300+dx,82+dy,3.2,BROWN)
    arc(300,84,13,math.pi*0.15,math.pi*0.85,4,CREAM)  # smile in seed head
    circle(288,76,3.5,NAVY); circle(312,76,3.5,NAVY)
    # robot ears / dials
    for cx in (82,518):
        rrect(cx-28,296,56,94,20,NAVY)
        rrect(cx-24,300,48,86,18,CORAL)
        circle(cx,343,19,YEL); circle(cx,343,10,NAVY)
        line(cx,343,cx+9,330,5,WHITE)
    # head
    rrect(104,168,392,312,64,NAVY)
    rrect(114,178,372,292,56,MINT)
    # head panel screws + circuit freckles
    for cx,cy in [(140,204),(460,204),(140,444),(460,444)]:
        circle(cx,cy,6,TEAL); line(cx-4,cy,cx+4,cy,2.5,CREAM)
    for cx,cy in [(158,402),(442,402)]:
        line(cx,cy,cx+22,cy,3,TEAL); line(cx+22,cy,cx+22,cy+16,3,TEAL); circle(cx+22,cy+20,4.5,CORAL)
    # sign band on forehead
    rrect(132,196,336,72,20,NAVY)
    rrect(140,204,320,56,14,(58,62,112))
    for i,cx in enumerate(range(160,461,30)):
        circle(cx,196,5,[YEL,PINK,MINT][i%3])
    text("BOT & BLOOM",300,233,36,CREAM,6.8)
    # eyes = round flower windows
    for cx in (208,392):
        circle(cx,352,66,NAVY); circle(cx,352,58,GLASS)
        circle(cx,352,58,GLASS)
        bouquet(cx,346,1.12)
        arc(cx,352,58,math.pi*1.08,math.pi*1.62,7,WHITE)  # glass shine
        for dx in (-38,-14,14,38):  # eyelashes
            line(cx+dx,352-58,cx+dx*1.18,352-76,6,NAVY)
    # cheeks + nose flower
    ellipse(150,428,26,15,PINK); ellipse(450,428,26,15,PINK)
    flower(300,398,15,CORAL,YEL)
    arc(300,420,36,math.pi*0.18,math.pi*0.82,6,NAVY)
    # neck / collar
    rect(258,472,84,22,TEAL)
    # torso shopfront
    rrect(128,486,344,196,26,NAVY)
    rrect(138,496,324,176,20,CREAM)
    # striped awning with scallops
    for i in range(12):
        c=CORAL if i%2==0 else (255,226,196)
        x=128+i*28.7
        poly([(x,486),(x+28.7,486),(x+33,524),(x-4,524)],c)
        circle(x+14,524,14.5,c)
        arc(x+14,524,14.5,0,math.pi,3,NAVY)
    line(122,486,478,486,7,NAVY)
    # display windows full of flowers
    for cx in (198,402):
        rrect(cx-52,540,104,112,16,NAVY)
        rrect(cx-45,547,90,98,12,GLASS)
        bouquet(cx,572,0.95)
        rect(cx-45,632,90,7,BROWN)
        flower(cx-28,622,9,PINK); flower(cx+28,622,9,YEL)
        arc(cx-18,566,26,math.pi*1.05,math.pi*1.6,5,WHITE)
    # arched door (the mouth), number 7 plaque
    poly([(262,682),(262,566)]+[(300+38*math.cos(math.pi+math.pi*i/16),566+38*math.sin(math.pi+math.pi*i/16)) for i in range(17)]+[(338,682)],NAVY)
    poly([(270,682),(270,570)]+[(300+30*math.cos(math.pi+math.pi*i/16),570+30*math.sin(math.pi+math.pi*i/16)) for i in range(17)]+[(330,682)],TEAL)
    circle(300,592,21,YEL); ring(300,592,21,4,NAVY)
    text("7",300,593,30,NAVY,6)
    rrect(278,628,44,24,8,CREAM); text("OPEN",300,641,15,CORAL,3.2)
    circle(322,612,5,YEL)
    for cx in (150,450):
        line(cx,524,cx,544,3,NAVY)
        poly([(cx-20,544),(cx+20,544),(cx+13,568),(cx-13,568)],PURPLE)
        flower(cx-11,540,9,PINK); flower(cx+11,540,9,YEL); flower(cx,532,10,CORAL)
    # robot arms holding pots
    for side in (-1,1):
        sx=300+side*168; hx=300+side*214
        circle(sx,536,20,NAVY); circle(sx,536,14,YEL)
        line(sx,536,hx-side*6,592,24,MINT_D); line(sx,536,hx-side*6,592,14,MINT)
        circle(hx,606,16,TEAL); circle(hx,606,9,MINT)
        poly([(hx-26,600),(hx+26,600),(hx+18,640),(hx-18,640)],ORANGE)
        rect(hx-28,592,56,12,BROWN)
        tulip(hx-14,592,0.9,CORAL); tulip(hx+2,586,1.0,PINK); tulip(hx+16,592,0.9,YEL)
    # pavement planters + A-board
    for cx in (92,508):
        poly([(cx-38,700),(cx+38,700),(cx+28,742),(cx-28,742)],PURPLE)
        rect(cx-40,690,80,14,NAVY)
        for dx,c in [(-24,CORAL),(0,YEL),(24,PINK)]:
            tulip(cx+dx,690,1.05,c)
    # watering can
    ellipse(452,724,26,18,TEAL); line(472,714,496,696,8,TEAL); circle(498,694,8,TEAL)
    arc(452,712,20,math.pi,2*math.pi,6,TEAL)
    # string lights
    for (x0,y0,x1,y1) in [(26,206,104,300),(574,206,496,300)]:
        for i in range(9):
            t=i/8; x=x0+(x1-x0)*t; y=y0+(y1-y0)*t+26*math.sin(math.pi*t)
            if i: line(px_,py_,x,y,3,NAVY)
            circle(x,y+9,7,[YEL,PINK,MINT,CORAL][i%4]); px_,py_=x,y
    # flower path to the door + A-board sign
    for i,(cy,ww) in enumerate([(700,54),(730,66),(764,80)]):
        ellipse(300,cy,ww,13,(206,198,224))
    for cx,cy,c in [(362,706,YEL),(376,740,PINK),(394,776,CORAL)]:
        flower(cx,cy,10,c)
    poly([(132,698),(224,698),(234,780),(122,780)],NAVY)
    poly([(140,706),(216,706),(224,772),(132,772)],CREAM)
    flower(178,722,10,PINK)
    text("FRESH",178,744,16,TEAL,3.4)
    text("FLOWERS",178,764,14,CORAL,3.0)
    # bottom flower beds in the corners
    for cx in (52,548):
        ellipse(cx,774,70,17,GREEN_D)
        for dx,c in [(-42,PINK),(-14,YEL),(14,CORAL),(42,WHITE)]:
            flower(cx+dx,764,11,c)
    # fallen petals on pavement
    for cx,cy,c in [(170,736,PINK),(240,758,CORAL),(372,742,YEL),(420,768,PINK),(140,778,YEL)]:
        ellipse(cx,cy,10,5,c)

def write_png(path):
    # box downscale SSxSS
    out=bytearray(W*H*3)
    for y in range(H):
        for x in range(W):
            r=g=b=0
            for dy in range(SS):
                base=((y*SS+dy)*CW+x*SS)*3
                for dx in range(SS):
                    i=base+dx*3; r+=px[i]; g+=px[i+1]; b+=px[i+2]
            j=(y*W+x)*3; n=SS*SS
            out[j],out[j+1],out[j+2]=r//n,g//n,b//n
    raw=b''.join(b'\x00'+bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(t,d):
        return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    png=(b'\x89PNG\r\n\x1a\n'
         +chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))
         +chunk(b'IDAT',zlib.compress(raw,9))
         +chunk(b'IEND',b''))
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
    with open(path,'wb') as f: f.write(png)
    return len(png)

def main():
    draw()
    outdir=os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    try:
        n=write_png(os.path.join(outdir,'entry.png'))
    except OSError:
        n=write_png(os.path.join(os.getcwd(),'entry.png'))
    print(f'wrote entry.png {W}x{H} {n} bytes')

if __name__=='__main__':
    main()

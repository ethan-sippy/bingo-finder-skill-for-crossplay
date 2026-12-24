"""Draw a phone-style mock of a Crossplay screen from a hidden random position, to test board reading.

    pip install pillow
    python3 tests/mock_screenshot.py [seed]      writes build/mock<seed>.png and its answer key
"""
import json,os,random,sys
import brute_force  # puts sweep/scripts on the path
import sweep as B
from PIL import Image,ImageDraw,ImageFont
seed=int(sys.argv[1]) if len(sys.argv)>1 else 1;P=brute_force.play_positions(seed,3);OUT=os.path.join(brute_force.HERE,'..','build');os.makedirs(OUT,exist_ok=True);rng=random.Random(seed)
p=rng.choice([q for q in P if 25<=100-len(q[1])*2-q[3]<=62 and len(q[1])==7]);bd,rack,_,bag=p
W,H=1170,2532;im=Image.new('RGB',(W,H),'#ffffff');d=ImageDraw.Draw(im);F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
d.text((60,150),'You  212',font=F(46),fill='#222');d.text((800,150),'Sam  198',font=F(46),fill='#222')
x0,y0,c=22,420,75;col={'2L':'#cfe3f5','3L':'#8fbbe0','2W':'#f3c9d3','3W':'#dd8199'}
def tile(x,y,s,ch,bg):
    d.rounded_rectangle((x+2,y+2,x+s-3,y+s-3),8,fill=bg);L=ch.upper();d.text((x+s*.45,y+s*.52),L,font=F(int(s*.56)),fill='#111' if ch!='?' else bg,anchor='mm')
    if ch.isupper(): d.text((x+s-8,y+6),str(B.VALUES[ch]),font=F(int(s*.22)),fill='#111',anchor='ra')
for r in range(15):
    for k in range(15):
        x,y=x0+k*c,y0+r*c;pr=B.PREM[r][k];d.rectangle((x+1,y+1,x+c-2,y+c-2),fill=col.get(pr,'#efefef'))
        if bd[r][k]!='.': tile(x,y,c,bd[r][k],'#f6d68a')
        elif pr!='.': d.text((x+c/2,y+c/2),pr,font=F(24),fill='#345',anchor='mm')
rk=list(rack);rng.shuffle(rk)
for i,ch in enumerate(rk): tile(60+i*152,1750,140,ch,'#f6d68a')
d.text((60,1980),f'{bag} tiles left',font=F(40),fill='#444');im.save(os.path.join(OUT,f'mock{seed}.png'));json.dump([bd,rack,bag],open(os.path.join(OUT,f'mock{seed}.json'),'w'))

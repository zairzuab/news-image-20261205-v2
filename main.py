"""A deterministic, original bitmap newspaper; Python standard library only."""
import os
import struct
import zlib
import math

W = H = 1024
PAPER = (246, 239, 221)
INK = (31, 42, 44)
RED = (168, 49, 39)
LAND = (196, 192, 165)
SEA = (229, 232, 219)
RULE = (193, 184, 161)
pixels = bytearray(PAPER * (W * H))
# Original 5 by 7 bitmap alphabet. Each row is a binary five-bit mask.
FONT_DATA = {
'A':'01110 10001 10001 11111 10001 10001 10001',
'B':'11110 10001 10001 11110 10001 10001 11110',
'C':'01111 10000 10000 10000 10000 10000 01111',
'D':'11110 10001 10001 10001 10001 10001 11110',
'E':'11111 10000 10000 11110 10000 10000 11111',
'F':'11111 10000 10000 11110 10000 10000 10000',
'G':'01111 10000 10000 10111 10001 10001 01111',
'H':'10001 10001 10001 11111 10001 10001 10001',
'I':'11111 00100 00100 00100 00100 00100 11111',
'J':'00111 00010 00010 00010 10010 10010 01100',
'K':'10001 10010 10100 11000 10100 10010 10001',
'L':'10000 10000 10000 10000 10000 10000 11111',
'M':'10001 11011 10101 10101 10001 10001 10001',
'N':'10001 11001 10101 10011 10001 10001 10001',
'O':'01110 10001 10001 10001 10001 10001 01110',
'P':'11110 10001 10001 11110 10000 10000 10000',
'Q':'01110 10001 10001 10001 10101 10010 01101',
'R':'11110 10001 10001 11110 10100 10010 10001',
'S':'01111 10000 10000 01110 00001 00001 11110',
'T':'11111 00100 00100 00100 00100 00100 00100',
'U':'10001 10001 10001 10001 10001 10001 01110',
'V':'10001 10001 10001 10001 10001 01010 00100',
'W':'10001 10001 10001 10101 10101 10101 01010',
'X':'10001 10001 01010 00100 01010 10001 10001',
'Y':'10001 10001 01010 00100 00100 00100 00100',
'Z':'11111 00001 00010 00100 01000 10000 11111',
'0':'01110 10001 10011 10101 11001 10001 01110',
'1':'00100 01100 00100 00100 00100 00100 01110',
'2':'01110 10001 00001 00010 00100 01000 11111',
'3':'11110 00001 00001 01110 00001 00001 11110',
'4':'00010 00110 01010 10010 11111 00010 00010',
'5':'11111 10000 10000 11110 00001 00001 11110',
'6':'01110 10000 10000 11110 10001 10001 01110',
'7':'11111 00001 00010 00100 01000 01000 01000',
'8':'01110 10001 10001 01110 10001 10001 01110',
'9':'01110 10001 10001 01111 00001 00001 01110',
' ':'00000 00000 00000 00000 00000 00000 00000',
'.':'00000 00000 00000 00000 00000 00110 00110',
',':'00000 00000 00000 00000 00110 00100 01000',
':':'00000 00110 00110 00000 00110 00110 00000',
';':'00000 00110 00110 00000 00110 00100 01000',
'-':'00000 00000 00000 11111 00000 00000 00000',
'/':'00001 00010 00010 00100 01000 01000 10000',
'&':'01100 10010 10100 01000 10101 10010 01101',
'\"':'01010 01010 00000 00000 00000 00000 00000',
"'":'00100 00100 00000 00000 00000 00000 00000',
'(':'00010 00100 01000 01000 01000 00100 00010',
')':'01000 00100 00010 00010 00010 00100 01000',
'%':'11001 11010 00010 00100 01000 01011 10011',
'~':'00000 00000 01001 10110 00000 00000 00000',
'=':'00000 00000 11111 00000 11111 00000 00000',
'+':'00000 00100 00100 11111 00100 00100 00000',
}
FONT = {k: [int(r, 2) for r in v.split()] for k, v in FONT_DATA.items()}
text_boxes = []

def rect(x, y, w, h, c=INK):
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(x+w)), min(H, int(y+h))
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1-x0)
    for yy in range(y0, y1):
        off = (yy*W+x0)*3
        pixels[off:off+len(row)] = row

def line(x0, y0, x1, y1, c=INK, width=1):
    steps = int(max(abs(x1-x0), abs(y1-y0))) or 1
    for i in range(steps+1):
        rect(round(x0+(x1-x0)*i/steps)-width//2,
             round(y0+(y1-y0)*i/steps)-width//2, width, width, c)

def polygon(points, c=INK):
    for yy in range(max(0, int(min(y for x,y in points))), min(H, int(max(y for x,y in points))+1)):
        hits=[]
        for (x1,y1),(x2,y2) in zip(points, points[1:]+points[:1]):
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                hits.append(x1+(yy-y1)*(x2-x1)/(y2-y1))
        hits.sort()
        for a,b in zip(hits[::2],hits[1::2]):
            rect(math.ceil(a), yy, math.floor(b)-math.ceil(a)+1, 1, c)

def circle(x,y,r,c=INK):
    for dy in range(-r,r+1):
        dx=math.isqrt(r*r-dy*dy)
        rect(x-dx,y+dy,dx*2+1,1,c)

def tw(s, scale=1):
    return (len(s)-1)*(11 if scale==2 else 6*scale)+5*scale

def text(s,x,y,scale=1,c=INK,center=False):
    s=s.upper()
    if center:
        x-=tw(s,scale)//2
    assert x>=0 and y>=0 and x+tw(s,scale)<=W and y+7*scale<=H, (s,x,y)
    text_boxes.append((x,y,x+tw(s,scale),y+7*scale,s))
    for ch in s:
        assert ch in FONT, ch
        for yy,row in enumerate(FONT[ch]):
            for xx in range(5):
                if row & (1<<(4-xx)):
                    rect(x+xx*scale,y+yy*scale,scale,scale,c)
        x+=11 if scale==2 else 6*scale

# Masthead: the edition date, not the publication title, dominates.
text('THE WORLD IN ONE DAY',512,10,2,center=True)
text('SATURDAY',512,34,2,RED,True)
text('5 DECEMBER 2026',512,55,11,center=True)
text('40 DATED STORIES / 7 REGIONS',512,140,2,center=True)
rect(15,160,994,2)

numbers=[('64','PAPUA RIOTS DEAD'),('26','CHINA TUNNEL DEAD'),('23','OFF TUNISIA DEAD'),('1,146,474','GAMBIA VOTERS: IEC'),('1,773','GAMBIA POLL STATIONS'),('70','FORT HOOD WITNESSES')]
for i,(num,label) in enumerate(numbers):
    x=15+i*166
    if i: rect(x-2,168,1,43,RULE)
    text(num,x+80,168,3,center=True)
    text(label,x+80,198,1,center=True)
rect(15,215,994,1)
for i,(time,first,second) in enumerate([
    ('~00:00 UTC','RIYADH MISSILE','INTERCEPTED'),
    ('08:00 UTC','GAMBIA POLLS OPEN',''),
    ('17:00 UTC','GAMBIA POLLS CLOSE','COUNT UNDER WAY'),
    ('19:00 UTC','FORT HOOD FIRING SQUAD','SCHEDULED / 1 P.M. CT')]):
    x=20+i*250
    text(time,x,222,1,RED)
    text(first,x+80,222)
    if second: text(second,x+80,232)

# The fourteen scene cards have the same IDs as the geographic pins.
SCENES=[
(['F-16 DOWN','NEAR HORMUZ'],'REPORTED',['CAUSE UNDER','INVESTIGATION','DRONE BOAT SAVES PILOT']),
(['RIYADH','INTERCEPT'],'CONFIRMED',['MISSILE + DRONE DOWNED','THIRD NIGHT OF ATTACKS']),
(['GAMBIA','POLLS CLOSED'],'CONFIRMED',['COUNT UNDER WAY','RESULTS DUE SUNDAY']),
(['FORT HOOD','SCHEDULED'],'CONFIRMED',['FIRING SQUAD SET TODAY','NOT YET CARRIED OUT']),
(['BOLTON:','6 MONTHS'],'CONFIRMED',['SENTENCED FRIDAY','CLASSIFIED FILES CASE']),
(['PAPUA:','64 DEAD'],'REPORTED',['RIOT TOLL UPDATE TODAY','THOUSANDS DISPLACED']),
(['KYIV HOMES','STRUCK'],'REPORTED',['2+ KILLED, 17 HURT','RUSSIAN MISSILES']),
(['GONZALEZ','RETURNS'],'CONFIRMED',['VENEZUELA OPPOSITION','FROM EXILE IN SPAIN']),
(['CHOI MURDER:','3 CONVICTED'],'CONFIRMED',['HONG KONG JURY VERDICT','EX-HUSBAND AND IN-LAWS']),
(['BALOCHISTAN','CAMP ATTACK'],'REPORTED',['BARRICK CAMP ATTACKED','FOREIGN HOSTAGES TAKEN']),
(['UK / FRANCE:','CALL "FAKE"'],'CONFIRMED',['MACRON-BURNHAM CALL','RUSSIA CONDEMNED']),
(['TUNISIA:','23 DEAD'],'REPORTED',['MIGRANT BOAT SINKS','INCLUDING 4 CHILDREN']),
(['CHINA FIRE:','26 DEAD'],'REPORTED',['HIGHWAY TUNNEL BLAZE','EASTERN CHINA']),
(['WILDLIFE','BRIDGE OPENS'],'CONFIRMED',['CALIFORNIA: LARGEST','WALLIS ANNENBERG','WILDLIFE CROSSING']),
]

def illustration(n,x,y):
    # Small editorial drawings, not emoji or externally rendered assets.
    if n==1:
        polygon([(x+7,y+10),(x+47,y+8),(x+36,y+12),(x+42,y+22),(x+31,y+15),(x+15,y+15)])
        line(x+5,y+29,x+65,y+29,RULE)
        polygon([(x+42,y+23),(x+65,y+23),(x+60,y+28),(x+47,y+28)],RED)
        line(x+53,y+23,x+53,y+19)
    elif n==2:
        for dx,h in [(2,12),(14,19),(27,10),(40,16),(54,12)]: rect(x+dx,y+32-h,8,h,LAND)
        line(x+14,y+3,x+44,y+22,INK,3)
        for a in range(0,360,45):
            line(x+43,y+16,x+43+10*math.cos(math.radians(a)),y+16+10*math.sin(math.radians(a)),RED,2)
    elif n==3:
        for dx in (3,25,47):
            rect(x+dx,y+12,16,21,INK); rect(x+dx+2,y+15,12,16,LAND)
            rect(x+dx+4,y+12,8,2,PAPER)
        circle(x+33,y+4,3,RED)
        line(x+33,y+7,x+33,y+10,RED)
    elif n==4:
        polygon([(x+2,y+15),(x+30,y+1),(x+60,y+15)],INK)
        rect(x+6,y+15,50,17,LAND)
        for dx in (10,25,40): rect(x+dx,y+16,5,15,INK)
        rect(x,y+32,65,2)
        circle(x+61,y+8,8,RED); line(x+61,y+8,x+61,y+3,PAPER); line(x+61,y+8,x+65,y+8,PAPER)
    elif n==5:
        rect(x+6,y+2,30,30,LAND)
        for dy in (8,14,20,26): line(x+11,y+dy,x+30,y+dy)
        polygon([(x+40,y+5),(x+50,y+1),(x+62,y+16),(x+52,y+21)],INK)
        line(x+46,y+13,x+32,y+28,INK,4); rect(x+39,y+29,26,4,RED)
    elif n==6:
        for dx in (5,23,41):
            rect(x+dx,y+18,16,15,LAND)
            polygon([(x+dx-2,y+18),(x+dx+8,y+10),(x+dx+18,y+18)])
            polygon([(x+dx+5,y+12),(x+dx+1,y+4),(x+dx+8,y+7),(x+dx+11,y),(x+dx+15,y+14)],RED)
    elif n==7:
        for dx in (2,25,48):
            rect(x+dx,y+6,18,27,LAND)
            for dy in (10,20):
                rect(x+dx+3,y+dy,4,5); rect(x+dx+11,y+dy,4,5)
        polygon([(x+32,y),(x+25,y+13),(x+35,y+15),(x+29,y+32),(x+46,y+11),(x+37,y+10)],RED)
    elif n==8:
        polygon([(x+4,y+10),(x+59,y+8),(x+43,y+15),(x+36,y+26),(x+30,y+15),(x+12,y+17)])
        line(x+9,y+30,x+64,y+30,RULE,2)
        line(x+8,y+28,x+23,y+28,RED,2)
    elif n==9:
        rect(x+4,y+29,58,3)
        line(x+32,y+1,x+32,y+27,INK,2); line(x+9,y+8,x+55,y+8,INK,2)
        for dx in (14,49):
            line(x+dx,y+8,x+dx-8,y+22); line(x+dx,y+8,x+dx+8,y+22)
            polygon([(x+dx-9,y+22),(x+dx+9,y+22),(x+dx+5,y+27),(x+dx-5,y+27)],RED)
    elif n==10:
        polygon([(x,y+31),(x+18,y+4),(x+31,y+24),(x+48,y+1),(x+70,y+31)],LAND)
        rect(x+21,y+17,30,16); rect(x+25,y+21,22,12,PAPER)
        line(x+8,y+5,x+8,y+30,RED,2); polygon([(x+8,y+5),(x+20,y+8),(x+8,y+12)],RED)
    elif n==11:
        for dx in (3,39):
            rect(x+dx,y+2,25,30,LAND)
            for dy in (8,14,20,26): line(x+dx+4,y+dy,x+dx+20,y+dy)
        line(x+23,y+3,x+47,y+30,RED,3); line(x+47,y+3,x+23,y+30,RED,3)
    elif n==12:
        for dy in (22,28,34):
            for dx in range(0,65,13): line(x+dx,y+dy,x+dx+7,y+dy-2,LAND,2)
        polygon([(x+12,y+14),(x+56,y+20),(x+45,y+28),(x+23,y+23)],INK)
        line(x+35,y+17,x+38,y+1); polygon([(x+38,y+2),(x+47,y+15),(x+36,y+14)],RED)
    elif n==13:
        circle(x+34,y+30,28,LAND); circle(x+34,y+30,19,INK); rect(x+4,y+30,60,29,PAPER)
        polygon([(x+28,y+32),(x+22,y+18),(x+32,y+23),(x+39,y+9),(x+47,y+32)],RED)
    else:
        rect(x+3,y+17,64,7,LAND)
        for dx in (8,53): rect(x+dx,y+24,8,10)
        line(x+20,y+30,x+49,y+30,RULE,2)
        circle(x+34,y+9,4); line(x+34,y+13,x+34,y+18,INK,2)
        line(x+34,y+14,x+28,y+18); line(x+34,y+14,x+40,y+18)
        line(x+34,y+7,x+30,y+1); line(x+34,y+7,x+39,y+1)

for idx,(heads,status,details) in enumerate(SCENES):
    x=15+(idx%7)*143
    y=248 if idx<7 else 713
    rect(x,y,136,1,INK)
    text(str(idx+1).zfill(2),x,y+5,1,RED)
    for j,h in enumerate(heads):
        assert tw(h,2)<=136, h
        text(h,x,y+17+j*17,2)
    illustration(idx+1,x+34,y+49)
    for j,d in enumerate(details):
        assert tw(d)<=136, d
        text(d,x,y+85+j*9)
    text(status,x,y+114,1,RED)

# Hand-defined geographic outlines in longitude/latitude. Equirectangular
# projection, with geography kept separate from the displaced numbered labels.
rect(15,374,994,327,SEA)
text('THE MAP / FOLLOW THE NUMBERED PINS',32,383,1)
text('HOW SURE: CONFIRMED = VERIFIED / REPORTED = OUTLET REPORT / CLAIM = UNVERIFIED',32,691,1,RED)
MX,MY,MW,MH=35,404,954,270

def project(lon,lat): return MX+(lon+180)/360*MW, MY+(82-lat)/140*MH
for lon in range(-180,181,30):
    a=project(lon,82); b=project(lon,-58); line(*a,*b,(214,217,201))
for lat in range(-40,81,20):
    a=project(-180,lat); b=project(180,lat); line(*a,*b,(214,217,201))
continents=[
[(-168,71),(-151,70),(-140,61),(-130,55),(-126,49),(-124,41),(-117,32),(-110,29),(-105,23),(-97,20),(-89,16),(-84,10),(-78,9),(-83,16),(-88,22),(-81,25),(-80,32),(-75,36),(-70,44),(-61,49),(-55,53),(-63,60),(-78,61),(-82,67),(-96,72),(-117,74),(-135,70)],
[(-73,59),(-45,60),(-21,71),(-28,81),(-49,83),(-63,76)],
[(-81,12),(-72,11),(-63,10),(-53,4),(-35,-6),(-39,-18),(-47,-26),(-53,-33),(-63,-40),(-68,-55),(-74,-50),(-73,-35),(-78,-17),(-81,-4)],
[(-10,36),(-9,43),(-2,48),(6,54),(8,58),(17,60),(27,71),(45,69),(61,73),(90,75),(117,73),(140,70),(168,66),(179,60),(162,54),(155,49),(142,45),(136,36),(128,35),(121,26),(119,20),(108,20),(109,11),(104,2),(99,6),(96,17),(89,22),(80,9),(74,18),(66,25),(57,25),(51,15),(43,13),(35,30),(27,37),(20,40),(14,41),(9,44),(3,42)],
[(-17,35),(-5,36),(10,37),(25,32),(33,31),(35,23),(43,12),(51,11),(43,0),(40,-12),(32,-25),(20,-35),(16,-29),(11,-17),(7,-3),(-5,5),(-16,14)],
[(112,-22),(114,-34),(130,-35),(138,-39),(147,-38),(154,-28),(146,-16),(135,-12),(128,-14),(122,-18)],
[(130,-3),(141,-2),(151,-6),(146,-10),(136,-8)],
[(47,-13),(50,-18),(47,-26),(44,-24)],
[(166,-34),(179,-40),(172,-46),(167,-46),(173,-40)],
[(137,35),(140,41),(145,45),(142,35),(132,32)],
[(-8,50),(-5,59),(0,58),(2,51)],
[(95,5),(103,-1),(106,-6),(102,-5)],[(106,-6),(119,-8),(114,-9),(106,-8)],
[(109,7),(117,5),(118,-3),(110,-4)],[(120,18),(124,12),(126,7),(123,8)],
]
for cont in continents:
    pts=[project(*p) for p in cont]
    polygon(pts,LAND)
    for a,b in zip(pts,pts[1:]+pts[:1]): line(*a,*b,(135,141,121))
# Quiet region names keep the ocean space useful without competing with pins.
for name,lon,lat in [('NORTH AMERICA',-122,57),('LATIN AMERICA',-65,-24),('EUROPE',12,73),('AFRICA',11,-12),('ASIA',94,62),('OCEANIA',136,-45),('MIDDLE EAST',60,0)]:
    px,py=project(lon,lat); text(name,int(px),int(py),1,center=True)
# The label offsets untangle London/Kyiv/Tunis and Hormuz/Riyadh/Balochistan.
pins=[(56,26,13,15),(47,25,-24,23),(-16,13,-12,9),(-98,31,-12,17),(-77,39,12,-13),(140,-5,12,12),(30,50,20,-13),(-67,10,10,8),(114,22,14,20),(66,28,22,-12),(-0.1,51,-26,-20),(10,37,-16,17),(119,32,26,-14),(-119,34,-20,-7)]
for n,(lon,lat,dx,dy) in enumerate(pins,1):
    px,py=project(lon,lat); px,py=round(px),round(py)
    cx,cy=px+dx,py+dy
    line(px,py,cx,cy,RED)
    circle(px,py,2,RED); circle(cx,cy,11,PAPER); circle(cx,cy,9,RED)
    text(str(n),cx,cy-3,1,PAPER,True)

# Exactly 26 briefs: B1-B26. Each occupies a single unbroken sentence.
BRIEFS=[
'MIDEAST/US: TRUMP WARNS OF FURTHER MILITARY ACTION AGAINST IRAN.',
'MIDEAST: VANCE MEETS GULF OFFICIALS; PEZESHKIAN OPEN TO TALKS.',
'US: JUDGE RULED FRIDAY KENNEDY CENTER CAN CLOSE FOR TWO YEARS.',
'US/BIZ: PANEL VOTES TO SUBPOENA LUTNICK; NVIDIA DELAYS REPORT.',
'US/CYBER: HANDALA STOLE JAIL DATA AND SENT PRISON BOMB THREATS.',
'MIDEAST: GAZA RAINS KILL BOY, 5; RELOCATION AREAS IN CRISIS.',
'EUROPE/MIDEAST: EU URGES ISRAEL TO RELEASE PALESTINIAN FUNDS.',
'EUROPE: RUBIO TELLS NATO RUSSIA IS NOT SERIOUS ABOUT PEACE.',
'EUROPE: UKRAINE ENFORCES ALL-DAY POWER CUTS AFTER GRID STRIKES.',
'EUROPE/BIZ: LAGARDE CHOSEN AS INCOMING WORLD ECONOMIC FORUM CHAIR.',
'LATIN AMERICA: EL SALVADOR TROOPS SET BASE NEAR PORT-AU-PRINCE.',
'TECH: FIRMS AGREE 10 AI PRINCIPLES AFTER TALKS WITH KING CHARLES.',
'EUROPE: HUNGARY PLANS RUSSIAN GAS EXIT BEFORE NOVEMBER 2027.',
'EUROPE: AFD POLITICIAN NAMED GERMAN INTELLIGENCE OVERSIGHT CHAIR.',
'EUROPE: CROATIA EPPO ACTS ON SUSPECTED MEDICAL PROCUREMENT GRAFT.',
'OCEANIA: AUSTRALIA ANNOUNCES FIRST DIET UPDATE IN OVER A DECADE.',
'EUROPE: SPAIN HANDS NATO ROMANIA AIR DEFENCE MISSION TO TURKIYE.',
'TECH: REPORT SAYS CHINA USED ARTEX AI IN GOVERNMENT HACK.',
'EUROPE: POLAND SIGNS SAFE MISSILE DEALS WITH LITHUANIA AND DUTCH.',
'EUROPE: UKRAINE CHIEF SAYS OPERATION WHALE FREED 37 SETTLEMENTS.',
'MIDEAST: ISRAEL KILLS SIX ARMED SUSPECTS AFTER DRONE FIRE IN SYRIA.',
'MIDEAST: TAYBEH LIGHTS TREE DAYS AFTER SETTLERS SET CHURCH FIRE.',
'MIDEAST/REPORTED: NYT SAYS IRAN DESTROYED A PATRIOT RADAR IN BAHRAIN.',
'MIDEAST/CLAIM: HOUTHIS SAY THEY HIT SAUDI AIRPORT, OIL LINE, BASES.',
'US: CHEF JIE CAI LIANG, BEATEN ON 25 NOVEMBER, DIED FRIDAY.',
'AFRICA: SOMALIA MPS SCUFFLE; PM REPLACES TWO MINISTERS BY DECREE.',
]
text('THE BRIEFING / ONE-LINE DISPATCHES',15,841,1)
rect(15,853,994,1,INK)
rect(509,859,1,115,RULE)
for i,b in enumerate(BRIEFS):
    assert tw(b)<=490, b
    text(b,15+(i//13)*507,861+(i%13)*9)

rect(15,984,994,37,RED)
text('DATE CHECK / EXCLUDED: NOT 5 DECEMBER NEWS',24,989,1,PAPER)
text('SAROV BLAST: 3 DEC, REPORTED 4 DEC / WOOLWORTHS 14M BREACH: 4 DEC / INDIA RATE TO 6%: 4 DEC',24,1000,1,PAPER)
text('MERCOSUR MONTEVIDEO DEAL: 4 DEC / KIM KEON HEE HOME: 4 DEC / EPSTEIN VOTE: 1 DEC',24,1011,1,PAPER)

# Detect unexpected text-text collisions before writing the artifact.
for i,(a,b,c,d,s) in enumerate(text_boxes):
    for e,f,g,h,t in text_boxes[i+1:]:
        assert not (a<g and e<c and b<h and f<d), ('text collision',s,t)

def chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
raw=b''.join(b'\0'+pixels[y*W*3:(y+1)*W*3] for y in range(H))
png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))+
     chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
assert len(png)<=1048576
out=os.environ.get('MAKEFUN_OUTPUT_DIR','.')
os.makedirs(out,exist_ok=True)
path=os.path.join(out,'entry.png')
with open(path,'wb') as f:
    f.write(png)
print(path, len(png), 'bytes', str(W)+'x'+str(H))

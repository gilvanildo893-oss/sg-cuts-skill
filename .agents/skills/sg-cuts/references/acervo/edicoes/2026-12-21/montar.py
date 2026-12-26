import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
ASSET = ROOT / "assets"
W, H, FPS = 720, 1280, 30
CYAN, WHITE, SOFT = "#56ebf5", "#f4fafc", "#9bb2bf"
INK, PANEL, LINE = "#081119", "#0d222e", "#285062"
GLOBE_SIZE = 544
NEWS = [
    ("", "", "", "", "", -60, 22),
    ("ESTADOS UNIDOS", "Controle de chips", "SENADO APROVOU", "SENADO DOS EUA • AP", "capitol", -77, 39),
    ("ESTADOS UNIDOS", "Experimento suspenso", "TESTE INTERNO DE IA", "OPENAI • RELATO PRELIMINAR", "", -122, 38),
    ("FILIPINAS", "Novo nome para vice", "VICENTE SOTTO", "MANILA BULLETIN • AP", "sotto", 121, 15),
    ("CRIMEIA", "Trens voltam à ponte", "ESTREITO DE KERCH", "AP • AUTORIDADES RUSSAS", "", 36.5, 45.3),
    ("GAZA", "Ajuda humanitária", "7 CAMINHÕES COM BARRACAS", "ASSOCIATED PRESS", "barrot", 34.3, 31.2),
    ("RD DO CONGO", "OMS pede tréguas", "SURTO DE EBOLA", "ORGANIZAÇÃO MUNDIAL DA SAÚDE", "tedros", 29.5, 0.5),
    ("EQUADOR", "Deslizamento", "19 MORTES EM SAN VICENTE", "EL COMERCIO • AP", "", -80.4, -0.6),
    ("BRASIL", "Sarney apresenta melhora", "SÃO PAULO", "METRÓPOLES • ASSESSORIA", "sarney", -46.6, -23.55),
    ("CULTURA", "Frankie Valli", "1934–2026", "REUTERS • AP", "valli", -74, 40.7),
]
CURIO = [
    ("AMAPÁ", "", "", "BIBLIOTECA NACIONAL DA FRANÇA"),
    ("RIO OIAPOQUE", "Ponte binacional", "378 METROS", "DNIT • BIBLIOTECA NACIONAL DA FRANÇA"),
    ("BRASIL × FRANÇA", "A maior fronteira", "730 KM DE DIVISA", "BIBLIOTECA NACIONAL DA FRANÇA"),
    ("RIO OIAPOQUE", "Da catraia à ponte", "2011 → 2017", "DNIT • BIBLIOTECA NACIONAL DA FRANÇA"),
    ("AMAPÁ", "A França faz fronteira aqui", "AMAZÔNIA", "BIBLIOTECA NACIONAL DA FRANÇA"),
]
PHOTO_CREDIT = {
    "capitol":"Architect of the Capitol",
    "sotto":"Senado das Filipinas",
    "barrot":"Ministério da Europa e dos Negócios Estrangeiros da França",
    "tedros":"Lula Oficial · CC BY-SA 2.0",
    "sarney":"Jefferson Rudy / Agência Senado · CC BY 2.0",
    "valli":"SolarScott · CC BY 2.0",
    "ponte":"Rômulo Ferreira · CC BY 2.0",
}
PICTURES = {}
for picture in ASSET.glob("*.jpg"):
    with Image.open(picture) as image:
        PICTURES[picture.stem] = image.convert("RGB")

@lru_cache(maxsize=None)
def font(size, weight="bold"):
    file = {"bold":"arialbd.ttf","regular":"arial.ttf","mono":"consola.ttf"}[weight]
    return ImageFont.truetype(f"C:/Windows/Fonts/{file}", size)

def txt(draw, p, line, size, fill=WHITE, anchor="lt", weight="bold", stroke=0):
    draw.text(p, line, fill=fill, font=font(size,weight), anchor=anchor,
              stroke_width=stroke, stroke_fill=INK)

def wrap(draw, text, size, width):
    rows, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and draw.textlength(trial,font=font(size)) > width:
            rows.append(current)
            current = word
        else:
            current = trial
    return rows + ([current] if current else [])

def ease(t):
    t = max(0,min(1,t))
    return t*t*(3-2*t)

def blend(a,b,s):
    return a + (b-a)*s

def color(base, highlight, factor):
    a = [int(base[i:i+2],16) for i in (1,3,5)]
    b = [int(highlight[i:i+2],16) for i in (1,3,5)]
    return tuple(round(blend(x,y,factor)) for x,y in zip(a,b))

def background():
    y,x = np.mgrid[:H,:W].astype(np.float32)
    r = np.sqrt(((x-357)/560)**2 + ((y-544)/920)**2)
    a = np.array([7,14,22]); b = np.array([9,29,38])
    v = np.maximum(0,1-r)[...,None]
    return Image.fromarray(np.uint8(a+(b-a)*v))

BKG = background()
DATA = json.loads((ASSET / "world.geojson").read_text(encoding="utf-8"))

def border_france_brazil():
    countries = {}
    for feature in DATA["features"]:
        name = feature["properties"].get("ADMIN")
        if name not in {"Brazil", "France"}:
            continue
        g = feature["geometry"]
        polygons = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        borders = set()
        for polygon in polygons:
            for ring in polygon:
                for a, b in zip(ring, ring[1:]):
                    if all(-56 < p[0] < -50 and 0 < p[1] < 6 for p in (a,b)):
                        borders.add(tuple(sorted((tuple(a),tuple(b)))))
        countries[name] = borders
    graph = {}
    for a,b in countries["Brazil"] & countries["France"]:
        graph.setdefault(a,[]).append(b)
        graph.setdefault(b,[]).append(a)
    endpoints = [p for p,neighbors in graph.items() if len(neighbors)==1]
    current = min(endpoints)
    path, previous = [], None
    while current is not None:
        path.append(current)
        following = [p for p in graph[current] if p != previous]
        previous, current = current, following[0] if following else None
    return path

BR_FR = border_france_brazil()

def make_world():
    size = (2400,1200)
    img = Image.new("RGB",size,(11,27,39))
    d = ImageDraw.Draw(img)
    def pt(p):
        return (int((p[0]+180)*size[0]/360), int((90-p[1])*size[1]/180))
    for lat in range(-75,90,15):
        yy = pt([0,lat])[1]
        d.line((0,yy,size[0],yy), fill=(22,48,61), width=1)
    for lon in range(-180,180,15):
        xx = pt([lon,0])[0]
        d.line((xx,0,xx,size[1]), fill=(22,48,61), width=1)
    for area in DATA["features"]:
        shape = area["geometry"]
        groups = [shape["coordinates"]] if shape["type"] == "Polygon" else shape["coordinates"]
        for polygon in groups:
            if not polygon:
                continue
            outer = [pt(p) for p in polygon[0]]
            if len(outer) < 3:
                continue
            d.polygon(outer, fill=(34,66,77), outline=(67,115,128), width=1)
            for hole in polygon[1:]:
                if len(hole) >=3:
                    d.polygon([pt(p) for p in hole],fill=(11,27,39))
    return np.asarray(img)

MAP = make_world()
ry, rx = np.mgrid[:GLOBE_SIZE,:GLOBE_SIZE].astype(np.float32)
xx = (rx-GLOBE_SIZE/2)/(GLOBE_SIZE/2-2)
yy = (GLOBE_SIZE/2-ry)/(GLOBE_SIZE/2-2)
MASK = xx**2+yy**2 <= 1
zz = np.sqrt(np.maximum(0,1-xx**2-yy**2))
GLOBE_MASK = Image.fromarray(np.uint8(MASK)*255)
LIGHT = (0.63 + 0.39*zz + 0.09*yy - 0.06*xx)[...,None]

def globe(img, lon, lat, y=382, size=544, x=None):
    x = (W-size)//2 if x is None else x
    l,r = math.radians(lon), math.radians(lat)
    world_lon = np.arctan2(xx,zz*math.cos(r)-yy*math.sin(r)) + l
    world_lat = np.arcsin(np.clip(yy*math.cos(r)+zz*math.sin(r),-1,1))
    u = ((world_lon/(2*np.pi)+0.5)%1*MAP.shape[1]).astype(np.float32)
    v = ((0.5-world_lat/np.pi)*MAP.shape[0]).astype(np.float32)
    sphere = cv2.remap(MAP,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    image = Image.fromarray(np.uint8(np.clip(sphere*LIGHT,0,255)))
    mask = GLOBE_MASK
    if size != GLOBE_SIZE:
        image = image.resize((size,size),Image.Resampling.BILINEAR)
        mask = mask.resize((size,size),Image.Resampling.BILINEAR)
    img.paste(image,(x,y),mask)
    d = ImageDraw.Draw(img)
    d.ellipse((x,y,x+size,y+size),outline="#397383",width=2)
    return x+size/2, y+size/2

def route(draw, x,y,t):
    r = 14+18*((t*0.70)%1)
    draw.ellipse((x-r,y-r,x+r,y+r),outline=color("#203644",CYAN,0.55),width=2)
    draw.ellipse((x-5,y-5,x+5,y+5),fill=CYAN)
    draw.line((x+10,y-6,x+46,y-38,x+132,y-38),fill=CYAN,width=2)

@lru_cache(maxsize=64)
def crop_image(name,w,h):
    return ImageOps.fit(PICTURES[name],(w,h),Image.Resampling.LANCZOS,centering=(.50,.42))

def photo(img,name,x,y,w,h,t):
    d = ImageDraw.Draw(img)
    if name not in PICTURES:
        return
    dy = round(36*(1-ease(t*2.1)))
    y += dy
    d.rounded_rectangle((x-4,y-4,x+w+4,y+h+4),radius=9,fill=LINE)
    d.rounded_rectangle((x+10,y+11,x+w+16,y+h+16),radius=9,fill="#050d14")
    pad = 24
    picture = crop_image(name,w+pad,h+pad)
    drift = round(pad*ease(t/9))
    img.paste(picture.crop((drift,pad//2,drift+w,pad//2+h)),(x,y))
    d = ImageDraw.Draw(img)
    label = PHOTO_CREDIT.get(name,"")
    d.rectangle((x,y+h-30,x+w,y+h),fill="#0b1820")
    txt(d,(x+8,y+h-24),f"ARQUIVO · {label}",13,WHITE,weight="regular")

def pill(d,x,y,label,selected=True):
    width = round(d.textlength(label,font=font(21))) + 34
    d.rounded_rectangle((x,y,x+width,y+35),radius=10,fill=CYAN if selected else INK,outline=CYAN)
    txt(d,(x+17,y+7),label,21,INK if selected else CYAN)
    return width

def shape_box(d,x,y,w,h,label,sub=None):
    d.rounded_rectangle((x+8,y+9,x+w+8,y+h+9),radius=12,fill="#051018")
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill=PANEL,outline=LINE,width=2)
    txt(d,(x+20,y+17),label,27,WHITE)
    if sub:
        txt(d,(x+20,y+56),sub,19,SOFT,weight="regular")

def chip(d,x,y,angle,mode):
    sine = math.sin(angle)
    p = [(x-115,y-48),(x+49,y-79),(x+126,y+33),(x-39,y+66)]
    p = [(a,b+round(sine*(i-1)*5)) for i,(a,b) in enumerate(p)]
    d.polygon([(a,b+21) for a,b in p],fill="#042a36")
    for j in range(12):
        q = (j+0.5)/12
        for a,b,sign in [(p[0],p[1],-1),(p[3],p[2],1)]:
            xx0,yy0 = blend(a[0],b[0],q),blend(a[1],b[1],q)
            d.line((xx0,yy0,xx0+sign*14,yy0+sign*19),fill=CYAN,width=3)
    d.polygon(p,fill=PANEL,outline=CYAN,width=2)
    d.rounded_rectangle((x-40,y-29,x+49,y+26),radius=8,outline="#67aeba",width=2)
    if mode=="rings":
        d.ellipse((x-74,y-105,x-15,y-29),outline=CYAN,width=5)
        d.ellipse((x-26,y-98,x+33,y-22),outline=WHITE,width=5)

def train(d,t):
    for j in range(2):
        yy = 712+j*14
        d.line((66,yy,649,yy),fill=SOFT,width=3)
    for x in range(67,650,24):
        d.line((x,705,x,733),fill=LINE,width=2)
    x = 80+((t*50)%395)
    for j in range(3):
        px=x+j*44
        d.rounded_rectangle((px,681,px+39,714),radius=5,fill=CYAN if j==0 else PANEL,outline=CYAN,width=2)
        d.ellipse((px+5,710,px+13,719),fill=WHITE)
        d.ellipse((px+25,710,px+33,719),fill=WHITE)

def convoy(d,t):
    for i in range(7):
        x=65+(i%4)*145
        y=732+(i//4)*70
        tone=CYAN if i<=int(t*2)%8 else LINE
        d.rounded_rectangle((x,y,x+64,y+28),radius=4,fill=PANEL,outline=tone,width=2)
        d.polygon([(x+64,y+8),(x+79,y+8),(x+89,y+18),(x+89,y+28),(x+64,y+28)],fill=tone)
        d.ellipse((x+12,y+23,x+24,y+35),fill=WHITE)
        d.ellipse((x+70,y+23,x+82,y+35),fill=WHITE)

def header(d,show):
    d.line((42,117,678,117),fill=LINE,width=1)
    txt(d,(44,80),"MUNDO HOJE" if show=="mundo" else "CURIOSIDADES",24,CYAN)
    txt(d,(676,83),"21 DEZ 2026",19,SOFT,"rt",weight="mono")

def headline(d,title):
    for i,line in enumerate(wrap(d,title,59,620)):
        txt(d,(45,178+i*70),line,59)

def footer(d,source):
    txt(d,(29,1149),f"FONTE  {source}",15,SOFT,weight="mono")
    txt(d,(29,1174),"MAPA  NATURAL EARTH",12,"#637d89",weight="mono")

def caption(d,row,t):
    current = next((c for c in row["captions"] if c[0]<=t<c[1]),None)
    if current is None:
        return
    rows = wrap(d,current[2],35,594)
    y0 = 970 - (len(rows)-1)*19
    d.rounded_rectangle((48,y0-16,672,y0+len(rows)*41+11),radius=14,fill="#09151d",outline="#173541",width=1)
    for i,line in enumerate(rows):
        txt(d,(360,y0+i*41),line,35,WHITE,"mt",stroke=1)

def news_frame(i,t,span,row):
    img=BKG.copy()
    d=ImageDraw.Draw(img)
    header(d,"mundo")
    if not i:
        txt(d,(360,196),"MUNDO HOJE",78,WHITE,"mt")
        txt(d,(360,292),"SEGUNDA-FEIRA · 21 DE DEZEMBRO",24,CYAN,"mt")
        k=ease(t/max(span,1))
        lon,lat=blend(-50,-77,k),blend(12,39,k)
        x,y = globe(img,lon,lat,352,580)
        delta=math.radians(-77-lon)
        view,goal=math.radians(lat),math.radians(39)
        x+=288*math.cos(goal)*math.sin(delta)
        y-=288*(math.cos(view)*math.sin(goal)-math.sin(view)*math.cos(goal)*math.cos(delta))
        d=ImageDraw.Draw(img)
        route(d,x,y,t)
        txt(d,(x+54,y-63),"WASHINGTON",17,WHITE,weight="mono")
        caption(d,row,t)
        return img
    region,title,badge,source,name,lon,lat=NEWS[i]
    last_lon,last_lat=NEWS[i-1][-2:]
    k=ease(t/0.9)
    x,y=globe(img,blend(last_lon,lon,k)+t*0.22,blend(last_lat,lat,k),330,560)
    d=ImageDraw.Draw(img)
    route(d,x,y,t)
    pill(d,45,134,region,False)
    headline(d,title)
    if name=="capitol":
        if t < max(5.7,span*0.48):
            photo(img,name,111,412,499,295,t)
            d=ImageDraw.Draw(img)
            shape_box(d,96,741,526,99,"APROVADO NO SENADO","A votação foi unânime")
        else:
            chip(d,360,610,t*1.4,"")
            shape_box(d,104,724,512,104,"AINDA VAI À CÂMARA","Controle proposto para chips avançados")
    elif i==2:
        chip(d,360,610,t*1.1,"rings" if t>1.8 else "")
        shape_box(d,110,745,500,94,"TESTE SUSPENSO","Ilustração do relato da empresa")
    elif i==3:
        photo(img,name,243,361,234,335,t)
        d=ImageDraw.Draw(img)
        shape_box(d,105,730,510,100,badge,"Indicação depende do Congresso")
    elif i==4:
        train(d,t)
        shape_box(d,106,774,508,91,"TRÁFEGO FERROVIÁRIO","Retomado, segundo autoridades russas")
    elif i==5:
        photo(img,name,252,367,216,285,t)
        d=ImageDraw.Draw(img)
        convoy(d,t)
        txt(d,(360,851),badge,23,CYAN,"mt")
    elif i==6:
        photo(img,name,249,366,222,303,t)
        d=ImageDraw.Draw(img)
        shape_box(d,95,728,530,100,badge,"Violência dificulta resposta ao surto")
    elif i==7:
        for j in range(4):
            r=48+j*20+12*((t*0.5)%1)
            d.ellipse((360-r,596-r,360+r,596+r),outline=color("#162a35",CYAN,0.28-j*0.035),width=2)
        txt(d,(360,535),"19",110,CYAN,"mt")
        txt(d,(360,652),"MORTES EM SAN VICENTE",25,WHITE,"mt")
        shape_box(d,113,754,494,94,"MANABÍ, COSTA DO PACÍFICO","Balanço do deslizamento")
    else:
        photo(img,name,143,365,434,327,t)
        d=ImageDraw.Draw(img)
        shape_box(d,118,731,484,95,badge,"Sírio-Libanês · boletim e assessoria" if i==8 else "Voz dos Four Seasons")
    footer(d,source)
    caption(d,row,t)
    return img

def curio_frame(i,t,span,row):
    from visual_curiosidade import render
    return render(i,t,span,row,BKG,(txt,caption,footer,font),BR_FR)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("show",choices=["mundo","curiosidade"])
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args()
    news=args.show=="mundo"
    draw_frame=news_frame if news else curio_frame
    if args.preview:
        frames=[draw_frame(i,2.5,10,{"captions":[[0,10,"Uma das notícias de hoje."]]})
                for i in range(len(NEWS) if news else len(CURIO))]
        preview=Image.new("RGB",(216*5,384*math.ceil(len(frames)/5)))
        for i,frame in enumerate(frames):
            preview.paste(frame.resize((216,384),Image.Resampling.LANCZOS),((i%5)*216,(i//5)*384))
        preview.save(ROOT/f"{args.show}-conferencia.jpg",quality=89)
        return
    timeline=json.loads((ROOT/f"{args.show}-timeline.json").read_text(encoding="utf-8"))
    audio=ROOT/f"{args.show}-mix.wav"
    output=ROOT/("SG Cuts - Mundo Hoje - 21-12.mp4" if news else "SG Cuts - A ponte para a Franca.mp4")
    launcher=Path.home()/".codex/tools/ffmpeg-gpu/render_gpu.py"
    import sys
    args_encode=[sys.executable,str(launcher),"--mode","hybrid","--","-nostdin","-v","error","-y",
        "-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(audio),
        "-vf","format=nv12,hwupload_cuda,scale_cuda=1080:1920:interp_algo=bicubic",
        "-c:v","h264_nvenc","-gpu","0","-preset","p5","-tune","hq","-rc","vbr","-cq","19","-b:v","0",
        "-profile:v","high","-color_range","tv","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
        "-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart","-shortest",
        "-metadata","comment=Motion graphics editorial. Narracao sintetica local.",str(output)]
    with subprocess.Popen(args_encode,stdin=subprocess.PIPE) as encoder:
        index=0
        for frame in range(math.ceil(timeline[-1]["end"]*FPS)):
            timestamp=frame/FPS
            while index+1<len(timeline) and timestamp>=timeline[index]["end"]:
                index+=1
                print(args.show,"cena",index+1,"/",len(timeline),flush=True)
            row=timeline[index]
            canvas=draw_frame(index,timestamp-row["start"],row["end"]-row["start"],row)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("GPU encode failed")

if __name__=="__main__":
    main()

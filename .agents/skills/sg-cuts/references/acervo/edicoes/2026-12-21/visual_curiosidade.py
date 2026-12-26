import math
from pathlib import Path
import json

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance,ImageFilter

ROOT=Path(__file__).resolve().parent
W,H=720,1280
CYAN="#55ebf4"
WHITE="#f4fafd"
INK="#0a151b"

def colored(path):
    if not path.exists():
        return None
    with Image.open(path) as image:
        return ImageEnhance.Color(image.convert("RGB")).enhance(1.12)

ASSET=ROOT/"assets"
NASA=colored(ASSET/"nasa-world.jpg")
ORBIT=colored(ASSET/"sentinel-oiapoque.jpg")
META_PATH=ASSET/"sentinel-meta.json"
META=json.loads(META_PATH.read_text(encoding="utf-8")) if META_PATH.exists() else None
LOCAL_EXT=tuple(META["bounds"]) if META else None
PHOTOS={key:colored(ASSET/f"{key}.jpg") for key in ("ponte","ponte2","ponte3")}
PHOTO_AUTHORS=json.loads((ASSET/"credits.json").read_text(encoding="utf-8"))
LOCATION=(-51.8256,3.8569)
countries=json.loads((ASSET/"world.geojson").read_text(encoding="utf-8"))
france=next(item["geometry"]["coordinates"] for item in countries["features"] if item["properties"]["ADMIN"]=="France")
GUIANA=next(shape[0] for shape in france if any(-54.4<a<-52.5 and 2.0<b<5.8 for a,b,*_ in shape[0]))

def raise_guiana(media,mapped,height):
    outline=[mapped(*point) for point in GUIANA]
    relief=Image.new("L",media.size,0)
    ImageDraw.Draw(relief).polygon(outline,fill=255)
    shadow=Image.new("L",media.size,0)
    ImageDraw.Draw(shadow).polygon([(x+14,y+22) for x,y in outline],fill=110)
    media.paste("#030e10",(0,0),shadow.filter(ImageFilter.GaussianBlur(9)))
    original=media.copy()
    draw=ImageDraw.Draw(media)
    for step in range(height):
        tone=(15+int(step*.49),48+int(step*.55),46+int(step*.35))
        draw.polygon([(x,y-step) for x,y in outline],fill=tone)
    media.paste(original,(0,-height),relief)
    ImageDraw.Draw(media).line([(x,y-height) for x,y in outline],fill=CYAN,width=2,joint="curve")
    return media

def ease(t):
    x=max(0,min(1,t))
    return x*x*(3-2*x)

def scope_photo(name,t,pan=1):
    im=PHOTOS[name]
    if im is None:
        im=PHOTOS["ponte"]
    w,h=im.size
    requested_h=h*(.92-.05*ease(t/6))
    requested_w=requested_h*W/984
    left=(w-requested_w)*(.44+pan*.13*ease(t/7))
    top=(h-requested_h)*.49
    buffer=im.crop((left,top,left+requested_w,top+requested_h))
    return buffer.resize((W,984),Image.Resampling.LANCZOS)

def map_plane(image,extent,view,tilt=0):
    west,south,east,north=extent
    v_w,v_s,v_e,v_n=view
    rw,rh=image.size
    def pixel(lon,lat):
        return ((lon-west)*rw/(east-west),(north-lat)*rh/(north-south))
    source=np.float32([pixel(v_w,v_n),pixel(v_e,v_n),pixel(v_e,v_s),pixel(v_w,v_s)])
    shape=np.float32([[-45+tilt*129,81*tilt],[W+45-tilt*129,81*tilt],
                      [W+110*tilt,984],[-110*tilt,984]])
    homography=cv2.getPerspectiveTransform(source,shape)
    if view==LOCAL_EXT:
        original=np.asarray(image)
    else:
        min_x,min_y=np.floor(source.min(axis=0)).astype(int)
        max_x,max_y=np.ceil(source.max(axis=0)).astype(int)
        original=np.asarray(image.crop((min_x,min_y,max_x+1,max_y+1)))
        translation=np.array([[1,0,min_x],[0,1,min_y],[0,0,1]],dtype=np.float64)
        homography_for_image=homography@translation
    if view==LOCAL_EXT:
        homography_for_image=homography
    pixels=cv2.warpPerspective(original,homography_for_image,(W,984),flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)
    def located(lon,lat):
        out=homography@np.array([*pixel(lon,lat),1.0])
        return (float(out[0]/out[2]),float(out[1]/out[2]))
    return Image.fromarray(pixels),located

def add_depth(img,media,t,depth=0):
    img.paste(media,(0,102))
    d=ImageDraw.Draw(img)
    if depth:
        d.polygon([(0,875),(720,875),(720,924),(0,933)],fill="#222d25")
        d.line((0,876,720,876),fill="#6e7c61",width=3)
    img.paste(GRADIENT,(0,0),GRADIENT_MASK)
    return ImageDraw.Draw(img)

rr=np.arange(H)
opacity=np.clip(np.maximum((150-rr)/150,np.clip((rr-861)/300,0,1)),0,1)
GRADIENT=Image.new("RGB",(W,H),INK)
GRADIENT_MASK=Image.fromarray(np.uint8(np.broadcast_to((opacity*255)[:,None],(H,W))))

def draw_marker(d,p,label,txt,t,label_x=None,label_y=None):
    x,y=p
    lx=round(x+24 if label_x is None else label_x)
    ly=round(y-87 if label_y is None else label_y)
    r=12+18*((t*0.6)%1)
    d.ellipse((x-r,y-r,x+r,y+r),outline=CYAN,width=2)
    d.ellipse((x-7,y-7,x+7,y+7),fill=CYAN,outline=WHITE,width=1)
    d.line((x,y,lx+12,ly+38),fill=CYAN,width=2)
    width=27+round(d.textlength(label,font=FNT(23)))
    d.rounded_rectangle((lx,ly,lx+width,ly+39),radius=6,fill=INK,outline=CYAN,width=2)
    txt(d,(lx+13,ly+8),label,23,WHITE)

FNT=None
def render(i,t,span,row,base,functions,border):
    global FNT
    txt,caption,footer,FNT=functions
    img=base.copy()
    if i==0:
        d=add_depth(img,scope_photo("ponte3",t),t)
        txt(d,(41,65),"CURIOSIDADES",24,CYAN)
        draw_marker(d,(144,695),"BRASIL",txt,t,56,755)
        if t>1.25:
            draw_marker(d,(490,515),"FRANÇA",txt,t,470,419)
        txt(d,(39,846),"PONTE SOBRE O OIAPOQUE",29,WHITE,stroke=2)
        txt(d,(29,1170),"FOTO  " + ((PHOTO_AUTHORS.get("ponte3") or {}).get("author") or "WIKIMEDIA COMMONS")[:65],13,"#8da6ae",weight="mono")
    elif i==1 and ORBIT is not None and LOCAL_EXT:
        tilt=.68*ease((t-1.2)/4.1)
        lon,lat=LOCATION
        z=1-.44*ease(t/3.8)
        view=(lon-.036*z,lat-.043*z,lon+.036*z,lat+.048*z)
        media,mapped=map_plane(ORBIT,LOCAL_EXT,view,tilt)
        d=add_depth(img,media,t,depth=tilt>.25)
        x,y=mapped(*LOCATION)
        draw_marker(d,(x,y+102),"RIO OIAPOQUE",txt,t,364,303)
        txt(d,(37,67),"AMAPÁ  /  AMAZÔNIA",22,CYAN,stroke=2)
        txt(d,(360,743),"378 M",100,WHITE,"mt",stroke=2)
        txt(d,(360,850),"OIAPOQUE  →  SAINT-GEORGES",23,CYAN,"mt",stroke=2)
        txt(d,(29,1170),"IMAGEM  COPERNICUS SENTINEL-2",13,"#8da6ae",weight="mono")
    elif i in (1,2,4) and NASA is not None:
        scale=1-.34*ease(t/6)
        x,y=-53.8,2.85
        view=(x-10*scale,y-12*scale,x+10*scale,y+12*scale)
        media,mapped=map_plane(NASA,(-180,-90,180,90),view,.22+0.22*ease(t/5))
        lift=round(34*ease((t-.9)/1.4)) if i==2 and t<span*.60 else 0
        if lift:
            media=raise_guiana(media,mapped,lift)
        d=add_depth(img,media,t)
        coords=[(a,b+102-lift) for a,b in (mapped(*pair) for pair in border)]
        trace=max(2,min(len(coords),round(ease(t/2.7)*len(coords))))
        d.line(coords[:trace],fill="#153642",width=11,joint="curve")
        d.line(coords[:trace],fill=CYAN,width=5,joint="curve")
        if i==4 or t>1.5:
            xx,yy=mapped(*LOCATION)
            draw_marker(d,(xx,yy+102-lift),"OIAPOQUE",txt,t,496,365)
        txt(d,(40,68),"FRONTEIRA BRASIL–FRANÇA",25,CYAN,stroke=2)
        gx,gy=mapped(-53.0,4.0)
        draw_marker(d,(gx,gy+102-lift),"GUIANA FRANCESA",txt,t,64,347)
        txt(d,(50,598),"BRASIL",48,WHITE,stroke=3)
        if i==2 and t>span*.54:
            d.rounded_rectangle((66,688,655,877),radius=13,fill="#0b1d25",outline="#3b6973",width=2)
            txt(d,(91,705),"FRONTEIRAS TERRESTRES DA FRANÇA",18,CYAN)
            for k,(label,value) in enumerate([("BRASIL",730),("ESPANHA",623)]):
                yy=743+k*57
                txt(d,(91,yy),label,23,WHITE)
                x2=219+int(value*.44*ease((t-span*.54)/1.0))
                d.rounded_rectangle((219,yy+2,max(222,x2),yy+25),radius=6,fill=CYAN if k==0 else "#859b9e")
                txt(d,(632,yy),f"{value} KM",22,WHITE,"rt")
        else:
            txt(d,(360,790),"A MAIOR FRONTEIRA DA FRANÇA",31,WHITE,"mt",stroke=2)
        txt(d,(29,1170),"IMAGEM  NASA EARTH OBSERVATORY",13,"#8da6ae",weight="mono")
    else:
        name="ponte2" if t<span*.39 else "ponte3"
        d=add_depth(img,scope_photo(name,t,pan=-1 if name=="ponte2" else 1),t)
        txt(d,(42,65),"RIO OIAPOQUE",24,CYAN)
        if t<span*.39:
            draw_marker(d,(516,753),"TRAVESSIA PELO RIO",txt,t,365,633)
        else:
            factor=ease((t-span*.39)/3.0)
            d.rounded_rectangle((72,703,648,884),radius=12,fill="#0b1d25",outline="#3b6973",width=2)
            d.line((157,796,568,796),fill="#466675",width=3)
            d.line((157,796,157+411*factor,796),fill=CYAN,width=4)
            for x,year,label in [(157,"2011","PONTE PRONTA"),(568,"2017","ABERTA AO TRÁFEGO")]:
                d.ellipse((x-6,790,x+6,802),fill=WHITE)
                txt(d,(x,732),year,49,WHITE,"mt")
                txt(d,(x,830),label,17,CYAN,"mt")
        author=(PHOTO_AUTHORS.get(name) or {}).get("author","WIKIMEDIA COMMONS")
        txt(d,(29,1170),"FOTO  "+author[:65],13,"#8da6ae",weight="mono")
    txt(d,(29,1146),"FONTE  DNIT · BIBLIOTECA NACIONAL DA FRANÇA",15,"#a8bbc2",weight="mono")
    caption(d,row,t)
    return img

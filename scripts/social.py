"""Compose an offline 3:4 photo carousel using the finished sticker files."""
import argparse
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw
from pack import font_path, label, place, read


def render(plan, source, out, font=None):
    c = json.loads(plan.read_text(encoding="utf-8-sig"))
    s = c.get("social",{})
    face = font_path(font)
    names = c.get("meanings",c["labels"])
    n = len(names)
    if n < 1 or n != len(c["labels"]):
        raise ValueError("核对底稿和数量")
    paper, accent, ink, pop = s.get("palette",["#fff5dc","#ffbf3c","#462618","#b63523"])
    def asset(i,folder="无字"):
        if not 1<=i<=n:
            raise ValueError("表情编号超出范围")
        return read(source/folder/f"{i:02}.png")
    def canvas(bg):
        nonlocal pic,d
        pic = Image.new("RGBA",(1200,1600),bg)
        d = ImageDraw.Draw(pic)
    def line(txt,x,y,size,w=1060,color=None,border=0):
        label(pic,txt,(x,y),face,size,w,color or ink,border)
    def pill(txt,x,y,w,bg,fg):
        d.rounded_rectangle((x-w//2,y-44,x+w//2,y+44),44,fill=bg)
        line(txt,x,y,40,w-40,fg)
    def star(x,y,r,color):
        d.polygon([(x,y-r),(x+r*.24,y-r*.24),(x+r,y),(x+r*.24,y+r*.24),
                   (x,y+r),(x-r*.24,y+r*.24),(x-r,y),(x-r*.24,y-r*.24)],fill=color)
    pages=[]
    def finish(name):
        pages.append((name,pic.convert("RGB")))
    def header(title,subtitle):
        canvas(paper)
        line(title,600,139,104)
        line(subtitle,600,273,49,1040,pop)
        d.line((80,360,1120,360),fill=ink,width=3)
    pic=d=None
    canvas(accent)
    pill(s.get("badge",f"{n} 张微信表情"),600,118,530,ink,paper)
    line(s.get("headline",c["title"]),600,320,173,1110,ink,9)
    line(s.get("subtitle",c.get("album",{}).get("tagline","我的聊天表情包")),600,501,64)
    d.ellipse((50,608,1150,1708),fill=paper)
    for x,y,r in [(118,755,52),(1040,661,48),(1092,856,27),(135,1300,31)]:
        star(x,y,r,pop)
    hero=read(plan.parent/s["hero"]) if s.get("hero") else asset(s.get("lead",1))
    place(pic,hero,(100,598,1000,994))
    finish("主题封面")
    chats=s.get("chats",[])
    if chats:
        header(s.get("chat_title","聊天时这样用"),s.get("chat_sub","一句话，换一个表情"))
        for j,(i,question) in enumerate(chats[:3]):
            y=413+j*381
            d.rounded_rectangle((62,y,1138,y+342),60,fill="white")
            d.rounded_rectangle((112,y+65,726,y+201),48,fill=paper)
            d.polygon([(160,y+185),(151,y+227),(219,y+185)],fill=paper)
            line(question,419,y+133,52,560)
            line(c['labels'][i-1] or names[i-1],419,y+264,46,550,pop)
            place(pic,asset(i),(775,y+12,316,316))
        finish("聊天现场")
    ids=s.get("picks",list(range(1,min(n,4)+1)))
    if len(ids)==4:
        header(s.get("pick_title","这四张最常用"),s.get("pick_sub","今天的心情，挑一张发出去"))
        for j,i in enumerate(ids):
            x,y=64+548*(j%2),416+563*(j//2)
            d.rounded_rectangle((x,y,x+524,y+538),63,fill=accent if j in (0,3) else "white")
            place(pic,asset(i),(x+52,y+16,420,390))
            pill(c['labels'][i-1] or names[i-1],x+262,y+462,380,ink,paper)
        finish("表情特写")
    for start in range(0,n,16):
        count=min(16,n-start)
        cols=4 if count>9 else 3 if count>4 else 2
        rows=math.ceil(count/cols)
        header(s.get("index_title",c["title"]),f"全套 {n} 张  ·  {start+1:02} — {start+count:02}")
        w,h=1104//cols,1152//rows
        for j in range(count):
            i=start+j+1
            x,y=48+j%cols*w,388+j//cols*h
            place(pic,asset(i),(x+10,y+4,w-20,h-65))
            line(names[i-1] or f"{i:02}",x+w//2,y+h-32,39,w-14)
        finish("全套图鉴")
    zpath=out.parent/(out.name+".zip")
    if out.exists() or zpath.exists():
        raise FileExistsError("请换新目录")
    out.mkdir(parents=True)
    proof=Image.new("RGB",(300*len(pages),400))
    with ZipFile(zpath,"x",ZIP_DEFLATED) as z:
        for k,(name,page) in enumerate(pages,1):
            path=out/f"{k:02}-{name}.png"
            page.save(path)
            z.write(path,path.name)
            proof.paste(page.resize((300,400),Image.Resampling.LANCZOS),((k-1)*300,0))
    proof.save(out.parent/(out.name+"-预览.jpg"),quality=95)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("plan","source","out"):
        parser.add_argument(field,type=Path)
    parser.add_argument("--font")
    render(**vars(parser.parse_args()))

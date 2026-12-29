"""Compose an offline 3:4 photo carousel using the finished sticker files."""
import argparse
import workflow
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw
from pack import font_path, label, place, read


def render(plan, source, out, font=None, layout=None, original=None, allow_original=False, copy=False):
    with workflow.stage(out) as dest:
        build(plan,source,dest,font,layout,original,allow_original,copy)


def build(plan,source,out,font,layout,original,allow_original,copy):
    c = json.loads(plan.read_text(encoding="utf-8-sig"))
    s = c.get("social",{})
    origin=workflow.verify(plan,c,source)
    layout=layout or s.get("layout","classic")
    if layout not in ("classic","magazine","chat","compare"):
        raise ValueError("未知版式")
    if original and not allow_original:
        raise ValueError("使用原照需要单独授权 --allow-original")
    use_photo = bool(original and allow_original)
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
    if layout!="classic" and (len(s.get("chats",[]))!=3 or len(set(s.get("picks",[])))!=4 or len(s["picks"])!=4):
        raise ValueError("请配置三组 chats 和四个不同 picks")
    for i,q in s.get("chats",[]):
        if not 1<=i<=n or not q.strip():
            raise ValueError("聊天编号或问题无效")
    canvas(accent)
    pill(s.get("badge",f"{n} 张微信表情"),600,118,530,ink,paper)
    line(s.get("headline",c["title"]),600,320,173,1110,ink,9)
    line(s.get("subtitle",c.get("album",{}).get("tagline","我的聊天表情包")),600,501,64)
    d.ellipse((50,608,1150,1708),fill=paper)
    for x,y,r in [(118,755,52),(1040,661,48),(1092,856,27),(135,1300,31)]:
        star(x,y,r,pop)
    hero=asset(s.get("lead",1))
    if s.get("hero"):
        path=plan.parent/s["hero"]
        if path.suffix.lower()!=".png" or not (hero:=read(path)).getchannel("A").getextrema()[0]==0:
            raise ValueError("hero 仅接受独立透明 PNG 插画，原照请用 --original")
    place(pic,hero,(100,598,1000,994))
    if layout=="magazine":
        canvas(paper)
        d.rectangle((65,65,1135,113),fill=ink)
        line(s.get("headline",c["title"]),600,280,166,1070)
        d.rounded_rectangle((65,424,1135,1340),56,fill=accent)
        place(pic,hero,(96,440,1008,890))
        line(s.get("subtitle",c["title"]),600,1450,58)
    if layout=="chat":
        canvas(paper)
        i,q=s["chats"][0]
        d.rounded_rectangle((70,90,960,340),90,fill=ink)
        line(q,515,215,85,814,paper)
        d.rounded_rectangle((200,425,1130,1330),72,fill=accent)
        place(pic,asset(i),(235,445,860,845))
        line(c["labels"][i-1] or names[i-1],665,1440,94,900)
    finish("主题封面")
    if layout!="classic" or use_photo:
        header("照片里的它，聊天里的它" if use_photo else "这张表情怎么用",
               s.get("compare_sub","从照片到表情" if use_photo else "同一个动作，配字前后"))
        i=s.get("lead",1)
        for j,art in enumerate([read(original) if use_photo else asset(i),asset(i,"聊天")]):
            x=50+j*560
            d.rounded_rectangle((x,475,x+535,1280),48,fill="white" if j==0 else accent)
            place(pic,art,(x+15,495,505,765))
            pill((("原照片" if use_photo else "无字版"),"聊天版")[j],x+267,1390,360,ink,paper)
        finish("原照对照" if use_photo else "成品对照")
        if layout=="compare":
            canvas(ink)
            line(s.get("headline",c["title"]),600,205,135,1050,paper)
            d.rounded_rectangle((55,365,1145,1305),55,fill=paper)
            place(pic,read(original) if use_photo else asset(i),(78,420,500,760))
            d.ellipse((591,603,1121,1133),fill=accent)
            place(pic,asset(i,"聊天"),(608,580,495,570))
            line("原照片" if use_photo else "无字版",320,1195,54,460,pop)
            line("聊天版",850,1195,54,460,pop)
            line(s.get("subtitle","同一个动作，换个说法"),600,1440,59,1020,paper)
            pages[0]=("对比封面",pic.convert("RGB"))
            canvas(accent)
            place(pic,hero,(60,75,1080,1110))
            line(c["labels"][i-1] or names[i-1],600,1340,128,1040,ink,7)
            pages[1]=("主角特写",pic.convert("RGB"))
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
    if layout!="classic":
        header("下一句，发哪张？",s.get("end_sub","先选一句，再挑一个动作"))
        for j,(i,question) in enumerate(s["chats"]):
            x=74+360*j
            place(pic,asset(i),(x,465,332,370))
            pill(c["labels"][i-1] or names[i-1],x+166,935,343,ink,paper)
        d.rounded_rectangle((64,1100,1136,1460),60,fill=accent)
        line(s.get("closing","你最想把哪张发给朋友？"),600,1280,70,975)
        finish("使用场景")
    if copy:
        first=s.get("lead",1)
        word=c["labels"][first-1] or names[first-1]
        title=c["title"]
        lines=["标题候选",f"把{title}做成了{n}张表情",f"这句「{word}」终于有了表情",f"{title}，哪张最像你的聊天日常？",
               "",f"给{title}做了{n}张聊天表情。"+ " ".join(f"朋友问「{q}」，就回「{c['labels'][i-1] or names[i-1]}」。" for i,q in chats[:3]),
               "你最常用哪一句？","#微信表情包 #聊天日常 #表情制作","首图建议用"+pages[0][0],"发布顺序 "+" → ".join(k for k,_ in pages)]
        (out.parent/(out.name+"-文案.txt")).write_text(chr(10).join(lines),encoding="utf-8-sig")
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
    workflow.record(out,plan,c,layout=layout,copy=copy,original=use_photo,source=str(source.resolve()),source_files=origin["files"])
    proof.save(out.parent/(out.name+"-预览.jpg"),quality=95)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("plan","source","out"):
        parser.add_argument(field,type=Path)
    parser.add_argument("--font")
    parser.add_argument("--layout",choices=["classic","magazine","chat","compare"])
    parser.add_argument("--original",type=Path)
    parser.add_argument("--allow-original",action="store_true")
    parser.add_argument("--copy",action="store_true")
    render(**vars(parser.parse_args()))

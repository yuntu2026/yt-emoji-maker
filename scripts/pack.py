import workflow
"""Local static sticker exporter. No network, no embedded credentials."""
import argparse
import json
import math
import zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter


def read(path):
    with Image.open(path) as im:
        if im.width * im.height > 25000000:
            raise ValueError(f"请先缩小 {path}")
        return ImageOps.exif_transpose(im).convert("RGBA")


def cut(sheet, cols, rows, key=None):
    """Trace connected foreground across grid lines, keeping detached accents."""
    rgba = np.array(sheet)
    if key:
        bg = np.array(bytes_to_rgb(key))
        distance = abs(rgba[:, :, :3].astype(int) - bg).max(axis=2)
        rgba[:, :, 3] = np.minimum(rgba[:, :, 3], np.clip((distance-18)*6, 0, 255))
    alpha = rgba[:, :, 3]
    if (alpha < 30).mean() < .015:
        raise ValueError("缺少透明背景。请重新生成透明图，或指定纯色 key。")
    w, h = sheet.width / cols, sheet.height / rows
    mask = Image.fromarray(np.where(alpha > 100, 255, 0).astype('uint8'))
    parts = [[] for _ in range(cols*rows)]
    # Each component is assigned by its bounding-box centre.
    for y, x in zip(*np.nonzero(np.asarray(mask)[::3, ::3])):
        x, y = int(x)*3, int(y)*3
        if not mask.getpixel((x, y)):
            continue
        region = (max(0,x-int(1.25*w)), max(0,y-int(1.25*h)),
                  min(sheet.width,x+int(1.25*w)), min(sheet.height,y+int(1.25*h)))
        tile = mask.crop(region)
        ImageDraw.floodfill(tile, (x-region[0], y-region[1]), 128)
        mark = tile.point(lambda p: 255 if p == 128 else 0)
        mask.paste(0, region, mark)
        l,t,r,b = mark.getbbox()
        if (r-l)*(b-t) < w*h*.0006:
            continue
        box = (l+region[0], t+region[1], r+region[0], b+region[1])
        idx = int((box[1]+box[3])/2/h)*cols + int((box[0]+box[2])/2/w)
        if r-l > w*1.17 or b-t > h*1.17:
            raise ValueError(f"第 {idx+1} 格可能粘连，请补画或增大留白")
        parts[idx].append((box, mark.crop((l,t,r,b))))
    source = Image.fromarray(rgba)
    for i, group in enumerate(parts):
        if not group or max(m.width*m.height for _,m in group) < w*h*.05:
            raise ValueError(f"第 {i+1} 格空白或主体过小")
        layer = Image.new("L", sheet.size)
        for box, mark in group:
            layer.paste(255, box, mark)
        area = layer.getbbox()
        item = source.crop(area)
        item.putalpha(Image.fromarray(np.minimum(np.array(item.getchannel("A")),
            np.array(layer.crop(area).filter(ImageFilter.MaxFilter(3))))))
        yield item


def bytes_to_rgb(key):
    rgb = bytes.fromhex(key.lstrip('#'))
    if len(rgb) != 3:
        raise ValueError("key 应为六位色值")
    return list(rgb)


def font_path(custom):
    if custom and not Path(custom).is_file():
        raise ValueError(f"字体文件不存在 {custom}")
    for name in [custom, 'C:/Windows/Fonts/msyhbd.ttc',
                 '/System/Library/Fonts/PingFang.ttc',
                 '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc']:
        if name and Path(name).is_file():
            return str(name)
    raise ValueError("请用 --font 指定中文粗体字体文件")


def place(canvas, image, rect):
    x,y,w,h = rect
    part = ImageOps.contain(image, (w,h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(part, (x+(w-part.width)//2, y+(h-part.height)//2))


def label(canvas, text, center, face, size, width, color, border=0):
    draw = ImageDraw.Draw(canvas)
    while size >= 16:
        font = ImageFont.truetype(face, size)
        l,t,r,b = font.getbbox(text)
        if r-l+2*border <= width:
            break
        size -= 1
    else:
        raise ValueError("文字过长 "+text)
    missing = bytes(font.getmask(chr(0x10ffff)))
    for ch in text:
        if not ch.isspace() and bytes(font.getmask(ch)) in (missing,b''):
            raise ValueError(f"字体缺字 {ch}，请换用覆盖此字符的字体")
    x,y = center
    if x-(r-l)/2-border<0 or x+(r-l)/2+border>canvas.width or y-(b-t)/2-border<0 or y+(b-t)/2+border>canvas.height:
        raise ValueError("文字超出画布 "+text)
    draw.text((round(x-(r+l)/2),round(y-(b+t)/2)),text,font=font,fill=color,
              stroke_width=border,stroke_fill="white")


PRESETS = {"classic":(77,"#401c23",10), "realistic":(68,"#232b32",6),
           "rounded":(74,"#623548",9), "pixel":(64,"#231c49",4)}


def sticker(art, text, face, typography=None):
    t = typography or {}
    size,color,border = PRESETS[t.get("preset","classic")]
    top = t.get("position","bottom")=="top"
    if t.get("position","bottom") not in ("top","bottom"):
        raise ValueError("position 仅支持 top 或 bottom")
    out = Image.new("RGBA",(480,480))
    place(out,art,(10,100 if top and text else 8,460,372 if text else 464))
    if text:
        size,border=t.get("size",size),t.get("border",border)
        if not 16<=size<=86 or not 0<=border<=12 or size+2*border>100:
            raise ValueError("字号或描边超出安全范围")
        label(out,text,(240,50 if top else 430),face,size,460,t.get("color",color),border)
    return out


def save(pic, path, size=None, limit=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    if size:
        pic = pic.resize((size,size),Image.Resampling.LANCZOS)
    pic.save(path,optimize=True)
    if limit and path.stat().st_size > limit*1000:
        raise ValueError(f"文件过大 {path.name}")


def poster(images, title, face):
    rows = math.ceil(len(images)/4)
    pic = Image.new("RGBA",(1200,200+296*rows),"#fff3dc")
    draw = ImageDraw.Draw(pic)
    draw.rounded_rectangle((32,30,1168,158),36,fill="#b62519")
    label(pic,title,(600,94),face,68,950,"#fff6d9")
    for x in [100,1100]:
        draw.polygon([(x,63),(x+10,85),(x+31,94),(x+10,103),
                      (x,125),(x-10,103),(x-31,94),(x-10,85)],fill="#ffce56")
    for i,im in enumerate(images):
        x,y=32+i%4*288,188+i//4*296
        draw.rounded_rectangle((x,y,x+272,y+280),26,fill="#fffdf7")
        place(pic,im,(x+6,y+10,260,260))
    return pic.convert('RGB')


def export(plan, out, font=None, submit=False, share=False, formal=False, variant=None, previous=None, only=None):
    with workflow.stage(out) as dest:
        build(plan,dest,font,submit,share,formal,variant,previous,only)
    print(f"已导出 {out.name}，规格检查完成，视觉和权利另核")


def build(plan,out,font,submit,share,formal,variant,previous,only):
    cfg = json.loads(plan.read_text(encoding="utf-8-sig"))
    if (variant or formal) and not submit:
        raise ValueError("投稿参数需要 --submit")
    if submit:
        a = cfg.setdefault("album",{})
        a["variant"] = variant or a.get("variant","有字")
        if a["variant"]=="有字" and not any(x.strip() for x in cfg["labels"]):
            raise ValueError("没有配字，请选择无字版")
        author = (cfg.get("copyright") or "").strip()
        if not author or any(x in author.lower() for x in ("示例","待定","待确认","占位","未知","todo","tbd","placeholder","未填写","测试","匿名")):
            if formal:
                raise ValueError("正式包需要真实署名")
            cfg["copyright"]="待确认署名"
        cfg["formal"]=formal
    if only is not None and not previous:
        raise ValueError("--only 需要 --previous")
    if previous:
        prior = workflow.load(previous)
        if prior['project']!=cfg.get('project',cfg['title']) or prior['version']==cfg.get('version',1):
            raise ValueError("续做需同项目、新版本号")
        if only is not None and not 1<=only<=len(cfg['labels']):
            raise ValueError("续做编号越界")
    labels = cfg['labels']
    if "meanings" in cfg and len(cfg["meanings"]) != len(labels):
        raise ValueError("含义词数量与配字不符")
    for i,value in enumerate(labels,1):
        if not isinstance(value,str) or len(value)>10 or not value.isprintable():
            raise ValueError(f"第 {i:02} 张配字最多十字，可留空")
    if not labels:
        raise ValueError("缺少 labels")
    face = font_path(font)
    typography = cfg.get("typography",{})
    artface = font_path(plan.parent/typography["font"]) if typography.get("font") else face
    if not typography.get("font") and not font:
        for path in typography.get("fallback",[]):
            if (plan.parent/path).is_file():
                artface=str(plan.parent/path)
                break
    arts = []
    for src in cfg["sheets"]:
        cols, rows = src.get('grid',[1,1])
        if not (1<=cols<=8 and 1<=rows<=8):
            raise ValueError("网格应在 1 至 8 之间")
        try:
            arts.extend(cut(read(plan.parent/src["file"]), cols, rows, src.get('key')))
        except ValueError as err:
            raise ValueError(f"{src['file']} {err}") from err
    if len(arts)!=len(labels):
        raise ValueError(f"图片 {len(arts)} 张，配字 {len(labels)} 条，请核对")
    for k,path in cfg.get("replace",{}).items():
        if not 1<=int(k)<=len(arts):
            raise ValueError("替换编号越界")
        arts[int(k)-1], = cut(read(plan.parent/path),1,1)
    if submit and not 8<=len(arts)<=24:
        raise ValueError("投稿预设仅适用 8 至 24 张，请核对平台最新要求")
    archive = out.parent/(out.name+".zip")
    if out.exists() or archive.exists():
        raise FileExistsError("请换一个新目录以保留旧版本")
    if submit:
        import album
        assets = album.prepare(cfg,plan.parent,read)
    out.mkdir(parents=True)

    images = []
    for n,(art,txt) in enumerate(zip(arts,labels),1):
        name = f"{n:02}.png"
        try:
            pic = sticker(art,txt,artface,typography)
        except ValueError as err:
            raise ValueError(f"第 {n:02} 张 {err}") from err
        images.append(pic)
        save(pic,out/"聊天"/name,240,500)
        save(sticker(art,"",face),out/"无字"/name)
        save(pic,out/"缩略预览"/name,120)
    save(poster(images,cfg['title'],face),out/"合集.png")
    proof = Image.new("RGBA",(960,120*math.ceil(len(images)/4)),"#ededed")
    proof.paste("#191919",(480,0,960,proof.height))
    for i,pic in enumerate(images):
        for offset in (0,480):
            place(proof,pic,(offset+i%4*120,i//4*120,120,120))
    save(proof,out/"深浅底对照.png")
    plain = Image.new("RGBA",(480,proof.height),"#ededed")
    for i,art in enumerate(arts):
        place(plain,sticker(art,"",face),(i%4*120,i//4*120,120,120))
    save(plain,out/"无字复核.png")
    if share:
        step = 8 if len(images)==16 else 12
        for start in range(0,len(images),step):
            page = poster(images[start:start+step],cfg['title'],face)
            save(page,out/"分享"/f"{1+start//step:02}.png")
    if submit:
        album.publish(cfg,out,assets)
        if share:
            album.promo(cfg,out,assets[0],face,label,place)
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
        for folder in ("聊天","无字","缩略预览"):
            for i in range(1,len(images)+1):
                path = f"{folder}/{i:02}.png"
                z.write(out/path,path)
        for path in ("合集.png","深浅底对照.png"):
            z.write(out/path,path)
    data=workflow.record(out,plan,cfg,submit=submit,share=share,formal=formal,
                         font=str(face),previous=str(previous or ""),only=only)
    if previous:
        if only is not None:
            if len(prior["plan"]["labels"])!=len(labels):
                raise ValueError("单图修订不能改数量")
            for i in range(1,len(images)+1):
                if i==only:
                    continue
                for field in ("labels","meanings"):
                    if cfg.get(field,labels)[i-1]!=prior["plan"].get(field,prior["plan"]["labels"])[i-1]:
                        raise ValueError(f"第 {i} 张 {field} 被修改")
                for folder in ("聊天","无字","缩略预览"):
                    k=f"{folder}/{i:02}.png"
                    if data["files"][k]!=prior["files"][k]:
                        raise ValueError(f"非目标文件变化 {k}")
        for k,row in data["review"].items():
            old=prior["review"].get(k)
            if old and row["sha256"]==old["sha256"]:
                data["review"][k]=old
        data['redraw']=[k for k,v in data['review'].items() if v['status']=='需重绘']
        workflow.dump(out/"project.json",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--font')
    cli.add_argument('--submit',action='store_true')
    cli.add_argument('--share',action='store_true')
    cli.add_argument('--formal',action='store_true')
    cli.add_argument('--variant',choices=['有字','无字'])
    cli.add_argument('--previous',type=Path)
    cli.add_argument('--only',type=int)
    export(**vars(cli.parse_args()))

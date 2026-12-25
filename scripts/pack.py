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
    x,y = center
    draw.text((round(x-(r+l)/2),round(y-(b+t)/2)),text,font=font,fill=color,
              stroke_width=border,stroke_fill="white")


def sticker(art, text, face):
    out = Image.new("RGBA",(480,480))
    place(out,art,(10,8,460,379 if text else 464))
    if text:
        label(out,text,(240,423),face,77,470,"#401c23",10)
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


def export(plan, out, font=None, submit=False, share=False):
    cfg = json.loads(plan.read_text(encoding="utf-8-sig"))
    labels = cfg['labels']
    if "meanings" in cfg and len(cfg["meanings"]) != len(labels):
        raise ValueError("含义词数量与配字不符")
    if not labels or not all(isinstance(s,str) and len(s)<=10 and s.isprintable() for s in labels):
        raise ValueError("每条配字最多十字，可留空")
    face = font_path(font)
    arts = []
    for src in cfg["sheets"]:
        cols, rows = src.get('grid',[1,1])
        if not (1<=cols<=8 and 1<=rows<=8):
            raise ValueError("网格应在 1 至 8 之间")
        arts.extend(cut(read(plan.parent/src["file"]), cols, rows, src.get('key')))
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
        pic = sticker(art,txt,face)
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
        for p in sorted(out.rglob("*")):
            if p.is_file():
                z.write(p,p.relative_to(out))
    print(f"{len(images)} 张，已导出 {archive}")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--font')
    cli.add_argument('--submit',action='store_true')
    cli.add_argument('--share',action='store_true')
    export(**vars(cli.parse_args()))

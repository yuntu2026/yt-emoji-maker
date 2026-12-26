"""WeChat static album preparation. No login, network or identity files."""
from html import escape
import re
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageOps
import numpy as np

STYLES = "日常 软萌可爱 二次元 长辈风 搞笑 丧/佛系 魔性鬼畜 恶搞 简笔画 赛博朋克 蒸汽波 像素 暗黑 复古".split()
THEMES = "万能通用 网络热点 节日 考试/学习 工作/职场 情侣 毕业 刷屏 红包相关 游戏 运动/健身 怼人/斗图 群聊必备 节气 邀约/约起来 励志鼓舞".split()


def check(c):
    n = len(c["labels"])
    if not 8 <= n <= 24:
        raise ValueError("静态专辑需 8 至 24 张")
    for key, limit in [('title',8),('intro',80),('copyright',10)]:
        value = c.get(key, '')
        pattern = r'[\u3400-\u9fffA-Za-z0-9，。！？、；： ]+' if key=='intro' else r'[\u3400-\u9fffA-Za-z0-9]+'
        if not value.strip() or len(value)>limit or not re.fullmatch(pattern,value):
            raise ValueError(f"{key} 请检查内容和字符，最多 {limit} 字")
    words = c.get("meanings", [])
    if not isinstance(words,list) or len(words)!=n or len(set(words))!=n or not all(
            re.fullmatch(r'[\u3400-\u9fffA-Za-z0-9]{1,4}',s) for s in words):
        raise ValueError("每图需要一个不重复的 1 至 4 字含义词")
    a = c.get('album',{})
    tags = a.get('styles',[])
    if not 1<=len(tags)<=2 or len(set(tags))!=len(tags) or not set(tags)<=set(STYLES):
        raise ValueError("请从微信风格标签选 1 至 2 项")
    if a.get('theme') not in THEMES or a.get('type') not in ['真人拍摄表情','截图表情','卡通表情/其他']:
        raise ValueError("请核对微信主题及附加类型")
    if not a.get('role') or a.get('variant') not in ['有字','无字']:
        raise ValueError("请指定角色和投稿版本")
    for key, divisor in [('role_ids',3),('theme_ids',2)]:
        ids = a.get(key,[])
        if not isinstance(ids,list) or any(type(i)!=int or not 1<=i<=n for i in ids) or len(set(ids))*divisor<n:
            raise ValueError(f"{key} 请标出至少 {(n+divisor-1)//divisor} 张匹配图片")
    if not a.get("banner") or not (a.get("pair") or (a.get("cover") and a.get("icon"))):
        raise ValueError("请提供独立横幅和无白边封面、图标，见 references/submission.md")
    return a


def prepare(c, base, read):
    a = check(c)
    banner = read(base/a['banner'])
    if banner.getchannel("A").getextrema()[0]<250:
        raise ValueError("横幅请用不透明场景图")
    banner = ImageOps.fit(banner.convert("RGB"),(750,400),Image.Resampling.LANCZOS)
    if a.get('pair'):
        both = read(base/a['pair'])
        mid = round(both.width*a.get("split",0.5))
        if not 0<mid<both.width or both.getchannel('A').crop((mid,0,mid+1,both.height)).getextrema()[1]>100:
            raise ValueError("请将 split 调整到两图之间的透明空隙")
        src = [both.crop((0,0,mid,both.height)),both.crop((mid,0,both.width,both.height))]
    else:
        src = [read(base/a[k]) for k in ('cover','icon')]
    results = [banner]
    for im,size in zip(src,(240,50)):
        alpha = im.getchannel("A")
        box = alpha.point(lambda x: 255 if x>50 else 0).getbbox()
        if not box or alpha.histogram()[0] < im.width*im.height*.02:
            raise ValueError("封面和图标须为有效透明素材")
        tile = Image.new('RGBA',(size,size))
        part = ImageOps.contain(im.crop(box),(int(size*.94),)*2,Image.Resampling.LANCZOS)
        tile.alpha_composite(part,((size-part.width)//2,(size-part.height)//2))
        results.append(tile)
    return results


def publish(c, out, assets):
    a = c['album']
    root = out/'微信投稿'
    main = root/'01表情图'
    main.mkdir(parents=True)
    report, checks, previous = [], [], []
    def store(im,path,size,fmt='PNG',limit=500):
        im.save(path,format=fmt,optimize=True,quality=93)
        with Image.open(path) as saved:
            saved.load()
            if saved.size!=size or saved.format!=fmt or getattr(saved,'n_frames',1)!=1 or path.stat().st_size>limit*1000:
                raise ValueError(f"规格错误 {path}")
            if fmt=='PNG' and ('A' not in saved.getbands() or saved.getchannel('A').getextrema()[0]!=0 or not saved.getbbox()):
                raise ValueError(f"透明度异常 {path}")
        report.append(f"{path.name}  {fmt}  {size[0]}×{size[1]}  {path.stat().st_size} 字节")
    cards = []
    for i,word in enumerate(c['meanings'],1):
        name = f"{i:02}.png"
        with Image.open(out/'无字'/name) as raw:
            sample = np.array(raw.resize((40,40)).convert("RGBA"),dtype=float)
            sample[:,:,:3] *= sample[:,:,3:]/255
            for j,old in enumerate(previous,1):
                diff = np.abs(old-sample).mean()
                if diff==0:
                    raise ValueError(f"{j} 和 {i} 底图重复，请更换动作")
                if diff<16:
                    checks.append(f"{j} 和 {i} 底图接近，请核查动作差异")
            previous.append(sample)
        folder = '聊天' if a['variant']=='有字' else '无字'
        with Image.open(out/folder/name) as im:
            store(im.resize((240,240),Image.Resampling.LANCZOS),main/name,(240,240))
        cards.append(f'<figure><img src="01表情图/{name}"><figcaption>{i:02}　{word}</figcaption></figure>')
    store(assets[0],root/'02横幅.jpg',(750,400),'JPEG')
    store(assets[1],root/'03封面.png',(240,240))
    store(assets[2],root/'04图标.png',(50,50),limit=100)
    fields = [
        ("正式材料" if c.get('formal') else "草稿，暂勿提交")+" · "+a["variant"],
        "文件规格已检查。视觉逐张待复核，见本地 project.json。版权和肖像待作者确认。平台未提交，未审核。",
        "选择静态表情，批量拖入 01表情图 中的 PNG，按预览核对顺序。不要上传 ZIP。",
        "名称　"+c["title"],"介绍　"+c["intro"],"版权　"+c['copyright']+"（请核对实际权利人或设计师署名）",
        "分别上传 02横幅、03封面、04图标。","类型建议　"+a['type'],
        f"角色建议　{a['role']}（按下拉项匹配）　出现 {len(set(a['role_ids']))} 张",
        "风格　"+"、".join(a['styles']),f"主题　{a['theme']}　相关 {len(set(a['theme_ids']))} 张",
        "上架地区　中国大陆。下载地区按授权范围选择全球或中国大陆。",
        "演示建议免费、不开赞赏。价格及授权由作者决定，免费与付费不能事后互转。",
        "请核对原作、字体、肖像和素材授权。证明文件单独在后台提供，每份不超过 10 MB，支持 JPG、PNG、BMP、PDF。",
        "按真实创作方式处理 AI 标识。切换深浅模式，检查后先保存，再由作者决定是否提交。"]
    words = [f'{i:02}　{s}' for i,s in enumerate(c['meanings'],1)]
    (root/'填表清单.txt').write_text('\n'.join(fields+['','按实际图序填含义词']+words),encoding='utf-8-sig')
    report = fields[:2]+report
    report += ['','仅检查静态规格及所填数据。角色和主题按标注计数，未识别图中内容。']+checks+[
        '人工复核动作差异、文明用语、版权、重名、横幅无字、封面图标无白边且不与其他专辑重复。']
    (root/'检查报告.txt').write_text('\n'.join(report),encoding='utf-8-sig')
    page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>微信专辑上传对照</title><style>body{max-width:750px;margin:auto;padding:20px;background:#f5f6f7;color:#172922;font:16px/1.6 system-ui}header{display:flex;align-items:center;gap:14px}section{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}figure{margin:0;text-align:center;background:#ffffff16;border-radius:10px}figure img{width:92%}figcaption{font-size:14px}body.dark{background:#171b20;color:#eee}button{padding:10px;background:#137753;color:white;border:none;border-radius:10px;margin-left:auto}p{user-select:all}a{color:inherit}</style>
<img width="100%" src="02横幅.jpg"><header><img width="76" src="03封面.png"><h2>"""+escape(c['title'])+"""</h2><img width="50" src="04图标.png"><button onclick="document.body.classList.toggle('dark')">深浅切换</button></header><section>"""+''.join(cards)+'</section><h3>上传顺序与字段建议</h3>'+''.join('<p>'+escape(s)+'</p>' for s in fields)+'<a href="检查报告.txt">查看本地检查报告</a>'
    (root/'打开我.html').write_text(page,encoding='utf8')
    with ZipFile(out/'微信投稿.zip','x',ZIP_DEFLATED) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():
                z.write(p,p.relative_to(root))


def promo(c,out,banner,face,label,place):
    from PIL import ImageDraw
    pic = Image.new("RGBA",(1080,1440),"#fff1d6")
    draw = ImageDraw.Draw(pic)
    draw.rounded_rectangle((34,34,1046,1406),52,fill="#fffcf4")
    label(pic,c["title"],(540,134),face,112,940,"#56271e")
    label(pic,c["album"].get("tagline",str(len(c["labels"]))+" 个聊天表情"),
          (540,251),face,44,940,"#be4b2d")
    hero = banner.resize((960,512),Image.Resampling.LANCZOS)
    mask = Image.new("L",hero.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,959,511),38,fill=255)
    pic.paste(hero,(60,325),mask)
    ids = c["album"].get("highlights",[1,2,3,4,5,6,7,8])
    for j,i in enumerate(ids[:8]):
        x,y=60+240*(j%4),869+252*(j//4)
        draw.rounded_rectangle((x+5,y,x+235,y+232),38,fill="#ffecd0")
        with Image.open(out/"微信投稿"/"01表情图"/f"{i:02}.png") as art:
            place(pic,art,(x+10,y+5,220,220))
    pic.convert("RGB").save(out/"分享海报.jpg",quality=95)
    pic.resize((360,480),Image.Resampling.LANCZOS).save(out/"手机预览.png")

"""Run with python -B scripts/test_regression.py."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from PIL import Image, ImageDraw
import pack, social, workflow, resume


class Regression(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=b=Path(tmp.name)
        self.plan=b/'plan.json'
        self.out=b/'export'
        Image.new("RGB",(750,400),"orange").save(b/'banner.png')
        for i in range(26):
            im=Image.new("RGBA",(96,96))
            ImageDraw.Draw(im).ellipse((6,6,80,84),fill=(i*9,122,20))
            im.putpixel((0,0),(1,1,1,30))
            im.save(b/f'{i}.png')
        self.setup_plan(8)

    def setup_plan(self,n):
        ids=list(range(1,n+1))
        self.c=dict(title="试用",intro="我的聊天表情",project="fixture",version=1,
            sheets=[dict(file=f"{i}.png") for i in ids],labels=[f"图{i}" for i in ids],
            meanings=[str(i) for i in ids],album=dict(styles=["日常"],theme="万能通用",
            type="卡通表情/其他",role="角色",role_ids=ids,theme_ids=ids,
            banner="banner.png",cover="1.png",icon="2.png"),
            social=dict(chats=[[1,"好？"],[2,"行？"],[3,"哈？"]],picks=ids[:4]))
        self.flush()

    def flush(self):
        self.plan.write_text(json.dumps(self.c),encoding="utf8")

    def test_counts_archives_links(self):
        for n in [7,8,16,24,25]:
            self.setup_plan(n)
            out=self.base/str(n)
            if n in (7,25):
                with self.assertRaisesRegex(ValueError,"8 至 24"):
                    pack.export(self.plan,out,submit=True)
                continue
            pack.export(self.plan,out,submit=True,share=True)
            with ZipFile(out.with_suffix('.zip')) as chat, ZipFile(out/'微信投稿.zip') as z:
                self.assertEqual(len(chat.namelist()),3*n+2)
                self.assertEqual(len(z.namelist()),n+6)
                for name in z.namelist()+chat.namelist():
                    self.assertFalse(name.endswith(('.zip','.json')))
                html=z.read("打开我.html").decode()
                refs=re.findall(r'(?:src|href)="([^"]+)"',html)
                self.assertEqual(len(refs),n+4)
                self.assertTrue(set(refs)<=set(z.namelist()))
                self.assertIn("草稿",html)
                for i in range(1,n+1):
                    self.assertEqual(z.read(f"01表情图/{i:02}.png"),chat.read(f"聊天/{i:02}.png"))
                    with Image.open(out/f"缩略预览/{i:02}.png") as im:
                        self.assertEqual(im.size,(120,120))
                        self.assertEqual(im.getpixel((60,45))[0],9*i)
                        self.assertEqual(im.getpixel((0,0))[3],0)

    def test_order_source_layout(self):
        pack.export(self.plan,self.out)
        dest=self.base/'promo'
        for key in ['labels','meanings','version','project']:
            self.setup_plan(8)
            if key in ['labels','meanings']:
                self.c[key].reverse()
            else:
                self.c[key]=2
            self.flush()
            with self.assertRaisesRegex(ValueError,key):
                social.render(self.plan,self.out,dest)
            self.assertFalse(dest.exists())
        self.setup_plan(8)
        with self.assertRaisesRegex(ValueError,"授权"):
            social.render(self.plan,self.out,dest,original=self.base/'banner.png')
        for layout in ['classic','magazine','chat','compare']:
            path=self.base/layout
            social.render(self.plan,self.out,path,layout=layout,copy=True,
                original=self.base/'banner.png' if layout=='compare' else None,allow_original=layout=='compare')
            with ZipFile(path.with_suffix(".zip")) as z:
                self.assertEqual(len(z.namelist()),4 if layout=='classic' else 6)
                self.assertTrue(all(k.endswith('.png') for k in z.namelist()))
                for k in z.namelist():
                    with Image.open(path/k) as im:
                        self.assertEqual(im.size,(1200,1600))
        (self.out/'无字/01.png').write_bytes((self.out/'无字/02.png').read_bytes())
        with self.assertRaisesRegex(ValueError,'01.png'):
            social.render(self.plan,self.out,dest)

    def test_author(self):
        for author in [None,'待确认署名','示例工作室']:
            if author:
                self.c['copyright']=author
            self.flush()
            with self.assertRaisesRegex(ValueError,"署名"):
                pack.export(self.plan,self.out,submit=True,formal=True)
            pack.export(self.plan,self.base/str(author),submit=True)
        self.c["copyright"]="小明"
        self.flush()
        pack.export(self.plan,self.out,submit=True,formal=True,variant='无字')
        self.assertIn("正式材料 · 无字",(self.out/'微信投稿/打开我.html').read_text('utf8'))

    def test_failure_recovery(self):
        original=pack.save
        def fail(im,path,*args):
            if path.name=="03.png":
                raise OSError("simulated")
            original(im,path,*args)
        with patch.object(pack,'save',fail):
            with self.assertRaisesRegex(OSError,"simulated"):
                pack.export(self.plan,self.out)
        self.assertFalse(self.out.exists())
        self.assertFalse(self.out.with_suffix('.zip').exists())
        self.assertIn("simulated",(self.base/'.emoji-errors.log').read_text('utf8'))
        pack.export(self.plan,self.out)

    def test_resume(self):
        self.setup_plan(16)
        pack.export(self.plan,self.out,submit=True)
        workflow.review(self.out,"聊天/10.png","需重绘","遮挡")
        self.c.update(version=2,replace={"10":"17.png"})
        self.flush()
        dest=self.base/'next'
        pack.export(self.plan,dest,previous=self.out,only=10,submit=True)
        for k in ['聊天','缩略预览','无字','微信投稿/01表情图']:
            changed=[p.name for p in (dest/k).glob("*.png") if workflow.sha(p)!=workflow.sha(self.out/k/p.name)]
            self.assertEqual(changed,['10.png'])
        self.assertFalse(workflow.load(dest)["redraw"])
        self.assertTrue(workflow.load(self.out)["redraw"])
        social.render(self.plan,dest,self.base/'oldpromo')
        resume.resume(dest,self.base/'redo',10,self.base/'18.png',3,self.base/'oldpromo',text="新图")
        for group in ["成品","宣传"]:
            result=workflow.load(self.base/'redo'/group)
            self.assertEqual(result['version'],3)
            self.assertEqual(result["items"][9]["label"],"新图")
        self.c["labels"][0]="改"
        self.flush()
        with self.assertRaisesRegex(ValueError,"第 1 张"):
            pack.export(self.plan,self.base/'bad',previous=self.out,only=10)

    def test_bad_input(self):
        for text in ['很'*11,chr(0x10fffd)]:
            self.c['labels'][0]=text
            self.flush()
            with self.assertRaisesRegex(ValueError,'最多|缺字'):
                pack.export(self.plan,self.out)
        with self.assertRaisesRegex(ValueError,"字体"):
            pack.font_path(self.base/'bad.ttf')
        for kind in ['空白','粘连']:
            im=Image.new("RGBA",(200,100))
            if kind=="粘连":
                ImageDraw.Draw(im).rectangle((5,6,190,94),fill="blue")
            with self.assertRaisesRegex(ValueError,kind):
                list(pack.cut(im,2,1))


if __name__=="__main__":
    unittest.main(verbosity=2)

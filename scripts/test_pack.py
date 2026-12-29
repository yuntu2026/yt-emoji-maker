"""Offline smoke tests, including a crossing boundary and one replacement."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
from PIL import Image, ImageDraw
from pack import export, cut

with TemporaryDirectory() as tmp:
    base = Path(tmp)
    sheet = Image.new("RGBA",(200,100))
    d = ImageDraw.Draw(sheet)
    d.rectangle((12,12,104,90),fill="red")
    d.rectangle((115,12,187,90),fill="blue")
    sheet.save(base/"grid.png")
    first,second = cut(sheet,2,1)
    assert first.width == 93 and second.width == 73
    patch = Image.new("RGBA",(110,100))
    patch.alpha_composite(first,(8,10))
    patch.save(base/"patch.png")
    data = dict(title="预览",labels=["收到","好"],sheets=[dict(file="grid.png",grid=[2,1])],
                replace={"2":"patch.png"})
    plan = base/"plan.json"
    plan.write_text(json.dumps(data),encoding="utf8")
    export(plan,base/"v1")
    with Image.open(base/"v1/聊天/02.png") as pic:
        assert pic.size == (240,240) and pic.getpixel((120,100))[:3]==(255,0,0)
        assert pic.getpixel((0,0))[3]==0
    with ZipFile(base/"v1.zip") as archive:
        assert archive.testzip() is None and "grid.png" not in archive.namelist()
    try:
        export(plan,base/"v1")
    except FileExistsError:
        pass
    else:
        raise AssertionError("Overwrite protection failed")
    bg = Image.new("RGB",(100,100),"#00ff00")
    ImageDraw.Draw(bg).ellipse((20,20,80,80),fill="red")
    assert len(list(cut(bg.convert("RGBA"),1,1,"#00ff00"))) == 1
print("OK")

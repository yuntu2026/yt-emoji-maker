"""Local provenance, transactional export and review records."""
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

VERSION = "2.4.0"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')


@contextmanager
def stage(out):
    out = out.absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix='.emoji-') as temp:
        dest = Path(temp)/out.name
        moved = []
        try:
            if out.exists() or Path(str(out)+'.zip').exists():
                raise FileExistsError("请换新目录以保留旧版")
            yield dest
            for path in dest.parent.rglob("*.zip"):
                with ZipFile(path) as z:
                    if not z.namelist() or z.testzip():
                        raise ValueError("压缩包损坏")
            for path in sorted(dest.parent.iterdir(), key=lambda p:p==dest):
                target = out.parent/path.name
                if target.exists():
                    raise FileExistsError(target)
                path.rename(target)
                moved.append((target,path))
        except Exception as err:
            for target,path in reversed(moved):
                target.rename(path)
            with (out.parent/'.emoji-errors.log').open('a',encoding='utf8') as f:
                f.write(f"{out.name} {type(err).__name__} {err}\n")
            raise


def inputs(plan, cfg):
    paths = [s['file'] for s in cfg['sheets']] + list(cfg.get('replace',{}).values())
    return {p:sha(plan.parent/p) for p in paths}


def record(out, plan, cfg, **options):
    files = {p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*'))
             if p.suffix.lower() in ('.png','.jpg')}
    review = {k:dict(status='待复核',note='',sha256=v) for k,v in files.items()
              if '/' not in k or k.startswith(('聊天/','无字/','微信投稿/','分享/'))}
    data = dict(tool=VERSION, project=cfg.get('project',cfg['title']),
                version=cfg.get('version',1), plan=cfg, base=str(plan.resolve().parent),
                inputs=inputs(plan,cfg), files=files, review=review,
                rights='待确认', platform='未提交', options=options)
    data['items'] = [dict(id=f"{i:02}",label=label,meaning=cfg.get('meanings',cfg['labels'])[i-1],
                          sha256=files.get(f"聊天/{i:02}.png")) for i,label in enumerate(cfg['labels'],1)]
    data['redraw'] = []
    dump(out/'project.json',data)
    return data


def load(source):
    f = source/'project.json'
    if not f.is_file():
        raise ValueError('缺少 project.json，请用新版从原计划重新导出')
    data = json.loads(f.read_text('utf8'))
    if data['tool'] != VERSION:
        raise ValueError('工具版本不同，请重新导出')
    for key,value in data['files'].items():
        p = source/key
        if not p.is_file() or sha(p)!=value:
            raise ValueError(f'{key} 已变化或缺失，请核对版本')
    for row in data['items']:
        i=int(row['id'])-1
        if (data['plan']['labels'][i]!=row['label'] or
            data['plan'].get('meanings',data['plan']['labels'])[i]!=row['meaning'] or
            row['sha256']!=data['files'].get(f"聊天/{i+1:02}.png")):
            raise ValueError(f"记录第 {i+1:02} 张不匹配")
    return data


def verify(plan,cfg,source):
    data = load(source)
    old = data['plan']
    for key in ('labels','meanings'):
        a,b = old.get(key,[]),cfg.get(key,[])
        if len(a)!=len(b):
            raise ValueError(key+' 数量不一致')
        for i,(x,y) in enumerate(zip(a,b),1):
            if x!=y:
                raise ValueError(f'{key} 第 {i:02} 张不符，原为 {x}，现为 {y}')
    for key in ('title','project','version','sheets','replace','typography','style','character'):
        if old.get(key)!=cfg.get(key):
            raise ValueError(key+' 与聊天版不一致')
    if inputs(plan,cfg)!=data['inputs']:
        raise ValueError('源图版本不一致')
    return data


def review(source, key, status, note):
    data = load(source)
    if status not in ('通过','待复核','需重绘') or not note.strip():
        raise ValueError('需要状态和复核依据')
    data['review'][key].update(status=status,note=note)
    data['redraw']=[k for k,v in data['review'].items() if v['status']=='需重绘']
    tmp = source/'.review.tmp'
    dump(tmp,data)
    os.replace(tmp,source/'project.json')


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description='记录单张人工复核结果')
    parser.add_argument('source',type=Path)
    for field in ('key','status','note'):
        parser.add_argument(field)
    review(**vars(parser.parse_args()))

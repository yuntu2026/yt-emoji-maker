"""Rebuild one numbered sticker and all requested derivatives in a new directory."""
import argparse
from pathlib import Path
import pack
import social
import workflow


def resume(source, out, number, replacement, version, promo=None, text=None, meaning=None):
    data=workflow.load(source)
    cfg=data['plan']
    opt=data['options']
    base=Path(data['base'])
    if not 1<=number<=len(cfg['labels']):
        raise ValueError('编号越界')
    if str(data['version'])==str(version):
        raise ValueError('需要新的版本号')
    if promo:
        p=workflow.load(promo)['options']
        if p.get('source_files')!=data['files']:
            raise ValueError('宣传图与来源版本不符')
        if p.get('original'):
            raise ValueError('原照需要重新确认授权，请单独运行 social.py')
    cfg['version']=version
    for field,value in [('labels',text),('meanings',meaning)]:
        if value is not None:
            cfg[field][number-1]=value
    for item in cfg['sheets']:
        item['file']=str((base/item['file']).resolve())
    for group,keys in [('album',['banner','pair','cover','icon']),('social',['hero']),('typography',['font'])]:
        for key in keys:
            if cfg.get(group,{}).get(key):
                cfg[group][key]=str((base/cfg[group][key]).resolve())
    if cfg.get('typography',{}).get('fallback'):
        cfg['typography']['fallback']=[str((base/x).resolve()) for x in cfg['typography']['fallback']]
    cfg['replace']={k:str((base/v).resolve()) for k,v in cfg.get('replace',{}).items()}
    cfg['replace'][str(number)]=str(replacement.resolve())
    with workflow.stage(out) as root:
        root.mkdir()
        plan=root/'plan.json'
        workflow.dump(plan,cfg)
        pack.export(plan,root/'成品',font=opt['font'],submit=opt['submit'],share=opt['share'],
                    formal=opt['formal'],previous=source,only=number)
        if promo:
            cfg["social"]=workflow.load(promo)["plan"].get("social",{})
            workflow.dump(plan,cfg)
            social.render(plan,root/'成品',root/'宣传',layout=p['layout'],copy=p['copy'],font=opt['font'])
        for name in ['成品','宣传'] if promo else ['成品']:
            f=root/name/'project.json'
            m=workflow.load(f.parent)
            m['base']=str(out.resolve())
            if name=='宣传':
                m['options']['source']=str(out.resolve()/'成品')
            workflow.dump(f,m)
    print("续做完成",out)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key,t in [('source',Path),('out',Path),('number',int),('replacement',Path),('version',str)]:
        parser.add_argument(key,type=t)
    parser.add_argument('--promo',type=Path)
    parser.add_argument('--text')
    parser.add_argument('--meaning')
    resume(**vars(parser.parse_args()))

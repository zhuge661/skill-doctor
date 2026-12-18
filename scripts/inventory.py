"""Snapshot the host's explicit catalog, never infer activation from directories."""
import argparse, hashlib, json, os, re
from pathlib import Path

def read(path):
    return json.loads(Path(path).read_text('utf-8-sig'))

def save(path,obj):
    with Path(path).open('x',encoding='utf8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def meter():
    # Use only cached local vocabularies. Do not fetch data or install packages.
    import tempfile
    for k in ('TIKTOKEN_CACHE_DIR','DATA_GYM_CACHE_DIR'):
        if k in os.environ:
            root=os.environ[k]
            break
    else:
        root=str(Path(tempfile.gettempdir())/'data-gym-cache')
    url='https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken'
    if root and (Path(root)/hashlib.sha1(url.encode()).hexdigest()).is_file():
        try:
            import tiktoken
            enc=tiktoken.get_encoding('o200k_base')
            return 'o200k_base',lambda s:len(enc.encode_ordinary(s))
        except Exception:
            pass
    return '字符粗估（非 ASCII 每字 1，ASCII 每 4 字符 1）',lambda s:sum(ord(c)>127 for c in s)+(sum(ord(c)<128 for c in s)+3)//4

def snapshot(catalog):
    method,count=meter()
    seen={}; errors=[]; merged=0
    for item in catalog:
        path=Path(item['path']).expanduser()
        if not path.is_absolute() or path.name.lower()!='skill.md':raise ValueError('absolute SKILL.md path required')
        try:
            real=path.resolve(strict=True)
            raw=real.read_bytes()
            body=raw.decode('utf-8-sig').replace('\r\n','\n')
            if not body.strip():raise ValueError('empty')
        except (OSError,UnicodeError,ValueError,RuntimeError) as e:
            errors.append([item['name'],type(e).__name__]);continue
        key=os.path.normcase(str(real))
        if key in seen:
            merged+=1
            seen[key]['aliases'].append(str(path));continue
        header=re.match(r'^---\n(.*?)\n---[ \t]*(?:\n|$)',body,re.S)
        meta=header[1] if header else ''
        name=re.search(r'(?m)^name:\s*["\x27]?([^\s"\x27]+)',meta)
        seen[key]=dict(id=digest(key.encode())[:16],path=str(real),aliases=[str(path)],name=item['name'],
            source=item.get('source','本地'),declared=name[1] if name else '',sha=digest(raw),
            lines=len(body.splitlines()),tokens=count(body),listing=count(item['listing']) if item.get('listing') else None)
    return dict(items=list(seen.values()),merged=merged,unreadable=errors,meter=method)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('catalog');ap.add_argument('out')
    a=ap.parse_args()
    save(a.out,snapshot(read(a.catalog)))

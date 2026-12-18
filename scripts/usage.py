"""Aggregate minimal evidence from local command results or a host event export."""
import argparse, collections, datetime as dt, os, re, sqlite3
from pathlib import Path
from inventory import read,save,meter

def norm(s):
    return re.sub('/+','/',os.path.normcase(str(s)).replace('\\','/'))

def window(days):
    end=dt.datetime.now().astimezone()
    first=end.date()-dt.timedelta(days=days-1)
    return first,end

def codex(dbpath,items,first,end,exclude,stats):
    import json
    start=int(dt.datetime.combine(first,dt.time()).timestamp()*1000)
    lookup={}
    versions=[]
    bodies={}
    for x in items:
        for p in x['aliases']+[x['path']]:lookup[norm(p)]=x
        bodies[x['id']]=Path(x['path']).read_text('utf-8-sig')
        path=norm(x['path'])
        parts=re.fullmatch(r'(.+/plugins/cache/[^/]+/[^/]+/)([^/]+)(/skills/.+/skill[.]md)',path,re.I)
        if parts:
            versions.append((re.compile(re.escape(parts[1])+r'[^/\s"\x27]+?'+re.escape(parts[3])+r'(?=$|[\s,"\x27)])'),x))
    db=sqlite3.connect(Path(dbpath).resolve(strict=True).as_uri()+'?mode=ro',uri=True,timeout=4)
    try:
        db.execute('PRAGMA query_only=ON')
        sql="""SELECT thread_id,turn_id,created_at_ms,item_json FROM thread_items
            WHERE item_type='commandExecution' AND created_at_ms BETWEEN ? AND ?
            AND instr(lower(item_json),'skill.md')>0"""
        for thread,turn,ts,raw in db.execute(sql,(start,int(end.timestamp()*1000))):
            obj=json.loads(raw)
            cmd=obj.get('command') or ''
            if not turn or obj.get('status')!='completed' or obj.get('exitCode')!=0:continue
            if norm(obj.get('cwd') or '') in exclude:continue
            if 'skill.md' not in cmd.lower():continue
            out=(obj.get('aggregatedOutput') or '').replace('\r\n','\n')
            cmd=norm(cmd).replace('$home/',norm(Path.home())+'/').replace('~/',norm(Path.home())+'/')
            paths=set(); prior={}
            for m in re.finditer(r'(?i)(?:^|[\s;"\x27(])(?:get-content|gc|cat|type)\s+([^;\n|]{1,800})',cmd):
                part=m[1]
                for pat,x in versions:
                    for found in pat.finditer(part):
                        if found[0] not in lookup:prior[x['id']]=x
                for path in lookup:
                    if path in part and re.search(re.escape(path)+r'(?=$|[\s,"\x27)])',part):
                        paths.add(path)
            if len(paths)+len(prior)>5:continue
            for k,x in prior.items():
                name=x['declared']
                if name and re.search(r'(?im)^name:[ \t]*["\x27]?'+re.escape(name)+r'["\x27]?[ \t]*$',out):
                    stats.setdefault(k,set()).add((thread,turn))
            candidates=[lookup[q] for q in paths]
            for x in candidates:
                name=x['declared']
                if not name or sum(t['declared']==name for t in candidates)>1:continue
                hit=re.search(r'(?im)^name:[ \t]*["\x27]?'+re.escape(name)+r'["\x27]?[ \t]*$',out)
                if not hit:continue
                body=bodies[x['id']]
                left=out.rfind('---\n',0,hit.start())
                match=os.path.commonprefix([body,out[left:left+len(body)]]) if left>=0 else ''
                yield dict(id=x['id'],key=(thread,turn),day=str(dt.datetime.fromtimestamp(ts/1000).date()),
                    full=int(body.rstrip()==match.rstrip()),tokens=None)
    finally:db.close()

def aggregate(inv,days,db=None,events=None,exclude=()):
    first,end=window(days)
    assert 1<=days<=3660
    items=inv['items']; known={x['id']:x for x in items}
    seen={}; stats={}; kind='未知';complete=False
    if db:
        stream=codex(db,items,first,end,{norm(p) for p in exclude},stats)
        kind='读取'
    elif events:
        data=read(events);stream=data['events'];kind='调用'
        complete=data.get('complete') is True and data.get('start')==str(first) and data.get('end')==str(end.date())
    else:stream=[]
    for t in stream:
        day=dt.date.fromisoformat(t['day'])
        if not first<=day<=end.date() or t['id'] not in known:continue
        if kind=='调用' and (t.get('verified') is not True or not t.get('key')):continue
        key=(t['id'],t['key'])
        if key in seen and seen[key].get('full',0)>=t.get('full',0):continue
        seen[key]=t
    daily=collections.Counter(t['day'] for t in seen.values())
    rows={}
    for k,x in known.items():
        a=[t for (i,_),t in seen.items() if i==k]
        full=sum(t.get('full',0) for t in a) if db else None
        if db:tokens=x['tokens']*full if full else None
        else:tokens=sum(t['tokens'] for t in a) if a and all(type(t.get('tokens'))==int and t['tokens']>=0 for t in a) else None
        rows[k]=dict(n=len(a) if a or complete else None,days=len({t['day'] for t in a}) if a or complete else None,
            last=max((t['day'] for t in a),default=None),full=full,tokens=tokens)
    return dict(kind=kind,complete=complete,start=str(first),end=end.isoformat(timespec='minutes'),days=days,
        daily=[daily.get(str(first+dt.timedelta(days=i)),0 if complete else None) for i in range(days)],rows=rows,other_versions={k:len(a) for k,a in stats.items()})

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('inventory');ap.add_argument('out');ap.add_argument('--days',type=int,default=30)
    g=ap.add_mutually_exclusive_group()
    g.add_argument('--codex-db');g.add_argument('--events')
    ap.add_argument('--exclude-cwd',action='append',default=[])
    a=ap.parse_args()
    save(a.out,aggregate(read(a.inventory),a.days,a.codex_db,a.events,a.exclude_cwd))

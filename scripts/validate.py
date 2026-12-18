from pathlib import Path
from inventory import digest
import datetime as dt

states=['健康','建议精简','疑似负优化','建议淘汰','证据不足']
types=['原生能力','通用知识','专业知识','个性要求','外部执行','强制流程']

def check(ok,field):
    if not ok:raise ValueError('请核对 '+field)

def validate(inv,u,r):
    ids=[a['id'] for a in inv['items']]
    check(len(set(ids))==len(ids) and set(ids)==set(r['reviews'])==set(u['rows']),'id / 评审覆盖')
    check(all(isinstance(r.get(k),str) and r[k].strip() for k in ('host','model','basis','scope','summary')),'报告信息')
    check(set(r['highlights'])<=set(ids) and len(set(r['highlights']))==len(r['highlights'])<=6,'重点项目')
    check(u['kind'] in ('读取','调用','未知') and (not u['complete'] or u['kind']=='调用'),'数据来源')
    check(dt.datetime.fromisoformat(u['end']).date()>=dt.date.fromisoformat(u['start']) and all(x is None or type(x)==int and x>=0 for x in u['daily']),'日期或每日数量')
    check(u['days']==len(u['daily'])==(dt.date.fromisoformat(u['end'][:10])-dt.date.fromisoformat(u['start'])).days+1,'时间窗')
    check(sum(t or 0 for t in u['daily'])==sum(v['n'] or 0 for v in u['rows'].values()),'频次')
    for a in inv['items']:
        k=a['id'];v=r['reviews'][k];t=u['rows'][k];name=a['name']
        check(digest(Path(a['path']).read_bytes())==a['sha']==v['sha'],name+' 版本已变')
        check(v['state'] in states and all(isinstance(v.get(f),str) and v[f].strip() for f in ('purpose','why','keep','advice')),name+' 结论')
        check(v['rules'],name+' 规则')
        for q in v['rules']:
            check(1<=q['start']<=q['end']<=a['lines'] and q['note'].strip() and q['type'] in types and q['decision'] in ('保留','精简','验证','核实','淘汰'),name+' 规则位置或判断')
        if v['state']=='建议淘汰':
            d=v.get('retire',{})
            check(d.get('route') in ('完整覆盖','完全重复','对照证实') and d.get('proof','').strip() and all(d.get(z) is True for z in ['assets','callers','exceptions']),name+' 淘汰证据不足')
        check(t['n'] is None and not u['complete'] or type(t['n'])==int and 0<=t['days']<=min(u['days'],t['n']) and (t['n']>0 or u['complete']),name+' 活跃日')
        check((not t['n'] and not t['last']) or (t['n'] and t['days'] and u['start']<=dt.date.fromisoformat(t['last']).isoformat()<=u['end'][:10]),name+' 最近记录')
        check(t['tokens'] is None or type(t['tokens'])==int and t['tokens']>=0,name+' Token')
        if u['kind']=='读取':
            check(0<=t['full']<=(t['n'] or 0) and (t['tokens'] or 0)==t['full']*a['tokens'],name+' 读取归因')

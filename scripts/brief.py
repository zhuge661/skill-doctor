"""Internal conversation aid. No file changes or action execution."""
from collections import Counter

GROUPS=('疑似负优化','建议精简','建议淘汰','证据不足')

def prepare(entries,review):
    by_id={x['id']:x for x in entries if x['state'] in GROUPS}
    selected=[]
    for uid in review['highlights']:
        if uid in by_id and not any(by_id[k]['why']==by_id[uid]['why'] for k in selected):
            selected.append(uid)
    if not selected:
        ranked=sorted(by_id.values(), key=lambda a:(
            a['state']=='证据不足',-(a['n'] or 0),GROUPS.index(a['state']),a['name']))
        used=set()
        for a in ranked:
            if a['why'] not in used:
                selected.append(a['id'])
                used.add(a['why'])
            if len(selected)>=3:break
    return [by_id[k] for k in selected[:5]]

def choices(entries):
    count=Counter(x['state'] for x in entries)
    options=[]
    if count['建议精简']:options.append('先看可精简的指令和修改前后差异')
    if count['疑似负优化']:options.append('先看疑似影响效果的规则和对比测试方案')
    if any((x['n'] or 0)>0 and x['state'] in GROUPS[:3] for x in entries):
        options.append('优先查看有使用记录的重点项目怎么改')
    if count['建议淘汰']:options.append('复核可替代范围、例外和依赖关系')
    if count['证据不足']:options.append('先查缺失的依赖和使用条件')
    if options:options.append('只保留报告，暂不处理')
    return [f"{chr(65+i)}. {s}" for i,s in enumerate(options)]

def handoff(entries,usage,review):
    counts=Counter(x['state'] for x in entries)
    title=f"共检查 {len(entries)} 个入口。"+'，'.join(f'{s} {counts[s]} 项' for s in ('健康',)+GROUPS)+'。'
    if not entries:return '没有可审阅的入口，请说明本次未覆盖的范围。'
    if not any(counts[s] for s in GROUPS):return title+'当前没有需要处理的项目。'
    draft=[title,'请在对话中主动汇报以下重点。选项只用于了解意图。']
    for i,x in enumerate(prepare(entries,review),1):
        observed='缺少使用记录' if x['n'] is None else f"近 {usage['days']} 天{usage['kind']} {x['n']} 次"
        draft.append(f"{i}. {x['name']}（{x['source']}，{observed}）  {x['state']}\n{x['why']}\n{x['advice']}\n应保留的内容  {x['keep']}")
    draft.extend(choices(entries))
    return '\n'.join(draft)

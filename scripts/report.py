"""Write two read-only PDFs from an audited snapshot. No browser or web service."""
from collections import Counter
from pathlib import Path
from datetime import date, timedelta, datetime
from io import BytesIO
import argparse, math, os, re
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from inventory import read
from validate import validate
from brief import GROUPS, prepare, handoff

W,H=A4
X=32
R=W-X
CW=R-X
ink='#122D42'
teal='#007D72'
dim='#50697C'
light='#E1EBEF'
blue='#315DA8'
orange='#B9530B'
order=['健康','疑似负优化','建议精简','建议淘汰','证据不足']
tone=dict(zip(order,[teal,orange,blue,'#B6354E','#5C6F84']))
tint=dict(zip(order,['#E5F6F1','#FFF2E4','#EDF3FF','#FDEBF0','#EDF1F5']))

def init_fonts(regular=None,bold=None):
    win=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
    choices=[(regular,bold or regular)] if regular else [
        (win/'msyh.ttc',win/'msyhbd.ttc'),
        ('/System/Library/Fonts/PingFang.ttc',None),
        ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',None),
        ('/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',None),
        (win/'simhei.ttf',None)]
    for reg,heavy in choices:
        if not Path(reg).is_file():continue
        try:
            for name,path in [('CN',reg),('CB',heavy or reg)]:
                font=TTFont(name,str(path),subfontIndex=0)
                if not all(font.face.charToGlyph.get(ord(ch)) for ch in '健康体检'):raise ValueError()
                fonts.registerFont(font)
            return
        except Exception:
            continue
    raise ValueError('请用 --font 指定可嵌入的中文 TrueType 字体')

def width(s,z=9,f='CN'):
    return fonts.stringWidth(str(s),f,z)

def lines(s,limit,z=9,f='CN'):
    result=[]
    for block in str(s).splitlines():
        start=len(result)
        t=''
        for ch in block:
            if t and width(t+ch,z,f)>limit:
                cut=len(t)
                if ch in '。，、）》”！？,.)':cut-=1
                elif ch.isascii() and ch.isalpha():
                    m=re.search('[a-zA-Z]+$',t)
                    if m and m.start()>len(t)*.6:cut=m.start()
                cut=max(cut,1)
                result.append(t[:cut].rstrip())
                t=t[cut:]
            t+=ch
        if t.strip() and len(result)>start and len(t.strip())<=3 and len(result[-1])>8:
            before=result[-1]
            pos=len(before)-5
            while pos>1 and before[pos] in '。，、）》”！？,.)':pos-=1
            if width(before[pos:]+t,z,f)<=limit:
                result[-1]=before[:pos]
                t=before[pos:]+t
        if t.strip():result.append(t.strip())
    return result

def number(n):return f'{n:,}' if n is not None else '—'

class Page:
    def __init__(self,title):
        self.buf=BytesIO()
        self.c=Canvas(self.buf,pagesize=A4,pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor('Skill Doctor')
    def text(self,x,y,s,z=9,col=ink,b=False,align='left',limit=None):
        s=str(s)
        f='CB' if b else 'CN'
        if limit and width(s,z,f)>limit:
            z*=limit/width(s,z,f)
            if z<6.6:raise ValueError('文字过长，请缩短或换行 '+s[:40])
        self.c.setFillColor(HexColor(col))
        self.c.setFont(f,z)
        {'left':self.c.drawString,'right':self.c.drawRightString,'center':self.c.drawCentredString}[align](x,H-y,s)
    def rect(self,x,y,w,h,col,r=0):
        if w<=0 or h<=0:return
        self.c.setFillColor(HexColor(col))
        self.c.roundRect(x,H-y-h,w,h,min(r,w/2,h/2),stroke=0,fill=1)
    def paragraph(self,x,y,parts,leading=13,z=9,col=ink):
        for line in parts:
            self.text(x,y,line,z,col)
            y+=leading
        return y
    def brand(self,period,tag):
        self.rect(X,23,15,15,teal,4)
        self.rect(X+3,29,9,2.5,'#FFFFFF')
        self.rect(X+6.25,25.8,2.5,9,'#FFFFFF')
        self.text(X+22,35,'SKILL DOCTOR',10,teal,True)
        self.text(X+114,35,tag,9,dim)
        self.text(R,35,period,9,dim,True,'right',300)
    def foot(self,caption,page):
        self.rect(X,798,CW,.65,light)
        self.text(X,815,caption,8,dim,limit=CW-62)
        self.text(R,815,page,8,teal,True,'right')
    def finish(self):
        self.c.save()
        return self.buf.getvalue()

def summary(a,u,r,period,kind):
    p=Page('Skill 体检总结')
    t=p.text
    p.brand(period,'01   /   总结')
    n=len(a)
    counts=Counter(x['state'] for x in a)
    known=n-counts['证据不足']
    names=Counter(x['name'] for x in a)
    t(X,73,'Skill 体检总结',23,ink,True)
    t(R,71,r['host']+'   /   '+r['model'],10,dim,False,'right',300)
    t(X,94,f'共 {n} 个可用入口',10.5,teal,True)
    t(X+width(f'共 {n} 个可用入口',10.5,'CB')+10,94,f'涉及 {len(names)} 个名称。{sum(q>1 for q in names.values())} 组同名入口按不同来源分别统计。',9.5,dim)
    cw=(CW-24)/5
    for j,state in enumerate(order):
        x=X+j*(cw+6)
        p.rect(x,108,cw,57,tint[state],6)
        t(x+10,126,state,9,tone[state],True)
        t(x+10,154,counts[state],20,tone[state],True)
    ratio=f"{counts['健康']/known:.1%}" if known else '待核实'
    t(X,189,'健康率  '+ratio,12,teal,True)
    t(R,188,f"健康 {counts['健康']} 项 / 已判断 {known} 项。证据不足的 {n-known} 项不计入健康率。",9,dim,False,'right')
    p.rect(X,205,CW,.75,light)
    observed=[x for x in a if x['n']]
    total=sum(x['n'] for x in observed) if observed or u['complete'] else None
    tk=sum(x['tokens'] or 0 for x in a) if any(x['tokens'] is not None for x in a) else None
    matched=sum(x['full'] or 0 for x in a)
    missing=sum(x['n'] is None for x in a)
    t(X,231,f"全部 Skill 合计  /  近 {u['days']} 天",13,ink,True)
    t(R,230,('每日' if u['days']<=32 else '每时段')+'各入口'+kind+'次数之和',8.8,dim,False,'right')
    nums=[(kind+'总次数',total),('有记录的入口',len(observed) if total!=None else None),
          ('有记录的天数',sum(bool(x) for x in u['daily']) if total!=None else None),
          ('正文 Token 估算' if kind=='读取' else '可归属 Token',tk)]
    for j,(title,val) in enumerate(nums):
        x=X+CW*j/4
        t(x,254,title,8.8,dim)
        t(x,277,number(val),17,ink,True)
    daily=u['daily']
    jump=math.ceil(len(daily)/32)
    vals=[]
    for j in range(0,len(daily),jump):
        group=[v for v in daily[j:j+jump] if v is not None]
        vals.append(sum(group) if group else None)
    step=CW/len(vals)
    peak=max([v or 0 for v in vals]+[1])
    if total is not None:
        p.rect(X,350,CW,.5,light)
        for i,val in enumerate(vals):
            x=X+step*(i+.5)
            h=(val or 0)*49/peak
            bw=min(step*.64,23)
            p.rect(x-bw/2,350-max(2,h),bw,max(2,h),('#046D65' if val==peak else '#21AB9B') if val else '#BDCED7',2)
            if val:t(x,346-h,val,7.5,ink,False,'center',step-1)
            if i in (0,len(vals)-1) or (i%5==0 and i<len(vals)-2):
                dt=date.fromisoformat(u['start'])+timedelta(days=i*jump)
                t(x,363,dt.strftime('%m/%d'),7.3,dim,False,'center')
    else:
        t(X,320,'未取得可靠记录，频率和累计用量未知。',10,dim)
    info=f"每柱 {jump} 天，末柱截至统计日。" if jump>1 else '每柱代表一天。'
    if kind=='读取':
        info+='同一轮读取同一入口只计一次。灰线表示未观测到。读取可能仅为查阅，无法确认调用成功。'
    elif kind=='调用':info+='同一入口按调用 ID 去重。'
    else:info='没有可核实的使用记录。'
    t(X,382,info,8.4,dim,limit=CW)
    t(X,397,f"共 {sum(x['n'] in (1,2) for x in a)} 个入口仅记录到 1 至 2 次{kind}，{missing} 个入口缺少记录，不能据此认定闲置。" if not u['complete'] else f"本期有 {n-len(observed)} 个入口没有调用记录。",8.4,dim)
    p.rect(X,411,CW,.65,light)
    t(X,435,f"单个 Skill 排行  /  近 {u['days']} 天",13,ink,True)
    t(R,434,'同名入口另标来源，组内按数值降序排列',8.5,dim,False,'right')
    sw=(CW-22)/2
    for j,(key,title,col) in enumerate([('n',kind+'次数',teal),('tokens','正文 Token 估算' if kind=='读取' else '可归属 Token',blue)]):
        x=X+j*(sw+22)
        t(x,457,title+'  ·  前十',9.5,col,True)
        rank=sorted([s for s in a if s[key]],key=lambda s:-s[key])[:10]
        if not rank:t(x,485,'无可归属记录',9,dim)
        for i,s in enumerate(rank):
            y=477+i*16
            name=s['name']+(' / '+s['source'] if names[s['name']]>1 else '')
            if width(name,6.7)>132:
                if width(s['name'],6.7)>132:
                    name=s['name'][:13]+'…'+s['name'][-10:]
                else:name=s['name']
            t(x,y,name,8.35,ink,limit=132)
            p.rect(x+138,y-6,65,4,light,2)
            p.rect(x+138,y-6,65*s[key]/rank[0][key],4,col,2)
            t(x+sw,y,number(s[key]),8.5,col,True,'right')
    note=(f"仅 {matched} 次读取与整篇正文匹配，按这些正文估算 Token。未计入部分读取、参考资料和模型输出。" if kind=='读取' else '只统计能独立归属的用量，缺失时保留空值。')
    t(X,646,note,8.4,dim,limit=CW)
    p.rect(X,661,CW,88,'#EEF8F6',6)
    t(X+12,682,'重点判断',10,teal,True)
    block=lines(r['summary'],CW-24,9.3)
    if len(block)>4:raise ValueError('请缩短总结，保留关键结论')
    p.paragraph(X+12,700,block,13.4,9.3)
    cutoff=datetime.fromisoformat(u['end'])
    t(X,769,'统计截止  '+cutoff.strftime('%Y-%m-%d %H:%M %z')+'   ·   '+(f"当前入口按路径统计，另有 {sum(u['other_versions'].values())} 次插件其他版本的读取未计入。" if u.get('other_versions') else '使用记录按本地日期归集。'),8.2,dim)
    t(X,784,'疑似负优化表示存在可能影响效果的约束。仅凭静态检查无法确认效果变差。',8.2,dim)
    p.foot('Skill Doctor  2.2.1    /    只读体检     ·     待关注项详见第二份报告','01 / 01')
    return p.finish()


def row_content(x):
    rule=x['rules'][0]
    anchor=str(rule['start'])+(('-'+str(rule['end'])) if rule['end']!=rule['start'] else '')
    meta=f"{x['source']}  ·  SKILL.md 第 {anchor} 行"
    left=[x['name']] if width(x['name'],7.9,'CB')<=153 else lines(x['name'],153,9.6,'CB')
    purpose=lines(x['purpose'],151,8.25)
    why=lines(x['why'],280,9.05)
    advice=lines(x['advice'],280,9.05)
    if x.get('retire'):why+=lines(x['retire']['proof'],280,9.05)
    evidence=lines(x['evidence'],280,8.15) if x.get('evidence') else []
    height=max(len(left)*13+13+len(purpose)*11.5,(len(why)+len(advice))*13+len(evidence)*11.5+3,58 if x['tokens'] is not None else 48)+16
    return (height,x,left,meta,purpose,why,advice,evidence)

def group_pages(rows,cap=636):
    # Minimum page count first, then even out whitespace.
    parts=[(0,0,[])]
    for end in range(1,len(rows)+1):
        choices=[];used=0
        for start in range(end-1,-1,-1):
            used+=rows[start][0]
            if used>cap:break
            k,cost,pages=parts[start]
            choices.append((k+1,cost+(cap-used)**2,pages+[(start,end)]))
        if not choices:raise ValueError('单条建议过长，请保留核心证据并缩短')
        parts.append(min(choices))
    return [rows[i:j] for i,j in parts[-1][2]]

def issue_index(p,a,u,r,period,kind,pages,total,entry_count):
    t=p.text
    p.c.bookmarkPage('index')
    p.c.addOutlineEntry('问题统计与优先建议','index')
    p.brand(period,'02   /   问题与建议')
    t(X,70,'Skill 体检统计',19,ink,True)
    metrics=[('体检总数',entry_count,ink,'#EFF4F7'),('健康',entry_count-len(a),teal,tint['健康']),('待关注',len(a),orange,tint['疑似负优化'])]
    for j,(label,count,col,bg) in enumerate(metrics):
        x=R-359+122*j
        p.rect(x,48,115,31,bg,5)
        t(x+8,67,label,9.4,col,True)
        t(x+107,68,f'{count} 项',12,col,True,'right',57)
    p.rect(X,88,CW,25,'#EAF1F5',4)
    t(X+11,104,'诊断类别',9,dim,True)
    t(X+151,104,'数量',9,dim,True,'right')
    t(X+187,104,'建议先做什么',9,dim,True)
    t(R-10,104,'明细页',9,dim,True,'right')
    hints=['找出影响结果的限制，核实风险或对照验证','保留独有要求，缩短通用说明','先查替代能力、资源和依赖','先核对缺少的条件，再判断是否需要改动']
    for j,(s,hint) in enumerate(zip(GROUPS,hints)):
        y=113+31*j
        nums=[i+2 for i,(cat,*_) in enumerate(pages) if cat==s]
        cnt=sum(x['state']==s for x in a)
        p.rect(X+11,y+12,6,6,tone[s],2)
        t(X+24,y+19,s,9.5,tone[s],True)
        t(X+151,y+20,f'{cnt} 项',10.5,ink,True,'right')
        t(X+187,y+19,hint if cnt else '本次无此类项目',9,ink if cnt else dim)
        page_range='—' if not nums else str(nums[0]) if len(nums)==1 else f'{nums[0]} - {nums[-1]}'
        t(R-10,y+19,page_range,9.5,ink,True,'right')
        p.rect(X,y+30.5,CW,.6,light)
    uncertain=sum(x['state']=='证据不足' for x in a)
    if a:
        message=f'以下仅列出 {len(a)} 个待关注入口，其中 {len(a)-uncertain} 项有改进建议，{uncertain} 项需补充证据。本次未执行变更。'
    else:
        message='本次已检查的入口没有需要处理的项目。' if entry_count else '没有可读取的入口，本次无法评估。'
    t(X,257,message,9,dim,limit=CW)
    if a:
        t(X,295,'优先核对',14,ink,True)
        t(R,294,'按潜在影响和使用记录选择，同类问题合并提示',8.6,dim,False,'right')
        y=312
        picks=prepare(a,r)
        while picks:
            blocks=[]
            for x in picks:
                what=lines(x['why'],CW-34,9.15)
                how=lines(x['advice'],CW-34,9.15)
                blocks.append((x,what,how,41+(len(what)+len(how))*13))
            if sum(b[3] for b in blocks)<=435:break
            picks=picks[:-1]
        if not picks:
            t(X,y+20,'详细依据和改进建议见各分类。',10,dim)
        else:
            extra=min(20,(435-sum(b[3] for b in blocks))/len(blocks))
            for x,what,how,h in blocks:
                s=x['state']
                page=next(i+2 for i,(_,_,_,rows) in enumerate(pages) if any(b[1]['id']==x['id'] for b in rows))
                label=x['name']+'  /  '+x['source']
                seen='未观测到' if x['n'] is None else f"近 {u['days']} 天{kind} {x['n']} 次"
                p.rect(X,y,3,h-10+extra,tone[s],1)
                y+=extra/2
                t(X+13,y+13,label,10.7,ink,True,limit=295)
                t(R-5,y+13,f'{s}    ·    {seen}    ·    第 {page} 页',8.3,tone[s],True,'right',210)
                yy=p.paragraph(X+13,y+30,what,13,9.15,ink)
                p.paragraph(X+13,yy+1,how,13,9.15,tone[s])
                y+=h+extra/2
    t(X,767,r['host']+'   /   '+r['model'],8.6,dim,limit=CW)
    note='读取可能仅为查阅。同一轮读取同一入口只计一次，未观测到不代表未使用。' if kind=='读取' else '只统计可归属的使用记录。'
    t(X,784,note,8.4,dim)
    p.foot('Skill Doctor  2.2.1    /    只读体检     ·     可用 PDF 书签按类别查阅',f'01 / {total:02d}')
    p.c.showPage()

def detail(entries,u,r,period,kind):
    p=Page('Skill 问题与建议')
    t=p.text
    a=[x for x in entries if x['state'] in GROUPS]
    pages=[]
    for state in GROUPS:
        group=sorted([x for x in a if x['state']==state],key=lambda x:(x['n'] is None,-(x['n'] or 0),x['name'].casefold(),x['source']))
        for i,rows in enumerate(group_pages([row_content(x) for x in group])):
            pages.append((state,i,len(group),rows))
    total=len(pages)+1
    issue_index(p,a,u,r,period,kind,pages,total,len(entries))
    seq=0
    for page,(state,inside,count,rows) in enumerate(pages,2):
        col=tone[state]
        if inside==0:
            mark='group'+str(page)
            p.c.bookmarkPage(mark)
            p.c.addOutlineEntry(f'{state}  /  {count} 项',mark)
        p.brand(period,'02   /   逐项建议')
        t(X,71,state,20,col,True)
        t(X+width(state,20,'CB')+12,70,f'{count} 项',11,dim)
        t(R,69,f"待关注 {len(a)} 项    /    第 {seq+1} 至 {seq+len(rows)} 项",9,dim,False,'right')
        t(X,94,r['host']+'   /   '+r['model'],8.6,dim,limit=200)
        t(R,94,f"每项均统计近 {u['days']} 天，同组按{kind}次数从高到低排列。",8.6,dim,False,'right')
        p.rect(X,108,CW,25,tint[state],4)
        t(X+6,124,'Skill  /  来源与用途',8.5,col,True)
        t(X+168,124,'判断依据与建议',8.5,col,True)
        t(R-5,124,f"{u['days']} 天{kind}",8.5,col,True,'right')
        offset=135
        room=min(17,(636-sum(row[0] for row in rows))/len(rows))
        for height,x,left,meta,purpose,why,advice,evidence in rows:
            seq+=1
            height+=room
            top=offset+16+room*.5
            y=top
            for line in left:
                t(X+6,y,line,9.6,ink,True,limit=153)
                y+=13
            t(X+6,y,meta,7.9,dim,limit=152)
            p.paragraph(X+6,y+12,purpose,11.5,8.25,dim)
            y=p.paragraph(X+168,top,why,13,9.05)
            y=p.paragraph(X+168,y+2,advice,13,9.05,col)
            if evidence:p.paragraph(X+168,y,evidence,11.5,8.15,dim)
            num=x['n']
            t(R-5,top,number(num)+' 次' if num is not None else '未观测到',9 if num is not None else 8.1,ink if num is not None else dim,True,'right')
            if x['days']:
                t(R-5,top+13,f"活跃 {x['days']} 天",8,dim,False,'right')
            if x['last']:
                t(R-5,top+25,'最近 '+x['last'][5:],7.5,dim,False,'right')
            if x['tokens'] is not None:
                t(R-5,top+37,number(x['tokens'])+' T',8,col,True,'right')
                if kind=='读取':t(R-5,top+48,f"匹配 {x['full']}/{x['n']}",7.5,dim,False,'right')
            offset+=height
            p.rect(X,offset,CW,.55,light)
        if offset>772:raise ValueError('明细超出页面')
        note='同轮同一入口计一次。T 为完整正文 Token 估算，匹配数 / 读取数见右列。最近日期为月-日。未观测到不代表未使用。' if kind=='读取' else 'T 为本期可归属 Token。未观测到表示缺少记录。'
        t(X,787,note,8,dim,limit=CW)
        p.foot('Skill Doctor  2.2.1    /    只读体检     ·     彩色文字为建议，未执行变更',f'{page:02d} / {total:02d}')
        p.c.showPage()
    return p.finish()

def build(inv,u,r):
    validate(inv,u,r)
    data=[{**x,**r['reviews'][x['id']],**u['rows'][x['id']]} for x in inv['items']]
    period=f"近 {u['days']} 天    /    {u['start']} 至 {u['end'][:10]}"
    kind='使用' if u['kind']=='未知' else u['kind']
    return summary(data,u,r,period,kind),detail(data,u,r,period,kind)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('inventory','usage','review','out'):ap.add_argument(k)
    ap.add_argument('--font')
    ap.add_argument('--bold')
    a=ap.parse_args()
    init_fonts(a.font,a.bold)
    folder=Path(a.out)
    files=[folder/'01-Skill体检总结.pdf',folder/'02-Skill问题与建议.pdf']
    if any(f.exists() for f in files):raise FileExistsError('请指定新的输出目录')
    inv,u,r=read(a.inventory),read(a.usage),read(a.review)
    pdfs=build(inv,u,r)
    folder.mkdir(parents=True,exist_ok=True)
    for f,buf in zip(files,pdfs):
        with f.open('xb') as stream:stream.write(buf)
        print(f)
    entries=[{**x,**r['reviews'][x['id']],**u['rows'][x['id']]} for x in inv['items']]
    print(handoff(entries,u,r))

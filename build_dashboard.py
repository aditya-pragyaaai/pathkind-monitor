"""Builds dashboard.html (self-contained, no internet needed) from monitor_log.csv + daily_volume_seed.csv.
Run:  python build_dashboard.py   (the monitor tasks run it after every check)"""
import csv, json, os, html
here = os.path.dirname(os.path.abspath(__file__))

def rows(name):
    p = os.path.join(here, name)
    if not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def num(v):
    try:
        return float(v)
    except Exception:
        return None

seed = {r['date']: num(r['calls']) for r in rows('daily_volume_seed.csv')}
log = rows('monitor_log.csv')
days = {}
for r in log:  # later rows win for the same day
    days[r['day_D']] = r
volume = dict(seed)
for d, r in days.items():
    if num(r.get('dash_total_D')) is not None:
        volume[d] = num(r['dash_total_D'])
data = {
    'volume': sorted(volume.items()),
    'days': [
        {k: (num(r[k]) if k in ('received', 'processed', 'backlog', 'kb_imported', 'kb_processed',
                                'kb_failed', 'kb_unprocessed', 'dash_total_D', 'baseline_D') else r.get(k))
         for k in ('day_D', 'report_time', 'received', 'processed', 'backlog', 'kb_imported', 'kb_processed',
                   'kb_failed', 'kb_unprocessed', 'dash_total_D', 'baseline_D', 'status', 'reasons', 'date_checked')}
        for d, r in sorted(days.items())
    ],
    'issues': [r for r in log if (r.get('status') or '').upper() in ('WARNING', 'CRITICAL')],
}
page = """<!doctype html><html><head><meta charset="utf-8"><title>Pathkind Flow Monitor</title>
<style>
*{box-sizing:border-box}
body{font-family:Inter,"Segoe UI",system-ui,sans-serif;margin:0;background:#eef1f7;color:#1b2437}
header{background:linear-gradient(135deg,#1e2a78 0%,#3b5bdb 55%,#7048e8 100%);color:#fff;padding:30px 40px 70px}
header h1{margin:0;font-size:28px;letter-spacing:-.5px}
.sub{opacity:.8;font-size:13px;margin-top:6px}
main{max-width:1180px;margin:-48px auto 40px;padding:0 24px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-bottom:20px}
.card{background:#fff;border-radius:14px;padding:16px 18px;box-shadow:0 4px 14px #1e2a7826;border-top:4px solid #3b5bdb}
.card.good{border-color:#12b76a}.card.warn{border-color:#f79009}.card.bad{border-color:#f04438}
.card b{display:block;font-size:28px;letter-spacing:-.5px;margin-bottom:2px}.card span{color:#6b7592;font-size:12px}
.panel{background:#fff;border-radius:14px;padding:18px 20px;margin-bottom:20px;box-shadow:0 4px 14px #1e2a7814}
h2{font-size:15px;margin:0 0 12px;font-weight:650}
table{border-collapse:collapse;width:100%;font-size:13px}
th{color:#6b7592;font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.5px}
th,td{padding:9px 10px;border-bottom:1px solid #eef0f6;text-align:right}
tr:hover td{background:#f6f8fe}
.tw{overflow-x:auto;max-width:100%}
td{white-space:nowrap}td.l:not(:first-child){white-space:normal;min-width:220px}
.panel{min-width:0;overflow:hidden}
th:first-child,td:first-child,td.l,th.l{text-align:left}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:600}
.pill.OK{background:#d1fadf;color:#05603a}.pill.WARNING{background:#fef0c7;color:#93370d}.pill.CRITICAL{background:#fee4e2;color:#b42318}
.card b.OK{color:#05603a}.card b.WARNING{color:#b54708}.card b.CRITICAL{color:#b42318}
.ok-msg{color:#05603a;background:#d1fadf;padding:12px 16px;border-radius:10px;display:inline-block}
@media(max-width:600px){header{padding:22px 18px 60px}main{padding:0 12px}.card b{font-size:22px}}
</style></head><body>
<header><h1>Pathkind flow monitor</h1><div class="sub" id="sub"></div></header><main>
<div class="cards" id="cards"></div>
<div class="panel"><h2>Calls processed per day (dashboard)</h2><svg id="vol" width="100%" height="220"></svg></div>
<div class="panel"><h2>Files received vs processed (final daily report) and backlog</h2><svg id="flow" width="100%" height="220"></svg>
<div id="noflow" class="sub"></div></div>
<div class="panel"><h2>Issues found</h2><div id="issues"></div></div>
<div class="panel"><h2>Every day checked</h2><div id="days"></div></div>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
const last=D.days[D.days.length-1];
$('sub').textContent='Generated '+new Date().toLocaleString()+' | '+D.days.length+' day(s) with a final report logged, '+D.volume.length+' day(s) of dashboard volume';
const open=D.issues.filter(i=>i.status.toUpperCase()==='CRITICAL').length;
[[last?last.day_D:'-','Last day checked'],[last?last.status:'-','Status'],[last?last.received:'-','Files received'],
 [last?last.backlog:'-','Backlog (received - processed)'],[last?last.kb_failed:'-','KB failed'],[D.issues.length,'Issues logged (critical '+open+')']]
 .forEach(([v,l])=>{const c=document.createElement('div');let t='';
  if(l==='Status')t={OK:'good',WARNING:'warn',CRITICAL:'bad'}[v]||'';
  else if(l.startsWith('KB failed'))t=v>0?'bad':'good';
  else if(l.startsWith('Backlog')&&last)t=v>Math.max(150,last.received*.1)?'bad':v>Math.max(60,last.received*.05)?'warn':'good';
  else if(l.startsWith('Issues'))t=D.issues.length?'warn':'good';
  c.className='card '+t;c.innerHTML='<b class="'+(l==='Status'?v:'')+'">'+(typeof v==='number'?v.toLocaleString():v)+'</b><span>'+l+'</span>';$('cards').appendChild(c)});
function chart(svg,labels,series,opt){ // series: [{name,color,vals,type}]
  const W=svg.clientWidth||900,H=220,p={l:48,r:12,t:10,b:28};svg.setAttribute('viewBox','0 0 '+W+' '+H);
  const max=Math.max(1,...series.flatMap(s=>s.vals.filter(v=>v!=null)))*1.1;
  const n=labels.length,bw=(W-p.l-p.r)/Math.max(n,1);let o='';
  for(let i=0;i<=4;i++){const y=p.t+(H-p.t-p.b)*i/4;o+='<line x1="'+p.l+'" x2="'+(W-p.r)+'" y1="'+y+'" y2="'+y+'" stroke="#e5e7eb"/><text x="4" y="'+(y+4)+'" font-size="10" fill="#667">'+Math.round(max*(1-i/4))+'</text>'}
  const X=i=>p.l+bw*i+bw/2,Y=v=>p.t+(H-p.t-p.b)*(1-v/max);
  series.forEach((s,k)=>{if(s.type==='bar'){s.vals.forEach((v,i)=>{if(v==null)return;const gw=Math.min(bw*0.7,70),w=gw/(opt.groups||1);o+='<rect x="'+(X(i)-gw/2+w*k)+'" y="'+Y(v)+'" width="'+w+'" height="'+(H-p.b-Y(v))+'" rx="3" fill="'+(s.colorFn?s.colorFn(i):s.color)+'"><title>'+labels[i]+' '+s.name+': '+v+'</title></rect>'})}
   else{const pts=s.vals.map((v,i)=>v==null?null:X(i)+','+Y(v)).filter(Boolean).join(' ');o+='<polyline fill="none" stroke="'+s.color+'" stroke-width="2" points="'+pts+'"/>'}});
  labels.forEach((l,i)=>{if(n<=16||i%Math.ceil(n/16)===0)o+='<text x="'+X(i)+'" y="'+(H-10)+'" font-size="9" text-anchor="middle" fill="#667">'+l.slice(5)+'</text>'});
  o+=series.map((s,i)=>'<text x="'+(p.l+i*130)+'" y="'+(H-0)+'" font-size="10" fill="'+s.color+'">&#9632; '+s.name+'</text>').join('');
  svg.innerHTML=o}
const vol=D.volume;const dayStatus={};D.days.forEach(d=>dayStatus[d.day_D]=d.status);
chart($('vol'),vol.map(v=>v[0]),[{name:'Calls',type:'bar',vals:vol.map(v=>v[1]),color:'#2f6fed',
  colorFn:i=>({CRITICAL:'#c0152f',WARNING:'#e0951a'}[dayStatus[vol[i][0]]]||'#2f6fed')}],{});
if(D.days.length){chart($('flow'),D.days.map(d=>d.day_D),[{name:'Received',type:'bar',vals:D.days.map(d=>d.received),color:'#8aa8f0'},
 {name:'Processed',type:'bar',vals:D.days.map(d=>d.processed),color:'#2f6fed'},{name:'Backlog',type:'line',vals:D.days.map(d=>d.backlog),color:'#c0152f'}],{groups:2})}
else $('noflow').textContent='No daily reports logged yet.';
function table(cols,rows,cls){return '<div class="tw"><table><tr>'+cols.map(c=>'<th class="'+(c[2]||'')+'">'+c[1]+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+cols.map(c=>'<td class="'+(c[2]||'')+'">'+(c[0]==='status'?'<span class="pill '+r.status+'">'+r.status+'</span>':(typeof r[c[0]]==='number'?r[c[0]].toLocaleString():(r[c[0]]??'')))+'</td>').join('')+'</tr>').join('')+'</table></div>'}
const cols=[['day_D','Day'],['report_time','Report time'],['received','Received'],['processed','Processed'],['backlog','Backlog'],['kb_imported','KB imp.'],['kb_failed','KB failed'],['kb_unprocessed','KB unproc.'],['dash_total_D','Dashboard'],['baseline_D','Usual'],['status','Status'],['reasons','Reasons','l']];
$('days').innerHTML=D.days.length?table(cols,[...D.days].reverse()):'Nothing logged yet.';
$('issues').innerHTML=D.issues.length?table([['day_D','Day','l'],['status','Status'],['reasons','Reasons','l'],['date_checked','Checked on']],[...D.issues].reverse()):'<span class="ok-msg">&#10003; No issues found so far.</span>';
</script></main></body></html>"""
out = page.replace('__DATA__', json.dumps(data))
with open(os.path.join(here, 'dashboard.html'), 'w', encoding='utf-8') as f:
    f.write(out)
with open(os.path.join(here, 'index.html'), 'w', encoding='utf-8') as f:  # GitHub Pages entry page
    f.write(out)
print('dashboard.html + index.html written:', len(data['days']), 'days,', len(data['issues']), 'issues')

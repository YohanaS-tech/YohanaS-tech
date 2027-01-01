"""Render an animated, blue-and-gold contribution calendar from GitHub data."""
from __future__ import annotations
import datetime as dt
import base64
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from update_future_city import svg_start, txt
from update_dashboard import fetch
PATH=Path(__file__).resolve().parent.parent/"future-city"/"contribution-orbit.svg"
PASS_PATH=PATH.parent/"city-pass.svg"
COLORS=["#14263a","#19466a","#2778a1","#45cacf","#efc77d"]
def level(n): return 0 if n==0 else 1 if n==1 else 2 if n==2 else 3 if n<5 else 4
def render(data,today):
    days={dt.date.fromisoformat(k):int(v) for k,v in data["days"].items() if int(v)>=0}
    valid=[d for d in days if d<=today]
    if len(valid)<300: raise ValueError("GitHub calendar incomplete; retain prior snapshot")
    latest=max(valid); start=min(valid)
    first=start-dt.timedelta(days=(start.weekday()+1)%7)
    weeks=(latest-first).days//7+1
    if not 50<=weeks<=55:raise ValueError("Unexpected calendar coverage")
    step=15.4;cell=12.5;x0=92;y0=99
    out=[svg_start(1000,299,"Contribution orbit","GitHub contribution calendar for the past year. Colors represent the number of contributions per day. Rocket, light pulses and sparkles are decorative."),
    '<style>.pulse-ring{animation:ring 3s ease-out infinite;transform-box:fill-box;transform-origin:center}.space-ship{animation:fly 12s linear infinite}.light-shot{opacity:0;animation:lightshot 12s linear infinite;filter:drop-shadow(0 0 3px #89fff6)}.light-impact{opacity:0;animation:impact 12s linear infinite;transform-box:fill-box;transform-origin:center}.thrust{animation:flame .38s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}@keyframes ring{0%{opacity:.7;transform:scale(.85)}100%{opacity:0;transform:scale(1.7)}}@keyframes fly{0%{transform:translateX(930px)}100%{transform:translateX(80px)}}@keyframes lightshot{0%{transform:translateY(0);opacity:1}2.2%{transform:translateY(var(--rise));opacity:1}2.5%,100%{transform:translateY(var(--rise));opacity:0}}@keyframes impact{0%{opacity:1;transform:scale(.65)}3.7%{opacity:0;transform:scale(2.2)}100%{opacity:0;transform:scale(2.2)}}@keyframes flame{from{transform:scaleY(.55)}to{transform:scaleY(1)}}@media(prefers-reduced-motion:reduce){.pulse-ring,.space-ship,.thrust,.light-shot,.light-impact{animation:none!important}.light-shot,.light-impact{display:none}}</style>',
    txt(32,36,"CONTRIBUTION ORBIT",24,"#e6f5fe",750),txt(33,62,"Real GitHub activity · past year",15,"#96b7c9"),
    txt(968,35,f"{data['total']:,} contributions",24,"#65e3dd",700,"end"),
    txt(968,58,"Snapshot "+latest.isoformat(),13,"#aac2ce",400,"end")]
    month=None
    # Fire a harmless decorative pulse at the lowest active square in each week.
    # Flight and pulse effects share the same 12-second loop; counts never change.
    targets={}
    for w in range(weeks):
        sunday=first+dt.timedelta(days=7*w)
        label_day=sunday+dt.timedelta(days=6)
        if label_day.month!=month:
            if w<weeks-2:out.append(txt(x0+w*step,y0-10,label_day.strftime("%b"),12,"#84a7b8"))
            month=label_day.month
        for i in range(7):
            d=sunday+dt.timedelta(days=i)
            if d not in days or d>latest:continue
            n=days[d];x=x0+w*step;y=y0+i*step
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" fill="{COLORS[level(n)]}"><title>{d.isoformat()}: {n} contributions</title></rect>')
            if n>0: targets[w]=(x+cell/2,y+cell/2)
            if n>=3:
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="4" fill="none" stroke="{COLORS[level(n)]}" stroke-width="1.5" class="pulse-ring" style="animation-delay:-{((w*7+i)%20)*.14:.2f}s"/>')
    for i,lab in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:out.append(txt(x0-10,y0+i*step+10,lab,12,"#9db6c8",400,"end"))
    # A pulse starts when the spaceship crosses each real active week's x position.
    for x,y in targets.values():
        flight_at=12*(930-x)/850
        if not 0<=flight_at<12:continue
        rise=y-203
        shot_delay=(flight_at%12)-12
        impact_delay=((flight_at+.264)%12)-12
        out.append(f'<g class="light-shot" style="--rise:{rise:.2f}px;animation-delay:{shot_delay:.4f}s"><path d="M{x:.2f} 203 v9" stroke="#9dfff4" stroke-width="3" stroke-linecap="round"/><circle cx="{x:.2f}" cy="203" r="2.8" fill="#ffffff"/></g>')
        out.append(f'<circle class="light-impact" cx="{x:.2f}" cy="{y:.2f}" r="8" fill="none" stroke="#ffde95" stroke-width="2.5" style="animation-delay:{impact_delay:.4f}s"/>')
    # One small original vector spacecraft traverses the calendar's orbit.
    out+=['<path d="M75 234 H930" fill="none" stroke="#2c536b" stroke-dasharray="4 7" opacity=".65"/>',
    '<g class="space-ship"><g transform="translate(0 215)"><path class="thrust" d="M-5 19 L0 39 5 19 Z" fill="#f6bc69"/><path d="M0 -12 Q10 0 8 18 L0 14 -8 18 Q-10 0 0 -12Z" fill="#82eae4" stroke="#c2faff" stroke-width="1"/><path d="M-8 12 L-16 23 -5 19 M8 12 L16 23 5 19" fill="#4289ca"/><circle cy="3" r="4" fill="#143b60" stroke="#d5f8ff"/></g></g>',
    txt(32,281,"Less",12,"#a3bac9")]
    for i,col in enumerate(COLORS):out.append(f'<rect x="{68+18*i}" y="268" width="13" height="13" rx="3" fill="{col}"/>')
    out+=[txt(166,281,"More",12,"#a3bac9"),txt(970,281,"Motion is decorative · contribution values are real",12,"#86a9bc",400,"end"),"</svg>"]
    svg="".join(out);ET.fromstring(svg);return svg
def render_city_pass(data, today, portrait):
    """Original portfolio ID layout, restyled for the city. All counts are real."""
    days={dt.date.fromisoformat(k):int(v) for k,v in data["days"].items() if int(v)>=0}
    last=max(d for d in days if d<=today); active=sum(1 for n in days.values() if n)
    joined=dt.datetime.strptime(data["joined"][:7],"%Y-%m").strftime("%b %Y")
    out=[svg_start(1000,505,"Future City portfolio pass","Yohana Seyoum Shiferaw, software engineering student, with real GitHub contribution statistics."),
         '<style>.pass-shimmer{animation:passshine 4s ease-in-out infinite alternate}@keyframes passshine{0%{opacity:.27}100%{opacity:.95}}@media(prefers-reduced-motion:reduce){.pass-shimmer{animation:none!important}}</style>',
         '<ellipse cx="186" cy="260" rx="290" ry="285" fill="url(#aura)"/>',
         # Decorative lanyard, badge and photograph frame.
         '<path d="M155 0 L183 59 223 59 248 0" fill="none" stroke="#316b80" stroke-width="21"/><path d="M155 0 L183 59 223 59 248 0" fill="none" stroke="#6de8e2" stroke-width="2" stroke-dasharray="6 7" class="pass-shimmer"/>',
         '<rect x="183" y="47" width="43" height="38" rx="7" fill="#e6c17b" stroke="#ffdfa1"/>',
         '<rect x="31" y="72" width="343" height="405" rx="20" fill="#081b2a" stroke="#5ecbd6" stroke-width="1.4"/>',
         '<rect x="31" y="72" width="343" height="44" rx="19" fill="#163d50"/><rect x="31" y="100" width="343" height="16" fill="#163d50"/>',
         txt(203,101,"FUTURE CITY PASS",17,"#73ede8",750,"middle"),
         '<rect x="46" y="127" width="313" height="182" rx="12" fill="#102c40" stroke="#447f92"/>',
         '<ellipse cx="203" cy="220" rx="135" ry="95" fill="url(#aura)"/><clipPath id="pass-photo"><rect x="46" y="127" width="313" height="182" rx="12"/></clipPath>',
         f'<image x="54" y="130" width="298" height="285" preserveAspectRatio="xMidYMin meet" clip-path="url(#pass-photo)" href="data:image/png;base64,{base64.b64encode(portrait).decode()}"/>',
         txt(203,337,"Yohana Seyoum Shiferaw",20,"#edf7fd",750,"middle"),
         txt(203,359,"Software Engineering Student",15,"#65d9da",600,"middle"),
         '<path d="M55 371 H350" stroke="#386276"/>',
         txt(55,394,"African Leadership University",14,"#d2e8f3",600),
         txt(55,415,"Kigali, Rwanda",14,"#b3d0db"),
         '<rect x="55" y="427" width="295" height="30" rx="5" fill="#0c2635"/>']
    # Decorative barcode motif, not an actual identity document.
    for i in range(49):
        x=64+i*5.5; width=1+(i*7)%3
        out.append(f'<rect x="{x:.1f}" y="432" width="{width}" height="16" fill="#95d9df" opacity=".75"/>')
    out.extend([txt(203,469,"YOHANAS-TECH",10,"#80b8c8",650,"middle"),
         txt(399,55,"GROWING ON GITHUB",27,"#ecf8ff",750)])
    tiles=[(str(data["repos"]),"Public repos"),(f"{data['total']:,}","Contributions"),(str(active),"Active days"),(joined,"Joined GitHub")]
    for i,(value,label) in enumerate(tiles):
        x=395+i*145;color=("#65e6e2","#eec67f","#90baff","#65e6e2")[i]
        out.append(f'<rect x="{x}" y="74" width="137" height="91" rx="12" fill="#0a2031" stroke="{color}" stroke-opacity=".65"/>')
        out.append(txt(x+68.5,113,value,24 if i==3 else 33,color,750,"middle"))
        out.append(txt(x+68.5,143,label,12,"#c0d5e1",500,"middle"))
    out.extend(['<rect x="395" y="182" width="572" height="253" rx="17" fill="#081c2b" stroke="#38697e"/>',
        txt(416,215,"CONTRIBUTION CALENDAR",19,"#e3c180",700),
        txt(950,215,"Last 26 weeks",13,"#a7c1cf",500,"end")])
    first=last-dt.timedelta(days=(last.weekday()+1)%7+7*25)
    step=18.8; cell=15.5;x0=452;y0=251;month=None
    for w in range(26):
        sunday=first+dt.timedelta(days=7*w)
        label=sunday+dt.timedelta(days=6)
        if label.month!=month:
            if w<25:out.append(txt(x0+w*step,y0-8,label.strftime("%b"),11,"#91b1c3"))
            month=label.month
        for k in range(7):
            d=sunday+dt.timedelta(days=k)
            if d>last or d not in days:continue
            n=days[d];x=x0+w*step;y=y0+k*step
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" fill="{COLORS[level(n)]}"><title>{d.isoformat()}: {n} contributions</title></rect>')
            if n:out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" fill="none" stroke="#e4ffff" stroke-width="1" class="pass-shimmer" style="animation-delay:-{((w+k)%9)*.4:.2f}s"/>')
    for k,day in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:out.append(txt(x0-9,y0+k*step+12,day,11,"#a8c5d3",400,"end"))
    out.append(txt(416,416,"Contributions per day",12,"#a4bfce"))
    for i,col in enumerate(COLORS):
        out.append(f'<rect x="{566+i*55}" y="404" width="13" height="13" rx="3" fill="{col}"/>')
        out.append(txt(584+i*55,416,["0","1","2","3–4","5+"][i],11,"#a4bfce"))
    out.extend([txt(399,457,"Contributions and active days cover the past year.",13,"#b2ccda"),
                txt(399,478,"Real GitHub data · snapshot "+last.isoformat(),12,"#77c1cb"),
                "</svg>"])
    svg="".join(out);ET.fromstring(svg);return svg
def main():
    # Same narrowly scoped calendar query as the existing profile updater.
    # It uses only contribution-day counts, never private repository names or content.
    try:data=fetch(None)
    except Exception:
        token=os.environ.get("GITHUB_TOKEN")
        if not token:raise
        data=fetch(token)
    today=dt.datetime.now(dt.timezone.utc).date()
    svg=render(data,today)
    pass_svg=render_city_pass(data,today,(PATH.parent/"portrait.png").read_bytes())
    for path,body in [(PATH,svg),(PASS_PATH,pass_svg)]:
        if not path.exists() or path.read_text()!=body:path.write_text(body,encoding="utf-8",newline="\n")
    print(f"Refreshed contribution calendar with {len(data['days'])} days.")
if __name__=="__main__":main()


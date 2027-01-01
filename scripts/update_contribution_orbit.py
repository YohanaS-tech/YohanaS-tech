"""Render an animated, blue-and-gold contribution calendar from GitHub data."""
from __future__ import annotations
import datetime as dt
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from update_future_city import svg_start, txt
from update_dashboard import fetch
PATH=Path(__file__).resolve().parent.parent/"future-city"/"contribution-orbit.svg"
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
    out=[svg_start(1000,299,"Contribution orbit","GitHub contribution calendar for the past year. Colors represent the number of contributions per day. Rocket and sparkles are decorative."),
    '<style>.pulse-ring{animation:ring 3s ease-out infinite;transform-box:fill-box;transform-origin:center}.space-ship{animation:fly 12s linear infinite}.thrust{animation:flame .38s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}@keyframes ring{0%{opacity:.7;transform:scale(.85)}100%{opacity:0;transform:scale(1.7)}}@keyframes fly{0%{transform:translateX(860px)}100%{transform:translateX(80px)}}@keyframes flame{from{transform:scaleY(.55)}to{transform:scaleY(1)}}@media(prefers-reduced-motion:reduce){.pulse-ring,.space-ship,.thrust{animation:none!important}}</style>',
    txt(32,36,"CONTRIBUTION ORBIT",24,"#e6f5fe",750),txt(33,62,"Real GitHub activity · past year",15,"#96b7c9"),
    txt(968,35,f"{data['total']:,} contributions",24,"#65e3dd",700,"end"),
    txt(968,58,"Snapshot "+latest.isoformat(),13,"#aac2ce",400,"end")]
    month=None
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
            if n>=3:
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="4" fill="none" stroke="{COLORS[level(n)]}" stroke-width="1.5" class="pulse-ring" style="animation-delay:-{((w*7+i)%20)*.14:.2f}s"/>')
    for i,lab in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:out.append(txt(x0-10,y0+i*step+10,lab,12,"#9db6c8",400,"end"))
    # One small original vector spacecraft traverses the calendar's orbit.
    out+=['<path d="M75 234 H930" fill="none" stroke="#2c536b" stroke-dasharray="4 7" opacity=".65"/>',
    '<g class="space-ship"><g transform="translate(0 215)"><path class="thrust" d="M-5 19 L0 39 5 19 Z" fill="#f6bc69"/><path d="M0 -12 Q10 0 8 18 L0 14 -8 18 Q-10 0 0 -12Z" fill="#82eae4" stroke="#c2faff" stroke-width="1"/><path d="M-8 12 L-16 23 -5 19 M8 12 L16 23 5 19" fill="#4289ca"/><circle cy="3" r="4" fill="#143b60" stroke="#d5f8ff"/></g></g>',
    txt(32,281,"Less",12,"#a3bac9")]
    for i,col in enumerate(COLORS):out.append(f'<rect x="{68+18*i}" y="268" width="13" height="13" rx="3" fill="{col}"/>')
    out+=[txt(166,281,"More",12,"#a3bac9"),txt(970,281,"Motion is decorative · contribution values are real",12,"#86a9bc",400,"end"),"</svg>"]
    svg="".join(out);ET.fromstring(svg);return svg
def main():
    # Same narrowly scoped calendar query as the existing profile updater.
    # It uses only contribution-day counts, never private repository names or content.
    try:data=fetch(None)
    except Exception:
        token=os.environ.get("GITHUB_TOKEN")
        if not token:raise
        data=fetch(token)
    svg=render(data,dt.datetime.now(dt.timezone.utc).date())
    if not PATH.exists() or PATH.read_text()!=svg:PATH.write_text(svg,encoding="utf-8",newline="\n")
    print(f"Refreshed contribution calendar with {len(data['days'])} days.")
if __name__=="__main__":main()

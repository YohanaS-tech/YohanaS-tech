"""Build a GitHub profile city from public repositories only. Standard library."""
from __future__ import annotations
import argparse, base64, datetime as dt, hashlib, html, json, math, os, random, re
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent.parent
OWNER="YohanaS-tech"
CITY=ROOT/"future-city"
START="<!-- CITY_PROJECTS:START -->"; END="<!-- CITY_PROJECTS:END -->"
FSTART="<!-- CITY_FEATURE:START -->"; FEND="<!-- CITY_FEATURE:END -->"
PALETTE=("#4be8e9","#eec67e","#88afff","#8ae6b1","#c2a8ff")
def esc(s): return html.escape(str(s),quote=True)
def txt(x,y,s,size=16,color="#d9e9f5",weight=400,anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>'
def lines(s,n=21):
    words=re.split(r"[-_ ]+",s)
    rows=[]; line=""
    for w in words:
        while len(w)>n:
            if line: rows.append(line);line=""
            rows.append(w[:n]);w=w[n:]
        if len(line)+len(w)+1>n and line: rows.append(line);line=w
        else: line=(line+" "+w).strip()
    if line: rows.append(line)
    return rows if len(rows)<=2 else [rows[0],rows[1][:n-1]+"…"]
def req(url):
    headers={"Accept":"application/vnd.github+json","User-Agent":"Yohana-Future-City","X-GitHub-Api-Version":"2022-11-28"}
    token=os.environ.get("GITHUB_TOKEN")
    if token: headers["Authorization"]="Bearer " + token
    request=urllib.request.Request(url,headers=headers)
    with urllib.request.urlopen(request,timeout=25) as result: return json.load(result)
def fetch_public():
    # No account-wide token: the public endpoint cannot read private repositories.
    result=[]
    for page in range(1,31):
        batch=req(f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=pushed&per_page=100&page={page}")
        if not isinstance(batch,list): raise ValueError("Unexpected GitHub response")
        result+=batch
        if len(batch)<100: return result
    raise ValueError("Too many repository pages; refusing partial refresh")
def safe_repos(repos):
    out=[]
    for r in repos:
        # Require positive public evidence, exact ownership and conservative name syntax.
        if r.get("private") is not False or r.get("visibility","public")!="public": continue
        if (r.get("owner") or {}).get("login","").lower()!=OWNER.lower(): continue
        name=r.get("name","")
        if name.lower() in {OWNER.lower(),"skills-introduction-to-git"} or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",name): continue
        if r.get("archived"): continue
        out.append({"name":name,"url":f"https://github.com/{OWNER}/{name}",
                    "language":str(r.get("language") or "Repository")[:26],
                    "stars":max(0,int(r.get("stargazers_count",0))),
                    "pushed":str(r.get("pushed_at") or "")[:10],
                    "fork":bool(r.get("fork")),"size":int(r.get("size",0))})
    return sorted(out,key=lambda r:(r["pushed"],r["name"]),reverse=True)
def svg_start(w,h,title,desc):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}"><title>{esc(title)}</title><desc>{esc(desc)}</desc>
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#061225"/><stop offset="1" stop-color="#11354a"/></linearGradient><radialGradient id="aura"><stop stop-color="#14d2de" stop-opacity=".28"/><stop offset="1" stop-color="#14d2de" stop-opacity="0"/></radialGradient><linearGradient id="front" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#224b66"/><stop offset="1" stop-color="#0c2237"/></linearGradient><linearGradient id="rail" x1="0" x2="1"><stop stop-color="#225165"/><stop offset=".5" stop-color="#5cfff0"/><stop offset="1" stop-color="#356475"/></linearGradient></defs>
<style>text{{font-family:system-ui,-apple-system,'Segoe UI',Arial,sans-serif}}.win{{animation:blink 5s ease-in-out infinite alternate}}.rail{{animation:travel 8s linear infinite}}.orb{{animation:float 5s ease-in-out infinite alternate}}@keyframes blink{{0%,25%{{opacity:.22}}70%,100%{{opacity:.92}}}}@keyframes travel{{from{{transform:translateX(-160px)}}to{{transform:translateX(1070px)}}}}@keyframes float{{from{{opacity:.4}}to{{opacity:1}}}}@media(prefers-reduced-motion:reduce){{.win,.rail,.orb{{animation:none!important}}}}</style><rect width="{w}" height="{h}" rx="22" fill="url(#sky)" stroke="#34546a"/>'''
def backdrop(w,h,seed=3):
    rng=random.Random(seed)
    out=[f'<ellipse cx="{w*.68}" cy="{h*.69}" rx="{w*.53}" ry="{h*.76}" fill="url(#aura)"/>']
    for i in range(62):
        x=rng.randint(15,w-15);y=rng.randint(10,int(h*.65))
        out.append(f'<circle cx="{x}" cy="{y}" r="{rng.choice([.6,.8,1,1.3])}" fill="#a4d5e4" opacity="{rng.uniform(.25,.65):.2f}"/>')
    floor=h-26
    for x in range(8,w-15,30):
        height=rng.randrange(22,max(27,min(120,h//2)));wid=rng.randint(20,42);y=floor-height
        out.append(f'<rect x="{x}" y="{y}" width="{wid}" height="{height}" fill="#102b40" stroke="#20455b"/>')
        for yy in range(y+11,floor-4,14):
            for xx in range(x+5,x+wid-3,8):
                if rng.random()<.30:out.append(f'<rect x="{xx}" y="{yy}" width="3" height="4" fill="#4e7b8c" opacity=".45"/>')
    out.append(f'<path d="M0 {floor} H{w}" stroke="#3b7d8e" stroke-width="2"/>')
    return "".join(out)
def hero(portrait):
    out=[svg_start(1000,355,"Hi, I’m Yohana","Software engineering student exploring AI and responsible technology."),backdrop(1000,355)]
    out+=['<rect x="27" y="26" width="590" height="303" rx="19" fill="#071828" fill-opacity=".94" stroke="#2e6074"/>',
          '<rect x="48" y="50" width="36" height="4" rx="2" fill="#59ece2"/>',
          txt(98,57,"PROJECT CITY / YOHANA SEYOUM",13,"#6ce7e3",700),
          txt(48,111,"Hi, I’m",39,"#b2d1df"),txt(45,174,"Yohana.",68,"#f0fbff",750),
          txt(50,211,"Software Engineering Student",24,"#cee6f0",600),
          txt(50,239,"African Leadership University · Kigali",17,"#a4bbcb"),
          txt(50,272,"Learning. Building. Exploring responsible AI.",17,"#73dfdd",500),
          '<ellipse cx="802" cy="190" rx="158" ry="154" fill="url(#aura)"/>',
          '<ellipse cx="802" cy="178" rx="146" ry="150" fill="none" stroke="#4fe8e5" stroke-opacity=".30" class="orb"/>',
          f'<image x="638" y="28" width="326" height="307" preserveAspectRatio="xMidYMax meet" href="data:image/png;base64,{base64.b64encode(portrait).decode()}"/>',
          '<path d="M627 335 H972" stroke="#53e0dc" stroke-width="2" opacity=".7"/>','</svg>']
    return "".join(out)
def tower(x,y,r,i):
    w=216; h=154; dep=34; col=PALETTE[i%len(PALETTE)]
    out=[f'<path d="M{x} {y} L{x+dep} {y-19} H{x+w+dep} L{x+w} {y} Z" fill="#235065" stroke="{col}" stroke-opacity=".8"/>',
         f'<path d="M{x+w} {y} L{x+w+dep} {y-19} V{y+h-19} L{x+w} {y+h} Z" fill="#112e42" stroke="{col}" stroke-opacity=".5"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#front)" stroke="{col}" stroke-width="1.5"/>',
         f'<path d="M{x+4} {y+5} H{x+w-4}" stroke="{col}" stroke-width="3"/>']
    for rj in range(6):
        for c in range(9):
            xx=x+12+c*22; yy=y+13+rj*19
            out.append(f'<rect x="{xx}" y="{yy}" width="9" height="8" rx="1" fill="{col}" opacity=".48" class="win" style="animation-delay:-{(rj*7+c*3+i)%17*.31:.2f}s"/>')
    out.append(f'<rect x="{x+8}" y="{y+35}" width="{w-16}" height="62" rx="7" fill="#071928" stroke="{col}"/>')
    for j,line in enumerate(lines("Campaign Compass" if r["name"].lower()=="campaign-compass" else r["name"])):
        out.append(txt(x+w/2,y+57+j*20,line,17,"#f0fbff",700,"middle"))
    out.append(f'<rect x="{x+8}" y="{y+120}" width="{w-16}" height="23" rx="5" fill="#091c2b" stroke="{col}" stroke-opacity=".45"/>')
    out.append(txt(x+w/2,y+136,("Fork · " if r["fork"] else "")+r["language"],13,col,600,"middle"))
    out.append(txt(x+w/2,y+h+23,"Updated "+(r["pushed"] or "not available"),12,"#90b8ca",400,"middle"))
    return "".join(out)
def projects(repos):
    # All public non-archived repositories are listed, with up to 3 named towers per district.
    shown=repos[:12]; rows=max(1,math.ceil(len(shown)/3)); h=145+rows*231
    title=f"{len(repos)} showcased public project"+("s" if len(repos)!=1 else "")
    out=[svg_start(1000,h,"Project City",title+". Named towers represent public repositories; moving lights are decorative."),backdrop(1000,h,7),
         txt(32,39,"PUBLIC PROJECT DISTRICT",24,"#dceefa",750),
         txt(33,64,title+" · names and updates from GitHub",15,"#8db8c9"),
         txt(966,39,"AUTO REFRESH",14,"#6ee6dd",700,"end")]
    for i,r in enumerate(shown):
        row=i//3; row_count=min(3,len(shown)-row*3)
        x=44+(3-row_count)*159.5+(i%3)*319; y=105+row*231
        out.append(f'<path d="M{x-14} {y+154} H{x+230} L{x+269} {y+135} H{x+25} Z" stroke="#40758d" fill="#122e42"/>')
        out.append(tower(x,y,r,i))
    if not shown:out.append(txt(500,205,"No public project repositories yet.",23,"#abc6d7",500,"middle"))
    if len(repos)>len(shown):out.append(txt(500,h-11,f"+ {len(repos)-len(shown)} more in the linked list below",15,"#b4d5e3",600,"middle"))
    else:out.append(txt(500,h-11,"City lights are decorative · project information is real",12,"#7aaebb",400,"middle"))
    out+=['<g opacity=".7"><path d="M26 82 H974" stroke="#32647e" stroke-width="3"/><path d="M25 82 H102" class="rail" stroke="#67fff2" stroke-width="3" stroke-linecap="round"/></g>','</svg>']
    return "".join(out)
def activity(repos):
    count=len(repos); stars=sum(r["stars"] for r in repos); last=max((r["pushed"] for r in repos),default="") or "—"
    out=[svg_start(1000,210,"Public repository activity","Public project count, stars and latest repository push date, based on public GitHub metadata."),
         txt(32,40,"CITY CONTROL PANEL",24,"#edf9ff",750)]
    for i,(value,label,col) in enumerate([(str(count),"Showcased public projects",PALETTE[0]),(str(stars),"Showcased project stars",PALETTE[1]),(last,"Latest showcased project push",PALETTE[2])]):
        x=30+i*321
        out.append(f'<rect x="{x}" y="61" width="298" height="104" rx="13" fill="#071827" stroke="{col}" stroke-opacity=".65"/>')
        out.append(txt(x+17,104,value,30,col,750)); out.append(txt(x+17,137,label,16,"#c0d8e4"))
    out.append(txt(32,191,"Public portfolio projects only; excludes this profile and Git training exercise.",14,"#86acbc"))
    out.append("</svg>")
    return "".join(out)
def demo():
    return svg_start(1000,200,"Campaign Compass example","A fictional $300 request with an 8 percent return limit. Ad A rejected, B gets $180, C $120. Evaluator passes.")+'''
<text x="32" y="36" font-size="22" fill="#e5f8ff" font-weight="700">CAMPAIGN COMPASS / EXAMPLE</text><text x="968" y="35" text-anchor="end" font-size="15" fill="#9cd9e4">AI orchestration · Budget planning &amp; verification</text>
<rect x="30" y="59" width="175" height="97" rx="13" fill="#102d43" stroke="#6feee6"/><text x="117" y="92" text-anchor="middle" font-size="17" fill="#c4e4ed">Budget</text><text x="117" y="123" text-anchor="middle" font-size="29" font-weight="700" fill="#6feee6">$300</text><text x="117" y="143" text-anchor="middle" font-size="12" fill="#b1c5d2">Max returns 8%</text>
<path d="M205 107 H249 M249 107 V71 H282 M249 107 H515 M249 107 V144 H748" stroke="#4de6e3" stroke-width="2" stroke-dasharray="7 5" fill="none"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="2s" repeatCount="indefinite"/></path>
<rect x="282" y="56" width="199" height="100" rx="13" fill="#221c2b" stroke="#f28a8a"/><text x="381" y="85" font-size="16" text-anchor="middle" fill="#f2b8b8">Ad A · rejected</text><text x="381" y="123" font-size="28" text-anchor="middle" fill="#f28a8a" font-weight="700">20%</text><text x="381" y="143" font-size="12" text-anchor="middle" fill="#e1a5a5">return rate</text>
<rect x="515" y="56" width="199" height="100" rx="13" fill="#0c2b39" stroke="#5ce8d8"/><text x="614" y="85" font-size="16" text-anchor="middle" fill="#d6fffa">Ad B · funded</text><text x="614" y="123" font-size="30" text-anchor="middle" fill="#5ce8d8" font-weight="700">$180</text><text x="614" y="143" font-size="12" text-anchor="middle" fill="#b4cbd3">within cap</text>
<rect x="748" y="56" width="222" height="100" rx="13" fill="#132b3d" stroke="#edc67f"/><text x="859" y="85" font-size="16" text-anchor="middle" fill="#f8e0b7">Ad C · funded</text><text x="859" y="123" font-size="30" text-anchor="middle" fill="#edc67f" font-weight="700">$120</text><text x="859" y="143" font-size="12" text-anchor="middle" fill="#d1c5b0">remaining budget</text>
<text x="30" y="181" fill="#8debc6" font-size="15" font-weight="600">Evaluator: PASS · 56 expected kept orders · fictional worked example</text></svg>'''
def other_projects(repos):
    # The featured Campaign Compass demo is already a clickable visual card.
    return [r for r in repos if r["name"].lower()!="campaign-compass"]
def card_name(repo):
    return "project-"+hashlib.sha256(repo["name"].lower().encode()).hexdigest()[:16]+".svg"
def project_card(repo):
    color=PALETTE[int(hashlib.sha256(repo["name"].encode()).hexdigest()[:2],16)%len(PALETTE)]
    out=[svg_start(320,90,repo["name"],"View this public GitHub repository."),
         f'<rect x="12" y="12" width="5" height="66" rx="2" fill="{color}" class="orb"/>']
    name=lines(repo["name"],26)
    for i,line in enumerate(name):
        out.append(txt(28,29+i*19,line,16,"#effaff",700))
    out.append(txt(28,74,repo["language"],13,color,500))
    out.append(txt(292,74,"VIEW",12,"#a8d4df",700,"end"))
    out.append("</svg>")
    return "".join(out)
def readme_links(repos):
    links=[]
    for r in other_projects(repos):
        links.append(f'<a href="{esc(r["url"])}"><img src="future-city/cards/{card_name(r)}" width="320" alt="{esc(r["name"])} · {esc(r["language"])}"></a>')
    return "\n".join(links)+"<br>\n" if links else ""
def build(raw,root=ROOT):
    repos=safe_repos(raw); city=root/"future-city"
    src=(root/"README.md").read_text(encoding="utf-8")
    if src.count(START)!=1 or src.count(END)!=1: raise ValueError("Missing README city markers")
    a,b=src.split(START);_,c=b.split(END)
    profile=a+START+"\n"+readme_links(repos)+END+c
    if profile.count(FSTART)!=1 or profile.count(FEND)!=1: raise ValueError("Missing featured project markers")
    head,rest=profile.split(FSTART); _,tail=rest.split(FEND)
    feature="\n"
    if any(r["name"].lower()=="campaign-compass" for r in repos):
        feature="\n<a href=\"https://github.com/YohanaS-tech/campaign-compass\"><img src=\"future-city/campaign-demo.svg\" width=\"100%\" alt=\"Fictional example: $300 budget, 8% return limit, reject A, fund B with $180 and C with $120, evaluator passes.\"></a><br>\n"
    profile=head+FSTART+feature+FEND+tail
    outputs={city/"hero.svg":hero((city/"portrait.png").read_bytes()),city/"projects.svg":projects(repos),city/"activity.svg":activity(repos),city/"campaign-demo.svg":demo(),root/"README.md":profile}
    cards=city/"cards"
    cards.mkdir(exist_ok=True)
    outputs.update({cards/card_name(r):project_card(r) for r in other_projects(repos)})
    for path,body in outputs.items():
        if path.suffix==".svg":ET.fromstring(body)
    # Validate all data before any writes; HTTP/network errors preserve previous files.
    for path,body in outputs.items():
        if not path.exists() or path.read_text(encoding="utf-8")!=body: path.write_text(body,encoding="utf-8",newline="\n")
    # Remove only generated project cards that are no longer public/featured.
    for path in cards.glob("project-*.svg"):
        if path not in outputs: path.unlink()
    print(f"Refreshed {len(repos)} public project repositories.")
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--fixture",type=Path);args=parser.parse_args()
    raw=json.loads(args.fixture.read_text()) if args.fixture else fetch_public()
    build(raw)
if __name__=="__main__": main()

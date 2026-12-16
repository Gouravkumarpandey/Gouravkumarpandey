"""Render a public-only GitHub profile snapshot using the standard library."""
import json, math
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.request import urlopen
from html import escape

user = 'Gouravkumarpandey'
def fetch(path, index):
    with urlopen('https://api.github.com/'+path, timeout=40) as response:
        return json.load(response)

profile = fetch(f'users/{user}', 3)
repos = fetch(f'users/{user}/repos?per_page=100&sort=pushed&type=owner', 1)
for page in range(2, math.ceil(profile['public_repos']/100)+1):
    repos += fetch(f'users/{user}/repos?per_page=100&sort=pushed&type=owner&page={page}', page+4)
result = fetch(f'search/commits?q=author:{user}+is:public&sort=author-date&per_page=100', 2)
assert not result['incomplete_results'] and all(not r['private'] for r in repos)
tz = ZoneInfo('Asia/Kolkata')
today = datetime.now(tz).date()
dates = [datetime.fromisoformat(item['commit']['author']['date']).astimezone(tz)
         for item in result['items'] if not item['repository']['private']]
assert dates and repos
langs = Counter(r['language'] for r in repos if not r['fork'] and r['language'])
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="498" viewBox="0 0 1000 498" font-family="DejaVu Sans, sans-serif">']
def rect(x,y,w,h,color,r=3):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
def label(x,y,s,size=14,c='#a4b1c1',weight=400,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
def title(x,y,s):
    label(x,y,s,17,'#58a6ff',600)
rect(0,0,1000,498,'#0d1117',16)
title(28,36,'GitHub overview')
label(970,36,today.strftime('%d %b %Y'),14,anchor='end')
for i,(n,s) in enumerate([(len(repos),'Public repositories'),(profile['followers'],'Followers'),(sum(r['stargazers_count'] for r in repos),'Stars received'),(profile['created_at'][:4],'Joined GitHub')]):
    x=28+i*244
    label(x,82,n,30,'#f0f6fc',700)
    label(x,106,s)
rect(28,128,944,1,'#30363d')
title(28,163,'Commits by hour')
title(514,163,'Commit calendar')
label(28,187,f'Latest {len(dates)} public commits · IST')
label(514,187,'Same sample · last 26 weeks')
def bars(counts,n,step,width,base,names):
    for i in range(n):
        x=28+step*i
        h=round(65*counts[i]/max(counts.values()))
        rect(x,base-max(h,2),width,max(h,2),'#3fb950' if h else '#30363d')
        if counts[i] and n==7:
            label(x+width/2,base-h-6,counts[i],12,anchor='middle')
        if n==7 or i%3==0:
            label(x+width/2,base+21,names[i],12,anchor='middle')
bars(Counter(d.hour for d in dates),24,18,12,270,range(24))
title(28,337,'Commits by weekday')
bars(Counter(d.weekday() for d in dates),7,62,42,441,'Mon Tue Wed Thu Fri Sat Sun'.split())
days=Counter(d.date() for d in dates)
start=today-timedelta(days=175+today.weekday())
def face(points,c):
    svg.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in points)+f'" fill="{c}"/>')
for i in range(26):
    for j in range(7):
        day=start+timedelta(days=i*7+j)
        if day>today: continue
        n=days[day]
        x,y=612+13*(i-j),229+4*i+4*j
        z=min(42,round(11*math.log2(n+1)))
        if n:
            face([(x-12,y-z+4),(x,y-z+8),(x,y+8),(x-12,y+4)],'#238636')
            face([(x,y-z+8),(x+12,y-z+4),(x+12,y+4),(x,y+8)],'#196c2e')
        face([(x,y-z),(x+12,y-z+4),(x,y-z+8),(x-12,y-z+4)],('#7ee787' if n>2 else '#3fb950') if n else '#293443')
title(514,392,'Primary languages')
label(514,414,'Public repositories excluding forks · top four')
x=514
for i,(name,num) in enumerate(langs.most_common(4)+[('Other',sum(v for _,v in langs.most_common()[4:]))]):
    color=['#f1e05a','#4493f8','#f78166','#db61a2','#8b949e'][i]
    w=452*num/sum(langs.values())
    if w>1: rect(x,430,w-1,10,color,2)
    x+=w
    label([514,646,775,853,917][i],466,f'{name} {num}',12,color)
Path('metrics.svg').write_text('\n'.join(svg+['</svg>'])+'\n')

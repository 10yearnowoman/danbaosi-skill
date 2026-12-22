#!/usr/bin/env python3
"""Validate experimental A/P anchors, article index and original corpus completeness (no writes)."""
import json
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'references'/'sources'
p=json.loads((SOURCE/'paragraphs.json').read_text(encoding='utf-8'))
idx=json.loads((SOURCE/'article-index.json').read_text(encoding='utf-8'))
ids={x['id'] for x in p}
assert len(p)==1585 and len(ids)==1585
assert [x['id'] for x in p]==[f'P{i:04d}' for i in range(1,1586)]
assert len([a for a in idx if a['characters']])==37
ranges={a['id']:(int(a['start'][1:]),int(a['end'][1:])) for a in idx}
errors=[]; count=0; sources=set()
for file in sorted((ROOT/'v2'/'danbaosi-core').rglob('*.md')):
    s=file.read_text(encoding='utf-8')
    for m in re.finditer(r'\b(A\d{2})\s+P(\d{4})(?:[–—-](?:P)?(\d{4}))?',s):
        a,lo,hi=m.groups(); n=int(lo); end=int(hi or lo); count+=1;sources.add(a)
        if a not in ranges or not ranges[a][0]<=n<=end<=ranges[a][1]:
            errors.append((str(file.relative_to(ROOT)),m.group(0)))
        if any(f'P{i:04d}' not in ids for i in range(n,end+1)):
            errors.append((str(file.relative_to(ROOT)),m.group(0),'missing paragraph'))
assert not errors, errors
assert len(sources)>=5
print(json.dumps({'paragraphs':len(p),'nonempty_articles':37,'explicit_ap_ranges':count,'distinct_articles':len(sources),'status':'PASS'},ensure_ascii=False))

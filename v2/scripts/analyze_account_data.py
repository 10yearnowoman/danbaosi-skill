#!/usr/bin/env python3
"""Read-only video-account retrospective. Missing numbers stay null; no conversion imputation."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

REQUIRED = ('视频ID','发布时间','播放量','完播率','平均播放时长','推荐','喜欢','评论量','分享量','关注量','转发聊天和朋友圈')
EVENTS = ('推荐','喜欢','评论量','分享量','关注量','企微链接点击次数','企微链接点击人数','添加到通讯录次数','添加到通讯录人数')
MISSING = {'','-','—','--','N/A','NA','null'}

def numeric(value, suffix=''):
    if value is None or value.strip() in MISSING:
        return None
    s = value.strip().replace(',', '')
    if suffix and s.endswith(suffix):
        s=s[:-len(suffix)].strip()
    x=float(s)
    if x<0: raise ValueError(f'negative numeric value: {value}')
    return x

def rounded(x):
    return round(x, 4) if x is not None else None

def aggregate(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        absent=set(REQUIRED)-set(reader.fieldnames or [])
        if absent: raise ValueError(f'missing columns: {sorted(absent)}')
        rows=list(reader)
    if not rows: raise ValueError('empty file')
    ids=[r['视频ID'] for r in rows]
    dup=[k for k,v in Counter(ids).items() if not k or v>1]
    if dup: raise ValueError('duplicate or empty video IDs; reconcile before summing')
    demand=['播放量','完播率','平均播放时长',*EVENTS,'转发聊天和朋友圈']
    vals={key:[numeric(r.get(key),'%' if key=='完播率' else '秒' if key=='平均播放时长' else '') for r in rows] for key in demand}
    views=vals['播放量']
    if any(v is None for v in views): raise ValueError('missing views: do not construct an invalid denominator')
    if any(v is not None and v>100 for v in vals['完播率']): raise ValueError('completion exceeds 100%')
    def avg(key):
        known=[v for v in vals[key] if v is not None]
        paired=[(v,w) for v,w in zip(vals[key],views) if v is not None]
        wt=sum(w for _,w in paired)
        return {'simple_mean':rounded(mean(known) if known else None),'known_rows':len(known),'view_weighted_proxy':rounded(sum(v*w for v,w in paired)/wt if wt else None)}
    event_counts={}
    for key in EVENTS:
        known=[(v,w) for v,w in zip(vals[key],views) if v is not None]
        total=sum(v for v,_ in known) if known else None
        # Only full coverage permits whole-account per-play reporting.
        denom=sum(views) if len(known)==len(rows) else None
        event_counts[key]={'known_rows':len(known),'observed_total':total,'per_1000_plays':rounded(total/denom*1000 if denom and total is not None else None)}
    top=sorted(zip(ids,views),key=lambda x:x[1],reverse=True)[:3]
    return {'file':Path(path).name,'n':len(rows),'date_min':min(r['发布时间'] for r in rows),'date_max':max(r['发布时间'] for r in rows),'views_total':sum(views),'views_mean':rounded(mean(views)),'views_median':median(views),'avg_watch_seconds':avg('平均播放时长'),'completion_percent':avg('完播率'),'events':event_counts,'share_equals_chat_forward_all':all(a is not None and b is not None and a==b for a,b in zip(vals['分享量'],vals['转发聊天和朋友圈'])),'top3_views_share':rounded(sum(v for _,v in top)/sum(views) if sum(views) else None),'warnings':['The view-weighted value is a proxy, not a verified backend denominator.','No double counting shares and chat-forward fields.','Cumulative snapshots with no common observation time cannot identify causal effects.','No conversion implied by blank contact fields.']}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('csv_file',nargs='+')
    args=parser.parse_args()
    print(json.dumps([aggregate(p) for p in args.csv_file],ensure_ascii=False,indent=2))

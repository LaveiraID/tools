#!/usr/bin/env python3
"""LAVEIRA STUDIO GitHub Actions publisher. No third-party Python dependencies."""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

API='https://api.github.com'
GRAPH='https://graph.threads.net/v1.0'
OWNER=os.getenv('GITHUB_REPOSITORY','')
BRANCH=os.getenv('GITHUB_REF_NAME','main')
GITHUB_TOKEN=os.getenv('GITHUB_TOKEN','')
THREADS_TOKEN=os.getenv('THREADS_ACCESS_TOKEN','')
THREADS_USER=os.getenv('THREADS_USER_ID','')
STATE_PATH='data/state.json'
NOW=datetime.now(ZoneInfo('Asia/Jakarta'))

def request(url,method='GET',payload=None,headers=None):
    head={'User-Agent':'LaveiraStudio-GitHub/1.0',**(headers or {})}
    if isinstance(payload,dict):
        payload=json.dumps(payload).encode('utf-8'); head['Content-Type']='application/json'
    req=urllib.request.Request(url,data=payload,headers=head,method=method)
    try:
        with urllib.request.urlopen(req,timeout=50) as response:
            raw=response.read(); return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        body=e.read(800).decode('utf-8','replace')
        # Never echo any auth token or secret from the response.
        body=body.replace(THREADS_TOKEN,'[REDACTED]') if THREADS_TOKEN else body
        raise RuntimeError(f'HTTP {e.code}: {body}') from None

def github(path,method='GET',payload=None):
    return request(f'{API}/repos/{OWNER}/{path}',method,payload,{'Authorization':f'Bearer {GITHUB_TOKEN}','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})

def get_json(path):
    d=github('contents/'+path+f'?ref={urllib.parse.quote(BRANCH)}')
    data=base64.b64decode(d['content'].replace('\n',''))
    return json.loads(data.decode()),d['sha']

def write_state(state,sha):
    content=base64.b64encode((json.dumps(state,ensure_ascii=False,indent=2)+'\n').encode()).decode()
    body={'message':'studio: update publishing state','content':content,'sha':sha,'branch':BRANCH}
    return github('contents/'+STATE_PATH,'PUT',body)['content']['sha']

def post_form(endpoint,params):
    data=urllib.parse.urlencode(params).encode()
    return request(GRAPH+endpoint,'POST',data,{'Content-Type':'application/x-www-form-urlencoded'})

def get_container(container):
    qs=urllib.parse.urlencode({'fields':'status,error_message','access_token':THREADS_TOKEN})
    return request(f'{GRAPH}/{urllib.parse.quote(str(container))}?{qs}')

def publish(post):
    params={'access_token':THREADS_TOKEN,'text':post['caption']}
    typ=post.get('mediaType','TEXT')
    if typ in ('VIDEO','IMAGE'):
        media=post.get('mediaPath','')
        if not media.startswith('media/') or '..' in media: raise RuntimeError('Media path tidak valid')
        parts=[urllib.parse.quote(part,safe='') for part in media.split('/')]
        mediaurl=f'https://{OWNER.split("/")[0]}.github.io/{OWNER.split("/")[1]}/'+('/'.join(parts))
        # Meta needs a publicly retrievable, direct URL.
        params.update({'media_type':typ,('video_url' if typ=='VIDEO' else 'image_url'):mediaurl})
    else: params['media_type']='TEXT'
    container=post_form('/me/threads',params).get('id')
    if not container:raise RuntimeError('Threads tidak mengembalikan container ID')
    if typ in ('VIDEO','IMAGE'):
        for attempt in range(24):
            time.sleep(10)
            s=get_container(container)
            if s.get('status')=='FINISHED':break
            if s.get('status') in ('ERROR','EXPIRED'):raise RuntimeError('Media processing: '+str(s.get('error_message') or s['status']))
        else:raise RuntimeError('Media belum selesai diproses; cek manual sebelum retry')
    # Once the publish request starts, the outcome may be uncertain on timeouts.
    # The reservation remains for the slot to avoid automatic duplicate posts.
    result=post_form('/me/threads_publish',{'creation_id':container,'access_token':THREADS_TOKEN})
    if not result.get('id'):raise RuntimeError('Publish response tidak mengandung ID; cek Threads manual')
    return result['id']

def main():
    if not GITHUB_TOKEN or not OWNER or '/' not in OWNER:
        print('Missing GitHub environment');return 1
    settings,_=get_json('data/settings.json')
    if not settings.get('enabled'):
        print('Automation paused');return 0
    if not THREADS_TOKEN or not THREADS_USER:
        print('Missing THREADS_ACCESS_TOKEN or THREADS_USER_ID GitHub Secrets');return 1
    slots=settings.get('slots',[])
    day=NOW.date().isoformat()
    eligible=[]
    for slot in slots:
        try:
            hour,minute=map(int,slot.split(':'))
            start=NOW.replace(hour=hour,minute=minute,second=0,microsecond=0)
            if start<=NOW<=start+timedelta(minutes=89): eligible.append((start,slot))
        except (ValueError,TypeError):continue
    if not eligible:
        print('No slots in 89-minute catchup window');return 0
    eligible.sort()
    posts,_=get_json('data/posts.json')
    if not isinstance(posts,list):return 1
    state,sha=get_json(STATE_PATH)
    state.setdefault('reserved',{});state.setdefault('history',[]);state.setdefault('lastPosted',{})
    available=[p for p in posts if p.get('active') and p.get('caption') and p.get('id')]
    if not available:
        print('No active content');return 0
    for _,slot in eligible:
        key=f'{day}/{slot}'
        if key in state['reserved']:continue
        # Rotation takes the least recently published content, oldest first for ties.
        post=min(available,key=lambda p:(state['lastPosted'].get(p['id'],'0000'),p.get('createdAt',''),p['id']))
        # Commit reservation BEFORE contacting Threads. A crash cannot cause a duplicate retry.
        state['reserved'][key]={'postId':post['id'],'status':'processing','at':NOW.isoformat()}
        sha=write_state(state,sha)
        outcome='review'; msg='Status publikasi tidak pasti; periksa akun Threads secara manual'; result_id=None
        try:
            result_id=publish(post)
            outcome='published';msg=f'Threads ID: {result_id}'
            state['lastPosted'][post['id']]=NOW.isoformat()
        except Exception as error:
            # Failure might occur AFTER Threads received the publishing request.
            outcome='review';msg=str(error)[:300]
            print('Publish requires review:',msg)
        state['reserved'][key]['status']=outcome
        state['history'].append({'slot':key,'postId':post['id'],'name':post.get('name',''),'status':outcome,'at':datetime.now(ZoneInfo('Asia/Jakarta')).isoformat(),'message':msg})
        state['history']=state['history'][-150:]
        state['lastRun']=datetime.now(ZoneInfo('Asia/Jakarta')).isoformat()
        sha=write_state(state,sha)
        print(f'Slot {key}: {outcome}')
        # Exactly one slot per workflow invocation; avoids accidental multi-post catchups.
        return 0
    print('No unprocessed due slots');return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print('Workflow error:',str(e)[:350]);sys.exit(1)

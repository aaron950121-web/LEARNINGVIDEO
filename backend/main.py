import os, sqlite3, json, re
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name('.env'))
app=FastAPI(title='逐步學習 API')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['*'],allow_headers=['*'])
DB=Path(__file__).with_name('learning.db')
@contextmanager
def db():
    c=sqlite3.connect(DB)
    try:
        with c:
            c.execute('CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, data TEXT)')
            yield c
    finally:
        c.close()
DEFAULT={'interests':[{'name':'人工智慧','level':1},{'name':'英文','level':2},{'name':'程式設計','level':1},{'name':'投資理財','level':2}], 'minutes':240,'language':'不限','dark':False,'reason':True,'saved':[],'history':[],'done':[],'feedback':{}}
@app.get('/api/profile')
def profile():
    with db() as c:
        row=c.execute('SELECT data FROM profile WHERE id=1').fetchone()
    return {**DEFAULT,**json.loads(row[0])} if row else DEFAULT
@app.put('/api/profile')
def save_profile(data:dict):
    with db() as c: c.execute('INSERT OR REPLACE INTO profile VALUES (1,?)',(json.dumps(data,ensure_ascii=False),))
    return data
DEMO=[('aircAruvnKk','But what is a neural network?','3Blue1Brown','人工智慧',1,19),('IHZwWFHWa-w','Gradient descent, how neural networks learn','3Blue1Brown','人工智慧',2,21),('eMlx5fFNoYc','Attention in transformers, visually explained','3Blue1Brown','人工智慧',3,26),('rfscVS0vtbw','Learn Python – Full Course for Beginners','freeCodeCamp.org','程式設計',1,240),('kqtD5dpn9C8','Python for Beginners','Programming with Mosh','程式設計',1,60),('HXV3zeQKqGY','SQL Tutorial – Full Database Course for Beginners','freeCodeCamp.org','程式設計',2,180),('PHe0bXAIuk0','How The Economic Machine Works','Principles by Ray Dalio','投資理財',1,31)]
def duration(s):
    m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',s)
    return round(sum(int(x or 0)*k for x,k in zip(m.groups(),[60,1,1/60])),2) if m else 0

def classify(title,description):
    t=(title+' '+description[:1500]).lower()
    if re.search(r'advanced|底層|進階|architecture|transformer|proof|證明',t): return 3
    if re.search(r'beginner|入門|零基礎|初學|basics|introduction',t): return 1
    return 2

def yt(endpoint,**params):
    key=os.getenv('YOUTUBE_API_KEY','').strip()
    try:
        with urlopen('https://www.googleapis.com/youtube/v3/'+endpoint+'?'+urlencode({**params,'key':key}),timeout=20) as r: return json.load(r)
    except Exception: raise HTTPException(502,'YouTube API 請求失敗，請檢查金鑰、配額及網路。')
@app.get('/api/videos')
def videos(q:str='',topic:str='全部',level:int=0,minutes:int=240,language:str='不限',page:str=''):
    key=os.getenv('YOUTUBE_API_KEY','').strip()
    if not key:
        items=[dict(id=i,title=t,channel=c,topic=n,level=l,minutes=d,thumbnail=f'https://i.ytimg.com/vi/{i}/hqdefault.jpg',reason='示範難度分類',views=None) for i,t,c,n,l,d in DEMO if (topic=='全部' or n==topic) and (not q or q.lower() in (t+n).lower()) and (not level or l==level) and d<=minutes and language in ('不限','英文')]
        return {'items':items,'next':None,'mode':'demo'}
    query=(q or (topic if topic!='全部' else 'knowledge education tutorial'))+' '+{1:'入門 beginner',2:'實作 intermediate',3:'進階 advanced'}.get(level,'教學 tutorial')
    params=dict(part='snippet',type='video',q=query,maxResults=25,videoEmbeddable='true',videoSyndicated='true')
    if page: params['pageToken']=page
    if language!='不限': params['relevanceLanguage']={'中文':'zh-Hant','英文':'en','日文':'ja'}.get(language,'en')
    search=yt('search',**params); ids=[v['id']['videoId'] for v in search.get('items',[])]
    details=yt('videos',part='snippet,contentDetails,statistics,status',id=','.join(ids)) if ids else {'items':[]}
    items=[]
    for v in details.get('items',[]):
        s=v['snippet']; d=duration(v['contentDetails']['duration']); l=classify(s['title'],s.get('description',''))
        if d>minutes or (level and l!=level) or not v.get('status',{}).get('embeddable',False): continue
        items.append(dict(id=v['id'],title=s['title'],channel=s['channelTitle'],topic=topic if topic!='全部' else q or '知識探索',level=l,minutes=d,thumbnail=s['thumbnails'].get('high',s['thumbnails']['default'])['url'],reason='依標題與描述估計難度',views=v.get('statistics',{}).get('viewCount')))
    return {'items':items,'next':search.get('nextPageToken'),'mode':'live'}

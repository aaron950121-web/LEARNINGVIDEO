import os, sqlite3, json, re
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from threading import RLock
import time
import base64
import html
from itertools import zip_longest
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from recommendation import assess, difficulty
from semantic import review
from content_summary import content_summary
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
DEFAULT={'interests':[{'name':'人工智慧','level':1},{'name':'英文','level':2},{'name':'程式設計','level':1},{'name':'投資理財','level':2}], 'minutes':240,'language':'不限','dark':False,'reason':True,'saved':[],'history':[],'done':[],'feedback':{},'notes':{},'ratings':{},'watchProgress':{}}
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

TOPIC_TERMS={
    '人工智慧':['人工知能','機械学習','深層学習','人工智慧','人工智能','ai','machine learning','deep learning','neural network','chatgpt','transformer','機器學習','深度學習'],
    '籃球':['バスケ','バスケットボール','籃球','篮球','basketball','運球','投籃'],
    '健身':['筋トレ','フィットネス','トレーニング','ワークアウト','健身','重訓','肌力','增肌','減脂','fitness','workout','strength training'],
    '歷史':['歴史','歷史','历史','history','historical','朝代','古代','革命'],
    '程式設計':['プログラミング','程式','編程','编程','python','javascript','programming','coding','sql'],
    '台灣歷史':['台灣歷史','臺灣歷史','台湾历史','台湾の歴史','台湾史','taiwan history','history of taiwan'],
    '投資理財':['投資','理財','投资','理财','finance','investing','economic'],
    '英文':['英文','英語','英语','english'],
}
def normalize_topic(text):
    return text.lower().translate(str.maketrans('运篮学练础湾历术门','運籃學練礎灣歷術門'))

def topic_match(text,topic):
    text=normalize_topic(text)
    core=re.sub(r'(?:教學|教程|課程|入門|訓練|練習)$','',normalize_topic(topic)).strip() or normalize_topic(topic)
    if core=='高中英文':
        return bool(re.search(r'高中英文|高中英語|學測英文|学测英文|分科英文|統測英文|统测英文|high school english',text)) or bool(re.search(r'英文|英語|english',text) and re.search(r'高中|學測|学测|分科|統測|统测|高一|高二|高三',text))
    aliases={
        '運球':['運球','控球','dribbling','dribble','ball handling','ドリブル'],
        '控球':['運球','控球','dribbling','dribble','ball handling','ドリブル'],
    }
    terms=aliases.get(core,TOPIC_TERMS.get(topic,TOPIC_TERMS.get(core,[core])))
    return any(re.search(r'(?<![a-z])'+re.escape(normalize_topic(t))+r'(?![a-z])',text) if t.isascii() else normalize_topic(t) in text for t in terms)

def is_short(title,minutes):
    return minutes<=3 or bool(re.search(r'(?<![a-z])#?shorts?(?![a-z])',title,re.I))

ENGLISH_SKILLS=r'文法|語法|语法|句型|時態|时态|關係詞|关系词|關係代名詞|假設語氣|假设语气|倒裝句|倒装句|分詞構句|分词构句|名詞子句|名词子句|閱讀測驗|阅读测验|作文|寫作|写作|grammar|subjunctive|inversion|participle clauses?|essay writing'
def english_lesson(title):
    t=normalize_topic(title)
    # Specific grammar lessons and textbook chapters are instructional even
    # when their titles omit the literal word "tutorial".
    return bool(re.search(ENGLISH_SKILLS,t,re.I) and re.search(r'英文|英語|english|grammar|subjunctive|participle|高中|學測|高考|教學|教程|例句|練習',t,re.I)) or bool(re.search(r'英文|英語|english',t,re.I) and re.search(r'(?:book\s*\d+.*(?:lesson|unit)\s*\d+)|(?:課文|课文).*(?:講解|讲解|教學|精讀|精读)',t,re.I))

def teaching_evidence(title, description=''):
    """Conservative metadata heuristic, not a claim to have watched the video.

    Topic, beginner level, explanations and generic guides are not evidence of
    practical instruction. Description evidence must accompany a concrete title
    so course advertisements cannot turn unrelated videos into tutorials.
    """
    t=normalize_topic(title)
    if re.search(r'official (?:music video|mv)|官方.*mv|音樂錄影帶|音乐录影带|歌單|歌单|bgm|健身音樂|健身音乐|運動音樂|运动音乐|workout (?:music|playlist)|搞笑|短劇|短剧|精華|精华|highlights|prank|comedy|比賽回顧|比赛回顾',t,re.I):
        return None
    # Explicit steps/actions can still make a "news tools" tutorial practical.
    action=re.search(r'實作|实作|實操|实操|操作|步驟|步骤|示範|示范|練習|练习|跟練|跟练|課表|课表|菜單|菜单|訓練計[劃划]|训练计划|如何(?:使用|製作|制作|建立|安裝|安装|設定|设置|練|练)|怎[麼么](?:用|做|練|练)|手把手|做出|完成.*專案|完成.*项目|\bhow to\b|step[ -]by[ -]step|hands[ -]on|walkthrough|follow[ -]along|build (?:a|an|your)|やり方|作り方|使い方|実践|実装',t,re.I)
    if re.search(r'新聞|新闻|快訊|快讯|趨勢|趋势|未來|未来|心得|訪談|访谈|座談|座谈|觀點|观点|盤點|盘点|懶人包|懒人包|\bnews\b|\btrends?\b|\bfuture\b|\binterview\b|\breaction\b',t,re.I) and not action:
        return None
    if english_lesson(t): return '英文文法／讀寫教材'
    if re.search(r'教學|教程|手把手|\btutorials?\b|\bhow to\b|step[ -]by[ -]step|hands[ -]on|walkthrough|やり方|作り方|使い方',t,re.I):
        return '操作教學'
    if action:
        return '步驟／示範／實作'
    if re.search(r'課程|课程|\bcourse\b|\blesson\b',t,re.I) and re.search(r'python|javascript|sql|編程|编程|程式|coding|programming|英文|英語|英语|english|文法|grammar|口說|口语|speaking|吉他|鋼琴|钢琴|guitar|piano|繪畫|绘画|drawing|攝影|摄影|photography',t,re.I):
        return '技能課程'
    if re.search(r'運球|控球|投籃|投篮|深蹲|硬舉|硬举|臥推|卧推|臀推|划船|髖外展|髋外展|肌力|腹肌|dribbl|shooting|squat|deadlift|push[ -]?up|筋トレ',t,re.I) and re.search(r'訓練|训练|技巧|姿勢|姿势|動作|动作|練|练|training|workout|drills?|exercise|フォーム|練習',t,re.I):
        return '動作訓練'
    concrete=re.search(r'運球|控球|深蹲|硬舉|硬举|python|sql|chatgpt|excel|安裝|安装|製作|制作|程式|專案|项目|dribbl|squat|deadlift',t,re.I)
    if concrete and re.search(r'操作步驟|操作步骤|動作示範|动作示范|逐步教學|逐步教学|實作練習|实作练习|step[ -]by[ -]step|follow[ -]along|hands[ -]on',description[:600],re.I):
        return '具體技能＋步驟說明'
    return None

def educational(title,topics=None,description=''):
    return teaching_evidence(title,description) is not None

def teaching_query(query, language):
    # A Chinese curriculum name should keep Chinese teaching vocabulary even
    # when the preferred spoken language is English.
    curriculum=bool(re.search(r'高中英文|學測英文|学测英文',query))
    hint='教學' if curriculum else 'やり方' if language=='日文' else 'tutorial' if language=='英文' else '教學' if re.search(r'[\u4e00-\u9fff]',query) else 'tutorial'
    # Preserve topic terms and attach the teaching intent to every OR branch.
    return '|'.join(part.strip()+' '+hint for part in query.split('|') if part.strip())

def advanced_teaching_query(query,language):
    branches=[]
    for part in query.split('|'):
        part=part.strip()
        if not part: continue
        if re.search(r'高中英文|學測英文|学测英文',part):
            branches.extend([part+' 進階文法 教學',part+' 作文 高分句型 教學',part+' 倒裝句 教學'])
        elif re.search(r'英文|英語|英语|\benglish\b',part,re.I):
            hint='進階文法 寫作 教學' if re.search(r'[\u4e00-\u9fff]',part) else 'advanced grammar writing lesson'
            branches.append(part+' '+hint)
        else:
            base=teaching_query(part,language)
            hint='上級' if language=='日文' else '進階' if re.search(r'[\u4e00-\u9fff]',part) else 'advanced'
            branches.append(base+' '+hint)
    return '|'.join(branches)

def classify(title,description):
    return difficulty(title,description)[0]

def description_summary(description):
    """Extract a short overview and chapter labels; no transcript/AI claims."""
    lines=[html.unescape(re.sub(r'https?://\S+','',line)).strip() for line in description.splitlines()]
    overview=[]; chapters=[]
    for line in lines:
        if not line: continue
        chapter=re.match(r'^(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:：]?\s*(.+)',line)
        if chapter:
            chapters.append({'time':chapter[1],'title':chapter[2][:140]})
            continue
        if re.search(r'訂閱|订阅|按讚|点赞|優惠|优惠|折扣|購買|购买|贊助|赞助|合作邀約|合作邀约|追蹤|追踪|subscribe|affiliate|sponsor|discount|instagram|facebook|line@',line,re.I): continue
        if line.startswith(('#','@')) or len(line)<10: continue
        if len(overview)<3: overview.append(line[:240])
    return {'source':'YouTube 影片簡介','overview':'\n'.join(overview)[:600], 'chapters':chapters[:8]}

API_LOCK=RLock()
def yt(endpoint,**params):
    key=os.getenv('YOUTUBE_API_KEY','').strip()
    cache_key=json.dumps([endpoint,params],sort_keys=True,ensure_ascii=False)
    with API_LOCK:
        with db() as c:
            c.execute('CREATE TABLE IF NOT EXISTS video_cache (key TEXT PRIMARY KEY, created REAL, data TEXT)')
            row=c.execute('SELECT created,data FROM video_cache WHERE key=?',(cache_key,)).fetchone()
        if row and time.time()-row[0]<21600: return json.loads(row[1])
        try:
            with urlopen('https://www.googleapis.com/youtube/v3/'+endpoint+'?'+urlencode({**params,'key':key}),timeout=20) as r: data=json.load(r)
        except HTTPError as e:
            try: reasons=[x.get('reason') for x in json.load(e).get('error',{}).get('errors',[])]
            except Exception: reasons=[]
            if 'quotaExceeded' in reasons or 'dailyLimitExceeded' in reasons:
                raise HTTPException(429,'YouTube 今日配額已用完，請於配額重設後再試。') from None
            if e.code==429 or 'rateLimitExceeded' in reasons:
                raise HTTPException(429,'YouTube 請求達到限制，請查看 Google Cloud 配額，稍後再試。') from None
            raise HTTPException(502,'YouTube API 請求失敗，請檢查金鑰限制與 API 設定。') from None
        except Exception:
            raise HTTPException(502,'暫時無法連線 YouTube，請稍後再試。') from None
        with db() as c:
            c.execute('INSERT OR REPLACE INTO video_cache VALUES (?,?,?)',(cache_key,time.time(),json.dumps(data,ensure_ascii=False)))
            c.execute('DELETE FROM video_cache WHERE created<?',(time.time()-21600,))
        return data
@app.get('/api/videos')
def videos(q:str='',topic:str='全部',level:int=0,minutes:int=240,language:str='不限',page:str='',batch_size:int=50,retrieval_level:int=0):
    key=os.getenv('YOUTUBE_API_KEY','').strip()
    if not key:
        items=[dict(id=i,title=t,channel=c,topic=n,level=l,minutes=d,thumbnail=f'https://i.ytimg.com/vi/{i}/hqdefault.jpg',reason='示範技能課程 · 難度為預設分類',views=None) for i,t,c,n,l,d in DEMO if educational(t) and not is_short(t,d) and (topic=='全部' or n==topic) and (not q or topic_match(t,q)) and (not level or l==level) and d<=minutes and language in ('不限','英文')]
        return {'items':items,'next':None,'mode':'demo'}
    selected=[topic] if topic!='全部' else [x['name'] for x in profile()['interests']]
    selected=list(dict.fromkeys(selected))
    if not q and not selected: return {'items':[],'next':None,'mode':'live'}
    if topic=='全部' and not q:
        # Keep separate cursors: a broad OR search can fill every slot with one
        # popular subject. Round-robin filtered results instead.
        if page:
            try:
                state=json.loads(base64.urlsafe_b64decode(page.encode()).decode())
                if state['topics']!=selected or not isinstance(state['pages'],dict): raise ValueError()
                cursors=state['pages']
                if any(t not in selected or not isinstance(v,str) for t,v in cursors.items()): raise ValueError()
            except Exception:
                raise HTTPException(400,'分類已變更或分頁無效，請重新整理。') from None
        else:
            cursors={t:'' for t in selected}
        active=list(cursors.items())[:50]
        groups=[]; pending=dict(list(cursors.items())[50:]); warnings=[]
        # Each round retrieves at most fifty candidates across normal-sized
        # interest lists. Filtering may leave fewer displayed lessons.
        per_topic=max(1,50//max(1,len(active)))
        for t,token in active:
            try:
                result=videos(topic=t,level=level,minutes=minutes,language=language,page=token,batch_size=per_topic,retrieval_level=retrieval_level)
                groups.append(result['items'])
                if result['next']: pending[t]=result['next']
            except HTTPException as e:
                pending[t]=token
                warnings.append(t+'：'+str(e.detail))
        seen=set(); mixed=[]
        for row in zip_longest(*groups):
            for item in row:
                if item and item['id'] not in seen:
                    seen.add(item['id']); mixed.append(item)
        next_page=base64.urlsafe_b64encode(json.dumps({'topics':selected,'pages':pending},ensure_ascii=False).encode()).decode() if pending else None
        return {'items':mixed,'next':next_page,'mode':'live','warning':'；'.join(warnings)}
    raw_query=q.strip() or '|'.join(selected)
    query=advanced_teaching_query(raw_query,language) if retrieval_level==3 else teaching_query(raw_query,language)
    params=dict(part='snippet',type='video',q=query,maxResults=max(1,min(50,batch_size)),videoEmbeddable='true',videoSyndicated='true')
    if page: params['pageToken']=page
    if language!='不限': params['relevanceLanguage']={'中文':'zh-Hant','英文':'en','日文':'ja'}.get(language,'en')
    search=yt('search',**params); ids=[v['id']['videoId'] for v in search.get('items',[])]
    details=yt('videos',part='snippet,contentDetails,statistics,status',id=','.join(ids)) if ids else {'items':[]}
    candidates=[]
    for v in details.get('items',[]):
        s=v['snippet']; d=duration(v['contentDetails']['duration'])
        if is_short(s['title'],d) or d>minutes or not v.get('status',{}).get('embeddable',False): continue
        candidates.append({'id':v['id'],'title':s['title'],'description':s.get('description','')[:1000]})
    semantic,analysis_mode=review(candidates,raw_query,db) if candidates else ({},'disabled')
    metadata={v['id']:v for v in details.get('items',[])}
    items=[]
    for candidate in candidates:
        v=metadata[candidate['id']]; s=v['snippet']
        evaluation=assess(s['title'],s.get('description',''),raw_query,topic_match,teaching_evidence)
        if v['id'] in semantic: evaluation.update(semantic[v['id']])
        if evaluation['relevance']<70 or evaluation['teaching']<65: continue
        l=evaluation['level'] if evaluation['confidence']!='low' else 0
        if level and l!=level: continue
        matched=[t for t in selected if topic_match(s['title'],t)]
        subject=matched[0] if matched else (q or topic)
        items.append(dict(id=v['id'],title=s['title'],channel=s['channelTitle'],topic=subject,level=l,minutes=duration(v['contentDetails']['duration']),thumbnail=s['thumbnails'].get('high',s['thumbnails']['default'])['url'],reason='依標題／簡介評估：'+(evaluation['evidence'] or '教學內容')+' · '+evaluation['level_reason'],assessment=evaluation,views=v.get('statistics',{}).get('viewCount')))
    items.sort(key=lambda item:(item['assessment']['relevance'],item['assessment']['teaching']),reverse=True)
    return {'items':items,'next':search.get('nextPageToken'),'mode':'live','analysis_mode':analysis_mode}

@app.get('/api/videos/{video_id}/summary')
def video_summary(video_id:str):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}',video_id): raise HTTPException(400,'影片識別碼無效。')
    return content_summary(video_id,db)

@app.post('/api/videos/{video_id}/summary')
def generate_video_summary(video_id:str):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}',video_id): raise HTTPException(400,'影片識別碼無效。')
    return content_summary(video_id,db,generate=True)

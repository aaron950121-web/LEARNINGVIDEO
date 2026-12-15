"""Shared, conservative metadata assessment for every learning subject."""
import re
import unicodedata


def clean(text):
    return unicodedata.normalize('NFKC', text).lower().translate(str.maketrans('运篮学练础湾历术门','運籃學練礎灣歷術門'))


def intent_parts(query):
    # Preserve the user's subject and skill; remove only request filler.
    query=clean(query)
    query=re.sub(r'我想(?:要)?學(?:習)?|請教我|如何學(?:習)?|怎麼學(?:習)?', ' ', query)
    query=re.sub(r'教學|教程|課程|入門|進階|初學者|tutorials?|advanced|beginner', ' ', query)
    return re.findall(r'[a-z0-9+#.]+|[\u4e00-\u9fff]+',query)


def relevance(title, description, query, matcher):
    parts=intent_parts(query)
    if not parts: return 0
    title=clean(title); description=clean(description[:600])
    scores=[]
    for part in parts:
        if matcher(title,part): scores.append(100); continue
        # CJK compounds may be split by punctuation, e.g. Python 資料分析.
        if re.fullmatch(r'[\u4e00-\u9fff]{4,}',part):
            grams=[part[i:i+2] for i in range(len(part)-1)]
            coverage=sum(g in title for g in grams)/len(grams)
            if coverage>=.75:
                scores.append(80); continue
        # Description supports a subject only when at least one title anchor
        # exists. Advertising other courses cannot establish relevance alone.
        scores.append(55 if matcher(description,part) else 0)
    return round(sum(scores)/len(scores)) if min(scores)>=55 and max(scores)>=80 else 0


def difficulty(title, description=''):
    t=clean(title)
    basic=bool(re.search(r'零基礎|初學|新手|入門|基礎|基本|beginner|\bbasics?\b|introduction|初心者',t))
    high=bool(re.search(r'進階|进阶|高階|高級|高级|深入|底層|上級|advanced|效能優化|性能优化|多執行緒|多线程|分散式|分布式|系統設計|設計模式|動態規劃|反向傳播|綜合應用|混合題|長難句|倒裝句|假設語氣|分詞構句|高分作文|論證|連續變向|戰術決策|多指獨立|即興編曲|system design|dynamic programming|backpropagation|subjunctive|inversion|argumentative essay',t))
    middle=bool(re.search(r'中階|中級|应用|應用|實作|实作|專案|项目|練習|练习|示範|示范|課表|課文|文法|句型|操作|intermediate|hands.on|project|exercise|drills?|workout|grammar|lesson\s*\d',t))
    if basic and high: return 2, '涵蓋入門至進階，跨程度課程'
    if basic: return 1, '標題有基礎或入門證據'
    if high: return 3, '標題有進階或複雜技能證據'
    if middle: return 2, '標題有實作或應用教材證據'
    return 0, '標題資訊不足，難度未確認'


def assess(title,description,query,matcher,teaching):
    related=relevance(title,description,query,matcher)
    evidence=teaching(title,description)
    # Study strategies and shopping recommendations are not skill lessons.
    if re.search(r'讀書分享|讀書方法|讀書計畫|選購|購買指南|值得買|study tips|buying guide',clean(title)):
        evidence=None
    level,level_reason=difficulty(title,description)
    return dict(relevance=related,teaching=90 if evidence else 0,level=level,
                confidence='medium' if level else 'low',evidence=evidence or '',
                level_reason=level_reason,method='rules')

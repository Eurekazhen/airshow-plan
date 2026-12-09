#!/usr/bin/env python3
# 抓取珠海航展实时信息 -> live.json（GitHub Actions 定时运行）
import json, urllib.request, urllib.parse, datetime, xml.etree.ElementTree as ET, re, sys

UA={'User-Agent':'Mozilla/5.0 (compatible; airshow-live-bot)'}
out={'updated':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%m-%d %H:%M'),'weather':None,'news':[]}

# 1) 天气：珠海金湾机场 (22.006,113.376)
try:
    wurl=('https://api.open-meteo.com/v1/forecast?latitude=22.006&longitude=113.376'
          '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max'
          '&hourly=temperature_2m,precipitation_probability,wind_speed_10m,weather_code'
          '&timezone=Asia%2FShanghai&forecast_days=7')
    w=json.load(urllib.request.urlopen(urllib.request.Request(wurl,headers=UA),timeout=30))
    days=[]
    d=w['daily']
    for i,dt in enumerate(d['time']):
        days.append({'date':dt,'code':d['weather_code'][i],'tmax':d['temperature_2m_max'][i],'tmin':d['temperature_2m_min'][i],
                     'rain':d['precipitation_probability_max'][i],'wind':d['wind_speed_10m_max'][i],'gust':d['wind_gusts_10m_max'][i]})
    # 12/13 逐时（表演时段 9-17点）
    hourly=[]
    h=w['hourly']
    for i,t in enumerate(h['time']):
        if t.startswith('2026-12-13') and 9<=int(t[11:13])<=17:
            hourly.append({'t':t[11:16],'temp':h['temperature_2m'][i],'rain':h['precipitation_probability'][i],'wind':h['wind_speed_10m'][i],'code':h['weather_code'][i]})
    out['weather']={'days':days,'showday':hourly}
except Exception as e:
    print('weather fail',e,file=sys.stderr)

# 2) 新闻：Google News RSS 搜索"珠海航展"（近3天，取15条）
def fetch_news(q,limit):
    url='https://news.google.com/rss/search?q='+urllib.parse.quote(q+' when:3d')+'&hl=zh-CN&gl=CN&ceid=CN:zh-Hans'
    try:
        raw=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30).read()
        root=ET.fromstring(raw)
        items=[]
        for it in root.iter('item'):
            title=it.findtext('title') or ''
            link=it.findtext('link') or ''
            pub=it.findtext('pubDate') or ''
            src=it.find('{*}source')
            source=src.text if src is not None else ''
            # 去标题尾部的 " - 来源"
            title=re.sub(r'\s*-\s*[^-]+$','',title) if source else title
            try:
                pd=datetime.datetime.strptime(pub,'%a, %d %b %Y %H:%M:%S %Z')
                pub=pd.strftime('%m-%d %H:%M')
            except Exception: pass
            items.append({'title':title,'link':link,'pub':pub,'source':source})
            if len(items)>=limit:break
        return items
    except Exception as e:
        print('news fail',q,e,file=sys.stderr);return []

seen=set()
for q,n in [('珠海航展',12),('珠海航展 飞行表演 OR 歼-35 OR 交通管制',6)]:
    for it in fetch_news(q,n):
        if it['title'] not in seen:
            seen.add(it['title']);out['news'].append(it)
out['news']=out['news'][:16]

json.dump(out,open('live.json','w',encoding='utf-8'),ensure_ascii=False)
print('weather:',bool(out['weather']),'news:',len(out['news']))
# 2일마다 GitHub Actions가 실행: YouTube에서 치이 직캠을 검색해 seed.js 갱신
import json, os, re, urllib.parse, urllib.request, datetime, html

KEY = os.environ["YT_API_KEY"]
CHII = re.compile(r"치이|chii|ちい", re.I)
path = os.path.join(os.path.dirname(__file__), "seed.js")
src = open(path, encoding="utf-8").read()
body = src[src.index("const SEED=") + len("const SEED="):].rstrip().rstrip(";")
items = json.loads(re.sub(r"(\{|,)(id|title|channel|date):", r'\1"\2":', body))
known = {v["id"]: v for v in items}

for q in ["17Hz 이나츠 치이 직캠", "17Hz ちい 直撮り", "17Hz Chii fancam"]:
    url = "https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode(
        {"part": "snippet", "type": "video", "maxResults": 50, "order": "date", "q": q, "key": KEY})
    data = json.load(urllib.request.urlopen(url))
    for it in data.get("items", []):
        s = it["snippet"]; t = html.unescape(s["title"])
        if CHII.search(t):
            known[it["id"]["videoId"]] = {"id": it["id"]["videoId"], "title": t,
                                          "channel": html.unescape(s["channelTitle"]), "date": s["publishedAt"][:10]}

out = sorted(known.values(), key=lambda v: v["date"], reverse=True)
today = datetime.date.today().isoformat()
with open(path, "w", encoding="utf-8") as f:
    f.write(f"// 직캠 목록 (자동 갱신: {today}, 2일 주기)\n")
    f.write("window.UPDATED='" + today + "';\n")
    f.write("const SEED=" + json.dumps(out, ensure_ascii=False, indent=0) + ";\n")
print(len(out), "videos")

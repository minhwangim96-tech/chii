# 2일마다 GitHub Actions가 실행: YouTube에서 치이 직캠을 검색해 seed.js 갱신
import json, os, re, urllib.parse, urllib.request, datetime, html

KEY = os.environ["YT_API_KEY"]
# 검색어 (원하는 만큼 추가 가능)
QUERIES = ["17Hz 이나츠 치이 직캠", "이나츠 치이 직캠", "이나츠", "17Hz chii", "17Hz 치이", "이나츠 치이",
           "이나츠 직캠", "17Hz 직캠", "17Hz fancam", "17Hz ちい",
           "이나츠 아카", "이나츠 시논", "17Hz 아카", "17Hz 시논"]
CHII = re.compile(r"치이|chii|ちい", re.I)
GROUP = re.compile(r"17\s*hz|이나츠", re.I)
OTHERS = re.compile(r"시논|아카|shinon|\baka\b|しのん|あか", re.I)

path = os.path.join(os.path.dirname(__file__), "seed.js")
src = open(path, encoding="utf-8").read()
body = src[src.index("const SEED=") + len("const SEED="):].rstrip().rstrip(";")
try:
    items = json.loads(body)
except Exception:
    items = json.loads(re.sub(r"(\{|,)(id|title|channel|date):", r'\1"\2":', body))
known = {v["id"]: v for v in items}

def keep(title, desc):
    if CHII.search(title):                       # 제목에 치이 → 포함
        return True
    if GROUP.search(title):                      # 17Hz·이나츠 → 전체캠·아카·시논 직캠 모두 포함
        return True
    return bool(CHII.search(desc) and GROUP.search(desc))

for q in QUERIES:
    token = None
    for _ in range(2):  # 검색어마다 최대 100개
        p = {"part": "snippet", "type": "video", "maxResults": 50, "order": "date", "q": q, "key": KEY}
        if token: p["pageToken"] = token
        data = json.load(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode(p)))
        for it in data.get("items", []):
            s = it["snippet"]; t = html.unescape(s["title"]); d = html.unescape(s.get("description", ""))
            if keep(t, d):
                known[it["id"]["videoId"]] = {"id": it["id"]["videoId"], "title": t,
                                              "channel": html.unescape(s["channelTitle"]), "date": s["publishedAt"][:10]}
        token = data.get("nextPageToken")
        if not token: break

# 영상 길이(초) 채우기 → 60초 미만은 사이트에서 '숏폼' 탭으로 분류
def iso_sec(s):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m: return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d*86400 + h*3600 + mi*60 + se

need = [i for i, v in known.items() if "sec" not in v]
for k in range(0, len(need), 50):
    p = {"part": "contentDetails", "id": ",".join(need[k:k+50]), "key": KEY}
    data = json.load(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(p)))
    for it in data.get("items", []):
        known[it["id"]]["sec"] = iso_sec(it["contentDetails"].get("duration"))

out = sorted(known.values(), key=lambda v: v["date"], reverse=True)
today = datetime.date.today().isoformat()
with open(path, "w", encoding="utf-8") as f:
    f.write(f"// 직캠 목록 (자동 갱신: {today}, 2일 주기)\n")
    f.write("window.UPDATED='" + today + "';\n")
    f.write("const SEED=" + json.dumps(out, ensure_ascii=False) + ";\n")
print(len(out), "videos")

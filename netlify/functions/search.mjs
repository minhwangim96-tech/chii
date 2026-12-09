// 사이트의 "최신 직캠 불러오기"·검색 버튼이 부르는 함수. API 키는 Netlify 환경변수(YT_API_KEY)에만 보관.
const isoSec = (s = "") => {
  const m = s.match(/P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/);
  if (!m) return null;
  const [d, h, mi, se] = m.slice(1).map(x => +(x || 0));
  return d * 86400 + h * 3600 + mi * 60 + se;
};
export default async (req) => {
  const KEY = process.env.YT_API_KEY || "";
  const u = new URL(req.url);
  const q = (u.searchParams.get("q") || "17Hz 이나츠 치이 직캠").slice(0, 100);
  const order = ["date", "relevance", "viewCount"].includes(u.searchParams.get("order")) ? u.searchParams.get("order") : "date";
  const j = await (await fetch("https://www.googleapis.com/youtube/v3/search?" + new URLSearchParams({
    part: "snippet", type: "video", maxResults: "50", order, q, key: KEY
  }))).json();
  if (j.error) return Response.json({ error: j.error.message }, { status: 500 });
  const items = j.items.map(i => ({
    id: i.id.videoId, title: i.snippet.title, desc: i.snippet.description || "",
    channel: i.snippet.channelTitle, date: i.snippet.publishedAt
  }));
  // 영상 길이 가져오기 (숏폼 분류용)
  if (items.length) {
    const v = await (await fetch("https://www.googleapis.com/youtube/v3/videos?" + new URLSearchParams({
      part: "contentDetails", id: items.map(x => x.id).join(","), key: KEY
    }))).json();
    const sec = Object.fromEntries((v.items || []).map(x => [x.id, isoSec(x.contentDetails.duration)]));
    items.forEach(x => { x.sec = sec[x.id] ?? null; });
  }
  // 같은 검색은 30분 동안 저장해 두고 재사용 (YouTube 무료 한도 보호)
  return Response.json({ items }, { headers: { "Netlify-CDN-Cache-Control": "public, s-maxage=1800" } });
};

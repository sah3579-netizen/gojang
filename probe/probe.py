"""세 번째로 재 보기: 구글 상태판의 제품 이름, 프레시데스크 RSS와 글라이드 피드의 모양만."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fetch_status as fs  # noqa: E402

out = {}
c = collections.defaultdict(list)
for i in json.loads(fs.read("https://www.google.com/appsstatus/dashboard/incidents.json")[1]):
    for p in i.get("affected_products") or []:
        c[p["title"]].append(i["begin"][:10])
out["google"] = {k: [len(v), max(v)] for k, v in c.items()}
out["freshdesk"] = fs.read("https://updates.freshdesk.com/rss/")[1][:3500]
out["glide"] = fs.read("https://status.glideapps.com/history.atom")[1][:3400]
out["syn"] = fs.read("https://status.synthesia.io/history.atom")[1][:1800]
(ROOT / "probe/third.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

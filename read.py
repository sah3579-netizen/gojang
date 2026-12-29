"""GenRank.com API v2에서 한 번 읽는다. 읽은 것은 pub.pem으로 잠가서 남긴다(답 원문을 공개 저장소에 풀어 두지 않는다)."""
import gzip, json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

BASE, KEY, LEFT = "https://www.genrank.com/api/v2", os.environ["GENRANK_API_KEY"], ["?"]


def get(path, **q):
    q.setdefault("language", "ko")
    u = BASE + path + "?" + urllib.parse.urlencode(q)
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"}), timeout=90) as r:
                LEFT[0] = r.headers.get("X-Quota-Remaining", "?")
                time.sleep(2.2)
                return json.load(r)
        except urllib.error.HTTPError as x:
            b = x.read()[:300]
            if b"QUOTA" in b:
                raise SystemExit("오늘 몫을 다 씀")
            print(path, x.code, "다시"); time.sleep(min(int(x.headers.get("Retry-After") or 15), 70))
        except (urllib.error.URLError, TimeoutError) as x:
            print(path, "연결", type(x).__name__); time.sleep(6 * (n + 1))
    print("못 받음", path); return None


while time.gmtime().tm_hour == 14 and time.gmtime().tm_min >= 40:      # KST 자정 바로 앞이면 몫이 새로 생길 때까지 기다린다
    time.sleep(3)
time.sleep(3)
ask = json.loads(pathlib.Path("ask.json").read_text(encoding="utf-8"))
out = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
for p in ask.get("get", []):
    out[p] = get(p.split("?")[0], **dict(urllib.parse.parse_qsl(p.partition("?")[2]))); print(p, "남은 몫", LEFT[0])
for k in ask.get("questions_of", []):
    L, n = [], 0
    while True:
        r = get(f"/categories/{k}/questions", limit=200, offset=n)
        if not r: break
        L += r["questions"]; n += 200
        if n >= r.get("total", 0) or not r["questions"]: break
    out["questions:" + k] = L; print(k, len(L), "남은 몫", LEFT[0])
S = ask.get("slugs", []); out["results"] = []
for i in range(0, len(S), 50):
    r = get("/questions/results", slugs=",".join(S[i:i + 50]))
    if r: out["results"] += r["results"]; out.setdefault("missing", []).extend(r.get("missing") or [])
    print("답", len(out["results"]), "남은 몫", LEFT[0])
pathlib.Path("out.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))

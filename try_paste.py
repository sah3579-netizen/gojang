"""붙여 넣기(static/paste.js)가 진짜 AI 답을 얼마나 제대로 읽는지 잰다. fetch_week.py가 새 주를 받을 때 함께 돈다.

GenRank.com은 답마다 어떤 이름을 추천했는지 적어 준다. 그 이름 가운데 우리가 세일을 아는 상표를 정답으로 놓고,
같은 답 원문을 붙여 넣었을 때 그 세일을 찾아내는지 센다. 물건마다 10위 안의 이름은 이름까지 같은지도 센다.
하나를 골라 답하는 것(static/see.js의 lead)은, 고른 것이 정말 그 답이 물은 물건인지 센다. 원문은 저장하지 않고 센 수만 data/paste.json에 남긴다.
"""
import datetime as dt
import json
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "paste.json"
JS = """const P=require(process.argv[1]),S=require(process.argv[2]);let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const [D,T]=JSON.parse(s);console.log(JSON.stringify(T.map(t=>{const F=P.find(t,D);return [F.map(o=>o.sale).filter(Boolean),F.filter(o=>o.hit).map(o=>o.hit.slug),(S.lead(F.map(o=>({...o,...(o.hit?{slug:o.hit.slug,item:o.hit.item,no:o.hit.no}:{})})),D)||{}).item||""]})))})"""


def save(got, week):
    node = shutil.which("node")
    if not node:
        return None
    import build
    site = build.Site(dt.date.fromisoformat(week), "https://example.org", "")
    text, want, slugs, asked = [], [], [], []
    known = {n["slug"] for i in site.items for n in i["names"]}
    for i in site.items:
        for a in (got.get(i["slug"]) or {}).get("responses") or []:
            if a.get("status") == "ok" and a.get("response_text"):
                text.append(a["response_text"])
                asked.append(i["id"])
                said = [x for x in a.get("entities") or [] if x.get("role", "answer") == "answer"]
                want.append({site.who(i, x["name"]) for x in said} - {""})
                slugs.append({x["slug"] for x in said} & known)
    run = subprocess.run([node, "-e", JS, str(ROOT / "static/paste.js"), str(ROOT / "static/see.js")], input=json.dumps([site.known(), text]), capture_output=True, text=True, check=True)
    got = json.loads(run.stdout)
    found, named = [set(x[0]) for x in got], [set(x[1]) for x in got]
    out = {"week": week, "answers": len(text), "want": sum(map(len, want)), "found": sum(len(w & f) for w, f in zip(want, found)), "extra": sum(len(f - w) for w, f in zip(want, found)), "all": sum(map(len, found)), "names": sum(map(len, slugs)), "named": sum(len(w & f) for w, f in zip(slugs, named)),
           "pick": sum(bool(x[2]) for x in got), "right": sum(bool(x[2]) and site.kin_of[x[2]] == site.kin_of[i] for x, i in zip(got, asked))}
    OUT.write_text(json.dumps(out) + "\n", encoding="utf-8")
    print("붙여 넣기 시험:", out)
    return out

"""한 번 돌리는 시험: 어떤 서비스가 고장 기록을 스스로 공개하는지, AI가 어떤 서비스를 부르는지 본다.
상태 페이지는 공개 주소만, 한 곳에 몇 번만 읽는다. GenRank.com은 공식 API로만 읽는다."""
import concurrent.futures as cf, datetime as dt, html, json, os, re, sys, time, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
NOW = dt.datetime.now(dt.timezone.utc); FROM = NOW - dt.timedelta(days=92)
UA = {"User-Agent": "gojang status reader (+https://github.com/sah3579-netizen/gojang)", "Accept": "application/json, text/html"}
SP = """openai status.openai.com|claude status.claude.com|perplexity status.perplexity.com|cursor status.cursor.com|github www.githubstatus.com|midjourney status.midjourney.com|elevenlabs status.elevenlabs.io|runway status.runwayml.com|zapier status.zapier.com|make status.make.com|n8n status.n8n.cloud|heygen status.heygen.com|fireflies status.fireflies.ai|otter status.otter.ai|descript status.descript.com|fathom status.fathom.video|canva www.canvastatus.com|canva2 status.canva.com|deepl www.deeplstatus.com|grammarly status.grammarly.com|lovable status.lovable.dev|replit status.replit.com|suno status.suno.com|xai status.x.ai|wrtn status.wrtn.ai|notion www.notion-status.com|notion2 status.notion.so|asana status.asana.com|clickup status.clickup.com|trello trello.status.atlassian.com|jira jira-software.status.atlassian.com|confluence confluence.status.atlassian.com|monday status.monday.com|dropbox status.dropbox.com|box status.box.com|todoist status.todoist.net|evernote status.evernote.com|obsidian status.obsidian.md|airtable status.airtable.com|miro status.miro.com|zoom www.zoomstatus.com|zoom2 status.zoom.us|webex status.webex.com|discord discordstatus.com|docusign status.docusign.com|modusign status.modusign.co.kr|jandi status.jandi.com|worksmobile status.worksmobile.com|flow status.flow.team|dooray status.dooray.com|channel status.channel.io|stibee status.stibee.com|tosspayments status.tosspayments.com|portone status.portone.io|imweb status.imweb.me|cafe24 status.cafe24.com|nhncloud status.nhncloud.com|figma status.figma.com|adobe status.adobe.com|framer www.framerstatus.com|miricanvas status.miricanvas.com|gitlab status.gitlab.com|vercel www.vercel-status.com|netlify www.netlifystatus.com|supabase status.supabase.com|datadog status.datadoghq.com|newrelic status.newrelic.com|bubble status.bubble.io|flutterflow status.flutterflow.io|cloudflare www.cloudflarestatus.com|digitalocean status.digitalocean.com|linode status.linode.com|hostinger statuspage.hostinger.com|shopify www.shopifystatus.com|wix status.wix.com|squarespace status.squarespace.com|hubspot status.hubspot.com|mailchimp status.mailchimp.com|zendesk status.zendesk.com|intercom www.intercomstatus.com|freshdesk status.freshdesk.com|freshworks status.freshworks.com|stripe www.stripestatus.com|paypal www.paypal-status.com|reddit www.redditstatus.com|twitch status.twitch.tv|spotify spotify.statuspage.io|duolingo duolingo.statuspage.io|epic status.epicgames.com|ticktick status.ticktick.com|calendly www.calendlystatus.com|loom loom.status.atlassian.com|coda status.coda.io|linear linearstatus.com|webflow status.webflow.com|typeform status.typeform.com|bitwarden status.bitwarden.com|onepassword status.1password.com|gorgias status.gorgias.com|crisp status.crisp.chat"""
T = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def get(u, t=20, cap=6_000_000):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
            return r.status, r.geturl(), r.read(cap).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, u, ""
    except Exception as e:
        return 0, u, "!" + type(e).__name__


def history(h):
    """Statuspage의 지난 석 달 쪽: 이름, 크기, 시각 글."""
    s, u, b = get(f"https://{h}/history")
    m = re.search(r'data-react-props="([^"]+)"[^>]*', b) if s == 200 else None
    out = []
    for m in re.finditer(r'data-react-props="([^"]+)"', b):
        try: d = json.loads(html.unescape(m.group(1)))
        except Exception: continue
        for mo in d.get("months") or []:
            for i in mo.get("incidents") or []:
                out.append([i.get("code"), i.get("impact"), (i.get("name") or "")[:110], re.sub(r"<[^>]+>", "", i.get("timestamp") or ""), mo.get("name"), mo.get("year")])
    return {"s": s, "n": len(out), "rows": out[:400]}


def look(x):
    k, h = x.split(); r = {"k": k, "h": h}
    try:
        s, u, b = get(f"https://{h}/robots.txt"); r["robots"] = [s, b[:500] if s == 200 and "<html" not in b[:300].lower() else ""]
        s, u, b = get(f"https://{h}/api/v2/incidents.json"); r["s"], r["url"] = s, u[:120]
        try: inc = json.loads(b)["incidents"]
        except Exception: inc = None
        if inc is None:
            s, u, b = get(f"https://{h}/"); low = b.lower(); t = re.search(r"<title[^>]*>(.*?)</title>", b, re.S)
            r["home"] = {"s": s, "url": u[:120], "err": b[:40] if b.startswith("!") else "", "title": html.unescape(t.group(1)).strip()[:80] if t else "", "kind": next((w for w in ("instatus", "betterstack", "betteruptime", "incident.io", "statuspage", "status.io", "cachet", "freshstatus", "hund.io", "uptimerobot", "pagerduty", "checkly", "openstatus") if w in low), "")}
            for p in ("/summary.json", "/v2/summary.json", "/api/v2/summary.json", "/index.json"):
                if s == 200:
                    s3, u3, b3 = get(f"https://{h}{p}", cap=4000)
                    if s3 == 200 and b3.lstrip().startswith("{"): r["home"][p] = b3[:300]
            return r
        st = [T(i.get("started_at") or i["created_at"]) for i in inc]
        r["n"] = len(inc); r["oldest"] = min(st).isoformat()[:16] if st else None
        r["rows"] = [[i["id"], a.isoformat()[:16], (T(i.get("resolved_at")).isoformat()[:16] if i.get("resolved_at") else None), i.get("impact"), i.get("status"), (i.get("name") or "")[:110], [c.get("name", "")[:40] for c in i.get("components") or []][:6], i.get("shortlink")] for i, a in zip(inc, st) if a >= FROM or not i.get("resolved_at") or T(i["resolved_at"]) >= FROM]
        if st and min(st) > FROM: r["history"] = history(h)
    except Exception as e:
        r["bad"] = f"{type(e).__name__}: {e}"[:200]
    return r


def special():
    o = {}
    s, u, b = get("https://slack-status.com/api/v2.0.0/history")
    try: o["slack"] = [[i.get("id"), i.get("date_created"), i.get("date_updated"), i.get("type"), i.get("status"), (i.get("title") or "")[:110], i.get("services"), i.get("url"), [(n.get("date_created"), (n.get("body") or "")[:160]) for n in (i.get("notes") or [])[:4]]] for i in json.loads(b)[:60]]
    except Exception as e: o["slack"] = [s, str(e)[:80], b[:200]]
    for k, u in (("google", "https://www.google.com/appsstatus/dashboard/incidents.json"), ("gcp", "https://status.cloud.google.com/incidents.json")):
        s, _, b = get(u)
        try: o[k] = [[i.get("id"), i.get("begin"), i.get("end"), i.get("severity"), i.get("status_impact"), (i.get("external_desc") or "")[:140], [p.get("title") for p in i.get("affected_products") or []][:8], i.get("uri")] for i in json.loads(b) if T(i.get("end") or NOW.isoformat()) >= FROM]
        except Exception as e: o[k] = [s, str(e)[:80], b[:200]]
    return o


def genrank():
    import genrank_api as api, fetch_week
    out = {"cats": [], "q": []}
    cats = api.get("/categories")["categories"]; parents = {c["parent_key"] for c in cats}
    out["cats"] = [[c["key"], c["name_ko"], c["questions"], [l["name"] for l in c.get("leaders") or []]] for c in cats if c["key"].startswith(("software", "services-hosting", "digital"))]
    want = re.compile(r"^(software-ai-\w+|software-productivity-\w+|software-creative-(graphics|uidesign)|software-development-(nocode|devops|monitoring)|software-support|services-hosting|software-social-\w+|software-marketing-\w+|software-ecommerce-(?!shopping|secondhand)\w+)$")
    t0 = time.time()
    for c in cats:
        if c["key"] in parents or not want.match(c["key"]) or not c["questions"]: continue
        for q in api.get(f"/categories/{c['key']}/questions", limit=30)["questions"]:
            if q.get("status") != "active" or time.time() - t0 > 660: continue
            try: r = fetch_week.count_question(api.question(q["slug"]))
            except Exception as e: out["q"].append([c["key"], q["slug"], str(e)[:80]]); continue
            r["names"] = [[n["slug"], n["name"], n["n"]] for n in sorted(r["names"], key=lambda n: -n["n"]) if n["n"] >= 2][:20]
            out["q"].append([c["key"], q["slug"], r])
    return out


def main():
    with cf.ThreadPoolExecutor(14) as ex:
        g = ex.submit(genrank); s = ex.submit(special); st = list(ex.map(look, SP.split("|")))
        for name, f in (("genrank", g), ("special", s)):
            try: v = f.result()
            except Exception as e: v = {"bad": f"{type(e).__name__}: {e}"[:300]}
            json.dump(v, open(os.path.join(ROOT, "probe", name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"at": NOW.isoformat()[:16], "status": st}, open(os.path.join(ROOT, "probe", "status.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()

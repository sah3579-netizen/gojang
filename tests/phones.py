"""휴대폰에서 어떻게 보이나. 만든 쪽(dist)을 진짜 크롬으로 열어 화면 너비 아홉 가지에서 재 본다.

    pip install playwright && playwright install chromium
    python3 build.py --origin http://localhost:8000 --base "" && python3 tests/phones.py

쪽마다 네 가지를 센다. 하나라도 걸리면 어디인지 적고 실패로 끝낸다. 결과는 data/phones.json에 남아 README와 견줄 수 있다.
  넘침   옆으로 밀리는 쪽이 있나
  단추   손가락으로 누르기에 작은 것(44px 미만)이 있나. 글 속의 링크는 줄 높이 36px
  글자   읽기 힘든 작은 글자(14px 미만)가 있나. 줄자 눈금과 달 이름은 13px까지
  대비   글자와 바탕의 밝기 차이가 4.5 대 1(큰 글자는 3 대 1)에 못 미치는 곳이 있나
첫 화면에서는 손가락으로 가격표를 당겨 실이 감기는지, 느린 인터넷과 끊긴 인터넷을 화면에 알리는지도 본다.
"""
import asyncio
import datetime as dt
import functools
import http.server
import json
import pathlib
import sys
import threading

ROOT = pathlib.Path(__file__).parent.parent
SIZES = {"작은 휴대폰": (320, 640), "갤럭시 Z폴드(접은 화면)": (344, 882), "갤럭시 S": (360, 780), "아이폰 SE": (375, 667), "아이폰 16": (393, 852), "갤럭시 울트라": (412, 915), "아이폰 16 프로 맥스": (440, 956), "태블릿": (768, 1024), "노트북": (1280, 800)}
PAGES = ["/", "/week/", "/said/", "/how/", "/b/", "/b/samsung/", "/b/roborock/", "/sale/", "/sale/samsung/", "/sale/babyfair/", "/month/2027-01/", "/month/2027-04/", "/c/digital/", "/c/food/", "/p/tv/", "/p/robot/", "/p/laptop/", "/404.html"]
LOOK = r"""() => {
  const out = { 넘침: [], 단추: [], 글자: [], 대비: [] }, d = document.documentElement, say = e => (e.textContent || e.id || e.tagName).trim().slice(0, 18);
  if (d.scrollWidth > d.clientWidth) out.넘침.push(d.scrollWidth - d.clientWidth);
  const rgb = s => { const m = s.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 } }, lum = c => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b) };
  const back = e => {
    const r = e.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2;      // 막대 위에 겹쳐 적은 글자는 그 막대와 견준다
    for (const i of e.parentElement.children) { const q = i.getBoundingClientRect(); if (i !== e && i.tagName === "I" && q.left <= x && x <= q.right && q.top <= y && y <= q.bottom) return rgb(getComputedStyle(i).backgroundColor) }
    for (; e; e = e.parentElement) { const s = getComputedStyle(e), c = rgb(s.backgroundColor); if (s.backgroundImage !== "none") return null; if (c.a > .99) return c } return { r: 255, g: 255, b: 255 } };
  for (const e of document.querySelectorAll("a,button,input,textarea")) {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e); if (!r.width || s.visibility === "hidden" || s.display === "inline" || e.closest(".cal,.by3,.rk.by") || e.className === "tl") continue;      // 줄 전체가 눌리는 목록은 뺀다
    if (r.width < 30 || r.height < (/\b(gr|gk)\b/.test(e.className) ? 24 : 44)) out.단추.push(`${say(e)} ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  for (const e of document.querySelectorAll("body *")) {
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || !e.offsetParent || e.closest("svg,script,style")) continue;
    const s = getComputedStyle(e), z = parseFloat(s.fontSize), b = back(e); if (z < (e.closest("#tape") ? 13 : 14)) out.글자.push(`${say(e)} ${z}`);
    if (!b || e.disabled || e.closest("[disabled]")) continue; const a = lum(rgb(s.color)), c = lum(b), k = (Math.max(a, c) + .05) / (Math.min(a, c) + .05), big = z >= 24 || z >= 18.6 && +s.fontWeight >= 700;
    if (k < (big ? 3 : 4.5)) out.대비.push(`${say(e)} ${k.toFixed(1)}`);
  }
  return out }"""


async def pull(ctx, page):
    """둘째 이름의 가격표를 손가락으로 왼쪽으로 당긴다. 가격표가 손가락을 따라오고, 날짜가 지나가고, 큰 답도 그날의 답이 되고, 놓으면 오늘로 풀리나"""
    spot = "[...document.querySelectorAll('#rows .tg')].map(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, e.textContent] })"
    a, cdp = await page.evaluate(spot), await ctx.new_cdp_session(page)
    n = max(range(len(a)), key=lambda i: a[i][0])      # 실이 가장 긴 것
    x, y = a[n][0] + 40, a[n][1] + 18
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, 21):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x - i * 5, "y": y}]})
        await page.wait_for_timeout(16)
    b, day, big = await page.evaluate(spot), await page.evaluate("document.getElementById('now').innerText"), await page.evaluate("document.querySelector('#tag .big').innerText")
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    await page.wait_for_timeout(2300)
    c, now = await page.evaluate(spot), await page.evaluate("document.querySelector('#tag .big').innerText")
    stop = max(a[n][0] - 100, await page.evaluate("document.getElementById('rows').getBoundingClientRect().x"))      # 실이 짧으면 이름에 닿아 멎는다
    return abs(stop - b[n][0]) < 24 and "일 뒤" in day and [v[2] for v in a] == [v[2] for v in c] and big != now


async def main():
    from playwright.async_api import async_playwright
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(ROOT / "dist")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base, sums, bad = f"http://127.0.0.1:{srv.server_port}", {}, []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        for name, (w, h) in SIZES.items():
            c = await b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 700, has_touch=w < 900, locale="ko-KR", timezone_id="Asia/Seoul")
            pg = await c.new_page()
            pg.on("pageerror", lambda x: bad.append(f"{name} 오류 {x}"))
            row = {"넘침": 0, "단추": 0, "글자": 0, "대비": 0}
            for u in PAGES:
                await pg.goto(base + u)
                await pg.wait_for_timeout(1500 if u == "/" else 80)
                for k, v in (await pg.evaluate(LOOK)).items():
                    row[k] += len(v)
                    bad += [f"{name} {u} {k}: {x}" for x in v[:3]]
                if u == "/" and w < 700:
                    row["실 감기"] = await pull(c, pg)
                    if not row["실 감기"]:
                        bad.append(f"{name} 실이 손가락을 안 따라온다")
            sums[name] = {"너비": w, **row}
            await c.close()
        # 느린 인터넷: 이름표가 늦게 오면 기다리는 중이라고 적는다. 아예 안 오면 못 받았다고 적고 다시 하기 단추를 준다
        c = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg, say = await c.new_page(), "document.getElementById('oops').hidden ? '' : document.getElementById('oops').innerText"
        paste = "t => { const a = document.getElementById('ans'); document.getElementById('type').click(); a.value = t; a.dispatchEvent(new Event('input')) }"
        slow = asyncio.Event()

        async def late(route):
            await slow.wait()
            await route.continue_()
        await c.route("**/names*.js*", late)
        await pg.goto(base + "/", wait_until="commit")
        await pg.wait_for_timeout(900)
        await pg.evaluate(paste, "1. 갤럭시 버즈4 프로\n2. 에어팟 프로 3")
        await pg.wait_for_timeout(1700)
        nets = {"느릴 때": "인터넷이 느린 것 같아요" in await pg.evaluate(say)}
        slow.set()
        await pg.wait_for_timeout(1200)
        nets["느려도 끝내 나오나"] = await pg.evaluate("document.querySelectorAll('#rows li').length") == 2
        await c.unroute("**/names*.js*")
        await c.route("**/names*.js*", lambda r: r.abort())
        await pg.goto(base + "/")
        await pg.evaluate(paste, "1. 갤럭시 버즈4 프로\n2. 에어팟 프로 3")
        await pg.wait_for_timeout(900)
        nets["못 받았을 때"] = "못 받았어요" in await pg.evaluate(say) and "다시 하기" in await pg.evaluate(say)
        await c.unroute("**/names*.js*")
        await pg.goto(base + "/")
        await pg.evaluate(paste, "오늘 점심 뭐 먹지")
        await pg.wait_for_timeout(1200)
        nets["아는 이름이 없을 때"] = "못 찾았어요" in await pg.evaluate(say)
        await pg.goto(base + "/")
        await pg.wait_for_timeout(900)
        await pg.evaluate("Storage.prototype.setItem = () => { throw new Error('막힘') }; document.getElementById('hang').click()")
        nets["저장을 막아 뒀을 때"] = "저장을 막아" in await pg.evaluate("document.getElementById('hang').innerText")
        await c.set_offline(True)
        await pg.wait_for_timeout(200)
        nets["끊겼을 때"] = "인터넷이 끊겼어요" in await pg.evaluate("document.getElementById('band').innerText")
        bad += [f"안 될 때: {k}" for k, v in nets.items() if not v]
        await c.close()
        # 실에 매단 것답게: 화면을 넘기면 흔들리다 멎고, 기울이면 기운 쪽으로 기운다
        c = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg, sway = await c.new_page(), "Math.abs(+document.getElementById('shelf').style.getPropertyValue('--sway'))"
        tilt = "x => dispatchEvent(new DeviceMotionEvent('devicemotion', { accelerationIncludingGravity: { x, y: 8, z: 1 } }))"
        await pg.goto(base + "/")
        await pg.wait_for_timeout(1000)
        await pg.evaluate("scrollBy(0, 300)")
        await pg.wait_for_timeout(200)
        a = [await pg.evaluate(sway)]
        await pg.wait_for_timeout(3600)
        a.append(await pg.evaluate(sway))
        await pg.evaluate(tilt, 5)
        await pg.wait_for_timeout(1800)
        a.append(await pg.evaluate(sway))
        back = {"넘기면 흔들리다 멎나": a[0] > .5 and a[1] == 0, "기울이면 기우나": a[2] > 5}
        # 붙여 넣은 답에서 가격표를 당기는 동안에도 큰 답은 사라지지 않고 하루씩 줄어든다
        await pg.evaluate(paste, "1. 갤럭시 워치9")
        await pg.wait_for_timeout(2600)
        await pg.evaluate("document.getElementById('box').scrollIntoView({ block: 'start', behavior: 'instant' })")
        await pg.wait_for_timeout(300)
        x, y = await pg.evaluate("(() => { const r = document.querySelector('#rows .tg').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] })()")
        cd, big = await c.new_cdp_session(pg), []
        await cd.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        for k in range(1, 40):
            await cd.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x - k * 3, "y": y}]})
            await pg.wait_for_timeout(16)
            big.append(await pg.evaluate("(() => { const b = document.querySelector('#tag .big'); return [+getComputedStyle(b).opacity, b.innerText.split('\\n')[0]] })()"))
        await cd.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        back["당기는 동안 큰 답이 보이나"] = min(o for o, _ in big) > .9 and len({t for _, t in big}) > 1
        # 못 참겠어요: 가위를 누르면 가격표가 다 떨어지고 답이 바뀐다. 다시 묶으면 처음 답으로 돌아온다
        await pg.goto(base + "/?snip")
        await pg.evaluate(paste, "TV 추천해 줘\n1. 삼성 QLED 75Q7F\n2. TCL C755")
        await pg.wait_for_timeout(2400)
        tags = "[...document.querySelectorAll('#rows .hg')].filter(h => h.querySelector('.st') && !h.querySelector('.tg.on')).every(h => getComputedStyle(h.querySelector('.tg')).visibility === 'hidden')"
        say = [await pg.evaluate("document.querySelector('#tag .big').innerText")]
        if await pg.evaluate("!document.getElementById('cut').hidden"):
            await pg.evaluate("document.getElementById('cut').click()")
            await pg.wait_for_timeout(2600)
            say.append(await pg.evaluate("document.querySelector('#tag .big').innerText"))
            back["실을 끊으면 가격표가 떨어지나"] = await pg.evaluate(tags) and say[1] != say[0] and await pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
            await pg.evaluate("document.getElementById('tie').click()")
            await pg.wait_for_timeout(1500)
            back["다시 묶으면 돌아오나"] = not await pg.evaluate(tags) and await pg.evaluate("document.querySelector('#tag .big').innerText") == say[0]
        # 다시 올 때: 12월 23일에 걸어 둔 물건은 27일에 실이 나흘 짧아져 있고, 세일이 시작한 1월 1일에는 "9일 참기 성공"
        await c.close()
        c = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg = await c.new_page()
        await pg.clock.install(time=dt.datetime(2026, 12, 23, 0, tzinfo=dt.timezone.utc))
        see, hung = [], []
        for n, day in enumerate((dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc))):
            await pg.clock.set_system_time(day)
            await pg.goto(f"{base}/?{n}")
            await pg.clock.run_for(2500)
            if not n:
                await pg.evaluate(paste, "1. 갤럭시 워치9")
                await pg.clock.run_for(1200)
                await pg.wait_for_timeout(500)
                await pg.clock.run_for(1200)
                await pg.evaluate("document.getElementById('hang').click()")
            see.append(await pg.evaluate("document.getElementById('bar').innerText + ' ' + document.querySelector('#tag .big').innerText"))
            hung.append(await pg.evaluate("document.getElementById('hookt').innerText + ' ' + document.getElementById('hung').innerText"))
        back["다시 열면 짧아져 있나"], back["참은 날을 세나"] = "4일 짧아졌어요" in see[1], see[2].count("참기 성공") == 2 and see[2].count("9일") == 2
        back["걸이에 남아 있나"] = all("내 걸이에 1가지" in x and "갤럭시 워치9" in x for x in hung) and "4일 짧아졌어요" in hung[1] and "9일 참기 성공" in hung[2]
        bad += [f"다시 올 때: {k} {see} {hung}" for k, v in back.items() if not v]
        await b.close()
    (ROOT / "data/phones.json").write_text(json.dumps({"pages": len(PAGES), "sizes": sums, "net": nets, "back": back}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"화면 {len(SIZES)}가지 × 쪽 {len(PAGES)}가지 = {len(SIZES) * len(PAGES)}장면. 걸린 곳 {len(bad)}")
    print("\n".join(bad[:40]))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

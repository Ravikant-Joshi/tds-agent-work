"""Practice GA page with one saved old answer and one new question, for testing general.py."""
import asyncio, csv, io, json, random, re
from urllib.parse import urlsplit

rows = [(i, random.choice(["north", "south", "east"]), random.choice(["paid", "refunded"]), random.randint(100, 9999)) for i in range(1, 400)]
TOTAL = sum(r[3] for r in rows if r[1] == "south" and r[2] == "paid")
SAVES = [{"q-old-server": "old-answer"}]
PAGE = """<!DOCTYPE html><body><p>You are logged in as test</p>
<div><button class="load-answers" data-index="0">Reload</button> Score: 1 / 2, saved today (latest, this counts)</div>
<button class="save-action" type="button">Save</button><div id="submission-status"></div><form id="exam-form"><div id="questions">
<details id="hq-old-server" data-question="q-old-server"><summary>Old</summary><input type="hidden" name="q-old-server"></details>
<details id="hq-mystery-server" data-question="q-mystery-server"><summary>Regional takings (1 mark)</summary><div class="card-body">
<p>Download <a href="/data.csv?email=test%40example.com&quizSign=abc">the sales file</a>. What is the total amount of all <b>paid</b> sales in the <b>south</b> region? Enter a whole number.</p>
<input type="text" name="q-mystery-server"><div class="valid-feedback">Correct!</div><div class="invalid-feedback">Incorrect. Try again.</div></div>
<div class="card-footer"><button type="button" class="check-answer" data-question="q-mystery-server">Check</button></div></details></div></form>
<script>const f=document.getElementById('exam-form'),S=document.getElementById('submission-status'),vals=()=>Object.fromEntries(new FormData(f));
document.querySelector('.load-answers').onclick=()=>{f.elements['q-old-server'].value='old-answer'};
document.querySelector('.check-answer').onclick=async()=>{const r=await(await fetch('/check',{method:'POST',body:JSON.stringify(vals())})).json();
document.getElementById('hq-mystery-server').classList.toggle('solved',r.ok)};
document.querySelector('.save-action').onclick=async()=>{const r=await(await fetch('/save',{method:'POST',body:JSON.stringify(vals())})).json();S.textContent='Saved: '+r.total+' / 2'};</script>"""


async def handle(rd, wr):
    try:
        head = (await rd.readuntil(b"\r\n\r\n")).decode(); path = urlsplit(head.split(" ")[1]).path; ct = "text/html"
        n = re.search(r"content-length: (\d+)", head, re.I); body = (await rd.readexactly(int(n[1]))).decode() if n else ""
        if path == "/data.csv":
            o = io.StringIO(); w = csv.writer(o); w.writerow(["id", "region", "status", "amount"]); w.writerows(rows); out, ct = o.getvalue(), "text/csv"
        elif path in ("/check", "/save"):
            v = json.loads(body); ok = v.get("q-mystery-server", "").strip() == str(TOTAL); ct = "application/json"
            if path == "/save":
                SAVES.append(v)
            out = json.dumps({"ok": ok, "total": int(ok) + (v.get("q-old-server") == "old-answer")})
        else:
            out = PAGE
        b = out.encode()
        wr.write(f"HTTP/1.1 200 OK\r\nContent-Type: {ct}; charset=utf-8\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n".encode() + b); await wr.drain()
    finally:
        wr.close()


async def start():
    start.s = await asyncio.start_server(handle, "127.0.0.1", 0)
    return f"http://127.0.0.1:{start.s.sockets[0].getsockname()[1]}"

"""Practice copy of the GA6 question, for test mode. The canvas chart shows exact values only in hover tooltips."""
import asyncio, json, random, re
from urllib.parse import urlsplit
import httpx

QID = "q-night-chart-server"
TRUTH = {f"D{i:02d}": random.randint(10000, 99999) for i in range(1, 25)}
AID = f"TEST-{random.randint(1000, 9999)}"
GA = f"""<!DOCTYPE html><body><p>You are logged in as test</p><details id="h{QID}"><summary>The chart without a CSV</summary>
<p role="status" id="{QID}-status">Open now. Deadline: test. Best score: 0</p>
<a href="/questionData?email=test%40example.com&quizSign=mocksign123&questionId={QID}">Open your chart</a>
<input type="url" id="{QID}"><button type="button" onclick="go()">Submit and grade</button><p role="status" id="{QID}-feedback"></p></details>
<script>async function go(){{const r=await fetch('/night-chart-submit',{{method:'POST',body:JSON.stringify({{url:document.getElementById('{QID}').value}})}});
const i=await r.json();document.getElementById('{QID}-feedback').textContent=i.error||(i.correct+'/'+i.total+' exact values. Best mark: '+i.score+'. Saved automatically.')}}</script>"""


def chart():
    enc = [v ^ 0x2A5F for v in TRUTH.values()]
    return f"""<!DOCTYPE html><body><h1>Daily revenue</h1><p>Assignment {AID}</p><canvas id="c" width="1000" height="400"></canvas><div id="tip"></div>
<script>(()=>{{const e={json.dumps(enc)},v=e.map(x=>x^0x2A5F),c=document.getElementById('c'),g=c.getContext('2d'),w=1000/v.length;
v.forEach((y,i)=>{{g.fillStyle='#47a';g.fillRect(i*w+4,380-y/280,w-8,y/280);g.fillStyle='#000';g.fillText('D'+String(i+1).padStart(2,'0'),i*w+8,395)}});
c.onmousemove=m=>{{const i=Math.floor(m.offsetX/w);if(v[i])document.getElementById('tip').textContent='D'+String(i+1).padStart(2,'0')+': $'+v[i].toLocaleString('en-US')}}}})()</script>"""


async def grade(url):
    m = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/blob/([0-9a-f]{40})/report\.json", url)
    if not m:
        return {"error": "Not a commit permalink"}
    async with httpx.AsyncClient(timeout=20) as h:
        got = {f: await h.get(f"https://raw.githubusercontent.com/{m[1]}/{m[2]}/{f}") for f in ("report.json", "README.md", "extract.txt")}
    if any(r.status_code != 200 for r in got.values()):
        return {"error": "Files missing at that commit"}
    rep = got["report.json"].json()
    ok = sum(rep["values"].get(k) == v for k, v in TRUTH.items())
    return {"correct": ok, "total": len(TRUTH), "score": int(ok == len(TRUTH) == len(rep["values"]) and rep["assignment"] == AID)}


async def handle(rd, wr):
    try:
        head = (await rd.readuntil(b"\r\n\r\n")).decode()
        path = urlsplit(head.split(" ")[1]).path
        ct = "text/html"
        if path == "/night-chart-submit":
            n = int(re.search(r"content-length: (\d+)", head, re.I)[1])
            body, ct = json.dumps(await grade(json.loads(await rd.readexactly(n))["url"])), "application/json"
        else:
            body = chart() if path == "/questionData" else GA
        b = body.encode()
        wr.write(f"HTTP/1.1 200 OK\r\nContent-Type: {ct}; charset=utf-8\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n".encode() + b)
        await wr.drain()
    finally:
        wr.close()


async def start():
    s = await asyncio.start_server(handle, "127.0.0.1", 0)
    start.server = s
    return f"http://127.0.0.1:{s.sockets[0].getsockname()[1]}"

# -*- coding: utf-8 -*-
"""로컬 진행 화면(127.0.0.1 HTTP) — 콘솔 없이 브라우저로 진행 상황과 결과를 보여준다.

같은 서버가 관심종목(즐겨찾기) 저장·현재가 조회도 맡는다.
관심종목은 프로그램 폴더의 `watchlist.json` 에 저장되고, 시세는 화면이 열려 있는 동안만
(감시 시작을 누른 동안만) 관심종목 수만큼 조회한다. 프로그램을 끄면 감시도 멈춘다.
"""
import json
import mimetypes
import os
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import quotes as quotemod
from .em import Client
from .fx import fetch_rates

PROGRESS_HTML = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#fff;--section:#F5F5F7;--card:#fff;--text:#1D1D1F;--muted:#6E6E73;--line:#E5E5EA;
 --accent:#0071E3;--danger:#B3261E;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#000;--section:#1C1C1E;
 --card:#1C1C1E;--text:#F5F5F7;--muted:#A1A1A6;--line:#2C2C2E;--accent:#0A84FF;--danger:#FF6961;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#000;--section:#1C1C1E;--card:#1C1C1E;--text:#F5F5F7;
 --muted:#A1A1A6;--line:#2C2C2E;--accent:#0A84FF;--danger:#FF6961;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:var(--bg);color:var(--text);
 font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Pretendard","Malgun Gothic",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.box{width:min(560px,90vw);text-align:left;position:relative}
.theme{position:fixed;top:18px;right:18px;display:inline-flex;align-items:center;gap:7px;
 padding:8px 14px;border-radius:980px;border:1px solid var(--line);background:var(--card);
 color:var(--text);font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}
.theme:hover{border-color:var(--muted)}
.theme .ico{display:inline-flex;align-items:center}
.eyebrow{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600;margin-bottom:14px}
h1{font-size:34px;letter-spacing:-.02em;margin:0 0 10px;font-weight:700}
.sub{color:var(--muted);font-size:14px;margin:0 0 28px}
.bar{height:6px;border-radius:99px;background:var(--section);overflow:hidden;margin-bottom:14px}
.bar>i{display:block;height:100%;width:0%;background:var(--accent);border-radius:99px;transition:width .5s ease}
.stage{font-size:14px;margin:0 0 6px}
.detail{font-size:13px;color:var(--muted);margin:0;min-height:20px}
.foot{margin-top:36px;font-size:12px;color:var(--muted);line-height:1.7}
.err{color:#B3261E}
:root[data-theme="dark"] .err{color:#FF6961}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .err{color:#FF6961}}
</style>
<script>
(function(){try{var t=localStorage.getItem('cns-theme');
  if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}}catch(e){}})();
</script></head>
<body>
<button type="button" class="theme" id="themeBtn" aria-pressed="false">
  <span class="ico" id="themeIco"></span><span id="themeTxt">라이트</span>
</button>
<div class="box">
<div class="eyebrow">Monthly Screen · A-Shares &amp; Hong Kong</div>
<h1>__TITLE__</h1>
<p class="sub">최신 데이터를 받아 조건에 맞는 종목을 추리는 중입니다.</p>
<div class="bar"><i id="bar"></i></div>
<p class="stage" id="stage">준비 중…</p>
<p class="detail" id="detail"></p>
<p class="foot" id="foot">이 창은 잠시 후 결과 보고서로 자동 전환됩니다.</p>
</div>
<script>
const bar=document.getElementById('bar'),stage=document.getElementById('stage'),
      detail=document.getElementById('detail'),foot=document.getElementById('foot');
(function(){
  var root=document.documentElement,btn=document.getElementById('themeBtn'),
      txt=document.getElementById('themeTxt'),ico=document.getElementById('themeIco');
  var SUN='<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.2 5.2l1.9 1.9M16.9 16.9l1.9 1.9M18.8 5.2l-1.9 1.9M7.1 16.9l-1.9 1.9"/></svg>';
  var MOON='<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M21 12.8A8.6 8.6 0 1 1 11.2 3a6.8 6.8 0 0 0 9.8 9.8z"/></svg>';
  function systemDark(){return window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches;}
  function effective(){return root.getAttribute('data-theme')||(systemDark()?'dark':'light');}
  function paint(){var d=effective()==='dark';btn.setAttribute('aria-pressed',d?'true':'false');
    txt.textContent=d?'다크':'라이트';ico.innerHTML=d?MOON:SUN;}
  btn.addEventListener('click',function(){var n=effective()==='dark'?'light':'dark';
    root.setAttribute('data-theme',n);try{localStorage.setItem('cns-theme',n);}catch(e){}paint();});
  paint();
})();
async function tick(){
  try{
    const r=await fetch('/status',{cache:'no-store'});
    const s=await r.json();
    bar.style.width=(s.pct||0)+'%';
    stage.textContent=s.stage||'';
    detail.textContent=s.detail||'';
    if(s.done){foot.textContent='보고서를 여는 중…'; location.replace('/report'); return;}
    if(s.error){stage.classList.add('err');stage.textContent='실행 중 문제가 발생했습니다.';
      detail.textContent=s.error; foot.textContent='아래 안내를 확인하거나 같은 폴더의 run.log를 보세요.'; return;}
  }catch(e){}
  setTimeout(tick,900);
}
tick();
</script></body></html>
"""


HEARTBEAT = """<script>
setInterval(function(){ fetch('/status',{cache:'no-store'}).catch(function(){}); }, 15000);
</script>"""


class WatchStore(object):
    """관심종목 목록 — 프로그램 폴더의 watchlist.json 에 저장(재시작 후에도 유지)."""

    MAX_ITEMS = 200

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.data = self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        items = []
        seen = set()
        for it in data.get("items") or []:
            if not isinstance(it, dict):
                continue
            market = "HK" if str(it.get("market")).upper() == "HK" else "A"
            code = str(it.get("code") or "").strip()
            if not code or (market, code) in seen:
                continue
            seen.add((market, code))
            items.append({"market": market, "code": code,
                          "name": str(it.get("name") or ""),
                          "name_ko": str(it.get("name_ko") or "")})
        try:
            interval = int(data.get("interval") or 300)
        except (TypeError, ValueError):
            interval = 300
        if interval not in (60, 120, 300, 600):
            interval = 300
        return {"items": items, "interval": interval}

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = str(self.path) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            pass

    def as_dict(self):
        with self.lock:
            return {"items": list(self.data["items"]), "interval": self.data["interval"],
                    "count": len(self.data["items"])}

    def add(self, market, code, name="", name_ko=""):
        market = "HK" if str(market).upper() == "HK" else "A"
        code = str(code or "").strip()
        if not code:
            return False, "종목코드가 없습니다"
        with self.lock:
            for it in self.data["items"]:
                if it["market"] == market and it["code"] == code:
                    return True, "이미 담겨 있습니다"
            if len(self.data["items"]) >= self.MAX_ITEMS:
                return False, "관심종목은 %d개까지 담을 수 있습니다" % self.MAX_ITEMS
            self.data["items"].append({"market": market, "code": code,
                                       "name": name, "name_ko": name_ko})
            self._save()
        return True, "담았습니다"

    def remove(self, market, code):
        market = "HK" if str(market).upper() == "HK" else "A"
        code = str(code or "").strip()
        with self.lock:
            before = len(self.data["items"])
            self.data["items"] = [it for it in self.data["items"]
                                  if not (it["market"] == market and it["code"] == code)]
            self._save()
            return before != len(self.data["items"])

    def set_interval(self, seconds):
        try:
            seconds = int(seconds)
        except (TypeError, ValueError):
            return False
        if seconds not in (60, 120, 300, 600):
            return False
        with self.lock:
            self.data["interval"] = seconds
            self._save()
        return True


class _State(object):
    def __init__(self):
        self.lock = threading.Lock()
        self.stage = "시작 중"
        self.detail = ""
        self.pct = 0
        self.done = False
        self.error = None
        self.report_dir = None
        self.report_name = "index.html"
        self.last_hit = time.time()
        self.quit = False

    def as_dict(self):
        with self.lock:
            return {"stage": self.stage, "detail": self.detail, "pct": self.pct,
                    "done": self.done, "error": self.error}


class _Handler(BaseHTTPRequestHandler):
    server_version = "CnScreen/1.1"

    def log_message(self, fmt, *args):  # 콘솔 조용히
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _json(self, code, payload):
        self._send(code, json.dumps(payload, ensure_ascii=False),
                   "application/json; charset=utf-8")

    # ------------------------------------------------------------ 관심종목 API
    def _watchlist(self):
        server = self.server
        data = server.watch.as_dict()
        # 환율은 시세 응답(/api/quotes)에서 준다 — 목록 조회는 빠르게 유지(경쟁 조건 방지)
        self._json(200, {"ok": True, "items": data["items"], "interval": data["interval"],
                         "count": data["count"], "max": server.watch.MAX_ITEMS,
                         "server_time": _now()})

    def _quotes(self, query):
        server = self.server
        raw = (query.get("items") or [""])[0]
        keys = []
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            market, _, code = part.partition(":")
            market = "HK" if market.upper() == "HK" else "A"
            if code:
                keys.append({"market": market, "code": code})
        if not keys:
            self._json(400, {"ok": False, "error": "감시할 종목이 없습니다"})
            return
        try:
            data, quote_stamp = quotemod.fetch(server.quote_client, keys)
            ok = True
            error = None
        except Exception as exc:  # noqa: BLE001
            data, quote_stamp, ok, error = {}, None, False, str(exc)
        out = []
        if ok:
            names = {it["market"] + ":" + it["code"]: it for it in server.watch.as_dict()["items"]}
            for it in keys:
                key = (it["market"], it["code"])
                q = data.get(key)
                if not q:
                    continue
                saved = names.get(it["market"] + ":" + it["code"]) or {}
                q["name"] = q.get("name") or saved.get("name") or ""
                out.append(q)
        self._json(200 if ok else 200, {
            "ok": ok, "error": error, "quotes": out,
            "fetched_at": _now(), "quote_time": quote_stamp,
            "fx": server.fx_snapshot(), "count": len(out), "requested": len(keys),
        })

    def _watch_post(self):
        server = self.server
        try:
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except Exception:
            self._json(400, {"ok": False, "error": "요청 형식 오류"})
            return
        action = str(payload.get("action") or "")
        if action == "add":
            ok, message = server.watch.add(payload.get("market"), payload.get("code"),
                                           payload.get("name") or "", payload.get("name_ko") or "")
        elif action == "remove":
            ok = server.watch.remove(payload.get("market"), payload.get("code"))
            message = "뺐습니다" if ok else "목록에 없습니다"
        elif action == "interval":
            ok = server.watch.set_interval(payload.get("interval"))
            message = "간격을 바꿨습니다" if ok else "간격은 60·120·300·600초만 됩니다"
        else:
            ok, message = False, "알 수 없는 요청"
        data = server.watch.as_dict()
        self._json(200, {"ok": ok, "message": message, "items": data["items"],
                         "interval": data["interval"], "count": data["count"]})

    # -------------------------------------------------------------------- GET
    def do_GET(self):  # noqa: N802
        state = self.server.state
        state.last_hit = time.time()
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        if path == "/status":
            self._json(200, state.as_dict())
            return
        if path == "/api/watchlist":
            self._watchlist()
            return
        if path == "/api/quotes":
            self._quotes(query)
            return
        if path in ("/", "/index.html"):
            self._send(200, PROGRESS_HTML.replace("__TITLE__", self.server.title))
            return
        if path == "/report":
            report = Path(state.report_dir or ".") / state.report_name
            if not report.exists():
                self._send(404, "보고서 파일을 찾을 수 없습니다.")
                return
            html = report.read_text(encoding="utf-8")
            html = html.replace('href="', 'href="/files/')
            # 보고서 탭이 열려 있는 동안만 프로그램이 살아 있도록 heartbeat를 넣는다
            if "</body>" in html:
                html = html.replace("</body>", HEARTBEAT + "</body>")
            self._send(200, html)
            return
        if path.startswith("/files/"):
            name = urllib.parse.unquote(path[len("/files/"):])
            base = Path(state.report_dir or ".").resolve()
            target = (base / name).resolve()
            if base not in target.parents and target != base:
                self._send(403, "접근할 수 없습니다.")
                return
            if not target.exists():
                self._send(404, "파일을 찾을 수 없습니다.")
                return
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self._send(200, target.read_bytes(), ctype,
                       {"Content-Disposition": "attachment; filename*=UTF-8''%s"
                        % urllib.parse.quote(target.name)})
            return
        if path == "/quit":
            state.quit = True
            self._send(200, "<meta charset='utf-8'>프로그램을 종료했습니다. 창을 닫아 주세요.")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self._send(404, "not found")

    def do_POST(self):  # noqa: N802
        self.server.state.last_hit = time.time()
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/watchlist":
            self._watch_post()
            return
        self._json(404, {"ok": False, "error": "not found"})


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


class ProgressServer(object):
    PREFERRED_PORTS = (8723, 8724, 8725, 8726, 8727)

    def __init__(self, title="중국 주식 월간 스크리닝", watch_path=None, quote_client=None):
        self.state = _State()
        watch_path = watch_path or (Path(__file__).resolve().parent.parent / "watchlist.json")
        self.watch = WatchStore(watch_path)
        self.quote_client = quote_client or Client(timeout=20, retries=2, workers=2)
        self._fx = None
        self._fx_at = 0.0
        self.httpd = self._bind()
        self.httpd.state = self.state
        self.httpd.title = title
        self.httpd.watch = self.watch
        self.httpd.quote_client = self.quote_client
        self.httpd.fx_snapshot = self.fx_snapshot
        self.port = self.httpd.server_address[1]
        self._thread = None
        # 첫 감시 요청이 환율 조회로 기다리지 않도록 미리 받아 둔다(실패해도 무시)
        threading.Thread(target=self.fx_snapshot, daemon=True).start()

    def _bind(self):
        # 포트를 고정하면 브라우저가 같은 주소를 기억해 다크 모드 설정도 이어진다
        for port in self.PREFERRED_PORTS:
            try:
                return ThreadingHTTPServer(("127.0.0.1", port), _Handler)
            except OSError:
                continue
        return ThreadingHTTPServer(("127.0.0.1", 0), _Handler)

    def fx_snapshot(self):
        """원화 환산용 환율(30분 캐시). 실패해도 감시는 계속한다."""
        if self._fx and (time.time() - self._fx_at) < 1800:
            return self._fx
        try:
            rates = fetch_rates(client=self.quote_client)
            self._fx = {cur: (rates.get(cur) or {}).get("krw_per_unit") for cur in ("CNY", "HKD")}
            self._fx["date"] = ((rates.get("CNY") or {}).get("date") or "")
            self._fx["source"] = ((rates.get("CNY") or {}).get("source") or "")
        except Exception:
            if not self._fx:
                self._fx = {"CNY": None, "HKD": None, "date": "", "source": ""}
        self._fx_at = time.time()
        return self._fx

    @property
    def url(self):
        return "http://127.0.0.1:%d/" % self.port

    def start(self):
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def update(self, stage=None, detail=None, pct=None):
        with self.state.lock:
            if stage is not None:
                self.state.stage = stage
            if detail is not None:
                self.state.detail = detail
            if pct is not None:
                self.state.pct = max(0, min(100, pct))

    def finish(self, report_dir, report_name="index.html"):
        with self.state.lock:
            self.state.report_dir = str(report_dir)
            self.state.report_name = report_name
            self.state.stage = "완료"
            self.state.detail = "결과 보고서를 열었습니다."
            self.state.pct = 100
            self.state.done = True

    def error(self, message):
        with self.state.lock:
            self.state.error = message
            self.state.stage = "실패"

    def wait(self, idle_seconds=180, max_seconds=3600):
        """보고서를 다 본 뒤(요청이 끊긴 뒤) 스스로 종료한다."""
        started = time.time()
        while True:
            time.sleep(2)
            if self.state.quit:
                break
            idle = time.time() - self.state.last_hit
            if self.state.done and idle > idle_seconds:
                break
            if time.time() - started > max_seconds:
                break
        self.stop()

    def stop(self):
        try:
            self.httpd.shutdown()
        except Exception:
            pass

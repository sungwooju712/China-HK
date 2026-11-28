"""HTTP 유틸리티 — 표준 라이브러리(urllib)만 사용한다.

- 재시도 + 지수 백오프
- 응답 JSON 파싱(UTF-8)
- 선택적 디스크 캐시(같은 날 재실행 시 API 호출 절약)
"""
import hashlib
import gzip
import json
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


class FetchError(RuntimeError):
    pass


def _build_url(url, params):
    if not params:
        return url
    clean = {k: v for k, v in params.items() if v is not None}
    query = urllib.parse.urlencode(clean)
    return url + ("&" if "?" in url else "?") + query


def http_json(url, params=None, timeout=45, retries=3, cache_dir=None,
              cache_ttl=6 * 3600, log=None, headers=None):
    full = _build_url(url, params)
    cache_path = None
    if cache_dir:
        key = hashlib.sha1(full.encode("utf-8")).hexdigest()
        cache_path = os.path.join(str(cache_dir), key + ".json")
        if os.path.exists(cache_path) and time.time() - os.path.getmtime(cache_path) < cache_ttl:
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,ko;q=0.8,en;q=0.7",
    }
    if headers:
        req_headers.update(headers)

    last_err = None
    for attempt in range(max(1, retries)):
        try:
            req = urllib.request.Request(full, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            data = json.loads(raw.decode("utf-8", errors="replace"))
            if cache_path:
                try:
                    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                    tmp = cache_path + ".%d.tmp" % os.getpid()
                    with open(tmp, "w", encoding="utf-8") as f:
                        json.dump(data, f)
                    os.replace(tmp, cache_path)
                except Exception:
                    pass
            return data
        except Exception as exc:  # noqa: BLE001 - 어떤 네트워크 오류든 재시도
            last_err = exc
            if log:
                log("  · 요청 재시도 %d/%d (%s)" % (attempt + 1, retries, _host(url)))
            time.sleep(1.0 * (attempt + 1) + random.random() * 0.5)

    raise FetchError("%s 요청 실패: %s" % (_host(url), last_err))


def _host(url):
    try:
        return urllib.parse.urlparse(url).netloc
    except Exception:
        return url

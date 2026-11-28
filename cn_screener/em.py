"""동방재산(eastmoney) 공개 API 호출 도구.

검증된 경로(2026-11-28 실행 확인):
- 시세/시가총액 목록 : push2.eastmoney.com/api/qt/clist/get  (이 환경에서는 push2delay로 302)
- A주 재무제표        : datacenter-web.eastmoney.com/api/data/v1/get  (RPT_DMSK_FN_*)
- A주 배당            : 같은 곳, RPT_SHAREBONUS_DET
- 홍콩 재무/지표      : datacenter.eastmoney.com/securities/api/data/v1/get  (RPT_HKF10_*)
- 지수 일봉(기준일)   : push2his.eastmoney.com/api/qt/stock/kline/get
"""
import time
from concurrent.futures import ThreadPoolExecutor

from .net import FetchError, http_json

PUSH_BASES = [
    "https://push2.eastmoney.com",
    "https://push2delay.eastmoney.com",
]
PUSH_HIS_BASE = "https://push2his.eastmoney.com"
DC_WEB = "https://datacenter-web.eastmoney.com/api/data/v1/get"
DC_SEC = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

_WORKING_BASE = {"base": None}


class Client(object):
    """네트워크 설정과 캐시를 들고 다니는 얇은 클라이언트."""

    def __init__(self, timeout=45, retries=3, cache_dir=None, cache_ttl=0, log=None, workers=6):
        self.timeout = timeout
        self.retries = retries
        self.workers = max(1, int(workers or 1))
        self.cache_dir = cache_dir if cache_ttl else None
        self.cache_ttl = cache_ttl
        self.log = log
        self.requests = 0

    def get(self, url, params=None):
        self.requests += 1
        return http_json(url, params, timeout=self.timeout, retries=self.retries,
                         cache_dir=self.cache_dir, cache_ttl=self.cache_ttl, log=self.log)

    # ------------------------------------------------------------------ 시세
    def _push_base(self):
        if _WORKING_BASE["base"]:
            return _WORKING_BASE["base"]
        last = None
        for base in PUSH_BASES:
            try:
                data = self.get(base + "/api/qt/stock/get",
                                {"secid": "1.000001", "fields": "f57,f58"})
                if (data or {}).get("data"):
                    _WORKING_BASE["base"] = base
                    return base
            except FetchError as exc:
                last = exc
        raise FetchError("동방재산 시세 서버에 접속할 수 없습니다: %s" % last)

    def push_json(self, path, params):
        """push2 계열: 첫 서버 실패 시 예비 서버로 자동 전환."""
        bases = ([_WORKING_BASE["base"]] if _WORKING_BASE["base"] else []) + PUSH_BASES
        seen = []
        last = None
        for base in bases:
            if base in seen:
                continue
            seen.append(base)
            try:
                data = self.get(base + path, params)
                _WORKING_BASE["base"] = base
                return data
            except FetchError as exc:
                last = exc
        raise FetchError("시세 조회 실패: %s" % last)

    def clist(self, fs, fields, sort_field="f20", page_size=100, max_pages=200, log=None):
        """전 종목 목록. 100건씩 페이지를 넘기되, 나머지 페이지는 여러 개를 동시에 받는다."""
        def params_for(page):
            return {"pn": page, "pz": page_size, "po": 1, "np": 1,
                    "fltt": 2, "invt": 2, "fid": sort_field, "fs": fs, "fields": fields}

        data = self.push_json("/api/qt/clist/get", params_for(1))
        block = (data or {}).get("data") or {}
        first = block.get("diff") or []
        if isinstance(first, dict):
            first = list(first.values())
        total = block.get("total") or 0
        rows = list(first)
        pages = min(max_pages, max(1, (int(total) + page_size - 1) // page_size))
        if pages > 1 and first:
            chunks = {}

            def fetch(page):
                try:
                    d = self.push_json("/api/qt/clist/get", params_for(page))
                    b = (d or {}).get("data") or {}
                    diff = b.get("diff") or []
                    return list(diff.values()) if isinstance(diff, dict) else list(diff)
                except FetchError:
                    return []

            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                for page, chunk in zip(range(2, pages + 1), pool.map(fetch, range(2, pages + 1))):
                    chunks[page] = chunk
            for page in range(2, pages + 1):
                rows.extend(chunks.get(page) or [])
        if log:
            log("  · 목록 %d/%d건" % (len(rows), total))
        return rows

    def last_trade_date(self, secid):
        """지수 일봉 마지막 봉의 날짜(YYYY-MM-DD)."""
        data = self.get(PUSH_HIS_BASE + "/api/qt/stock/kline/get", {
            "secid": secid, "fields1": "f1,f2", "fields2": "f51,f53",
            "klt": 101, "fqt": 1, "end": "20500101", "lmt": 1,
        })
        klines = ((data or {}).get("data") or {}).get("klines") or []
        if not klines:
            return None
        return klines[-1].split(",")[0]

    # -------------------------------------------------------------- 데이터센터
    def datacenter(self, url, report_name, columns="ALL", filter_=None,
                   page_size=500, sort=None, extra=None, max_pages=400, log=None):
        """데이터센터 리포트를 페이지 끝까지 모은다."""
        def params_for(page):
            p = {
                "reportName": report_name,
                "columns": columns,
                "pageNumber": page,
                "pageSize": page_size,
                "source": "WEB" if url == DC_WEB else "F10",
                "client": "WEB" if url == DC_WEB else "PC",
            }
            if filter_:
                p["filter"] = filter_
            if sort:
                p["sortColumns"], p["sortTypes"] = sort
            if extra:
                p.update(extra)
            return p

        data = self.get(url, params_for(1))
        if not (data or {}).get("success", True):
            raise FetchError("%s 조회 실패: %s" % (report_name, (data or {}).get("message")))
        block = (data or {}).get("result") or {}
        count = int(block.get("count") or 0)
        rows = list(block.get("data") or [])
        # 서버가 요청한 pageSize보다 적게 돌려주는 경우가 있어 실제 행 수를 기준으로 페이지를 센다
        effective = len(rows) if rows else page_size
        pages = min(max_pages, max(1, (count + effective - 1) // effective)) if rows else 1
        if pages > 1:
            chunks = {}

            def fetch(page):
                try:
                    d = self.get(url, params_for(page))
                    return list(((d or {}).get("result") or {}).get("data") or [])
                except FetchError:
                    return []

            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                for page, chunk in zip(range(2, pages + 1), pool.map(fetch, range(2, pages + 1))):
                    chunks[page] = chunk
            for page in range(2, pages + 1):
                rows.extend(chunks.get(page) or [])
        if log:
            log("  · %s %d/%d행" % (report_name[:28], len(rows), count))
        return rows

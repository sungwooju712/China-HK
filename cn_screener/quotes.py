# -*- coding: utf-8 -*-
"""관심종목 현재가 조회 — 동방재산 시세 엔드포인트(push2).

관심종목 수만큼만 호출한다(전체 시장 재수집 없음). 여러 종목을 한 번에 받는
`ulist.np/get`을 쓰므로 30개를 감시해도 요청은 1회다.

검증(2026-11-28 실제 호출, push2delay 경유):
  1.600519 → 贵州茅台 1472.36 (+0.23%) · 1.601398 → 工商银行 9.10 (-1.41%)
  116.00700 → 腾讯控股 352.00 (+3.23%) · 116.00939 → 建设银行 10.13 (-2.88%)
  f124 = 시세 시각(unix), f297 = 거래일(YYYYMMDD)
"""
import datetime as dt

from .net import FetchError

FIELDS = "f2,f3,f4,f12,f13,f14,f18,f124,f297"
UT = "fa5fd1943c7b386f172d6893dbfba10b"

MARKET_ID = {"A_SH": 1, "A_SZ": 0, "HK": 116}


def secid(market, code):
    code = str(code or "").strip()
    if market == "A":
        if not code.isdigit():
            return None
        return ("1." if code.startswith("6") else "0.") + code
    if not code.isdigit():
        return None
    return "116." + code.zfill(5)


def _num(value):
    if value in (None, "", "-", "--"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def fetch(client, items):
    """items: [{'market':'A','code':'600519'}, ...] → {('A','600519'): {...}}"""
    ids = []
    key_by_secid = {}
    for it in items:
        sid = secid(it.get("market"), it.get("code"))
        if not sid:
            continue
        ids.append(sid)
        key_by_secid[sid] = (it.get("market"), str(it.get("code")))
    if not ids:
        return {}, None
    params = {"secids": ",".join(ids), "fields": FIELDS, "fltt": 2, "invt": 2, "ut": UT}
    data = client.push_json("/api/qt/ulist.np/get", params)
    block = (data or {}).get("data") or {}
    rows = block.get("diff") or []
    if isinstance(rows, dict):
        rows = list(rows.values())
    out = {}
    newest = None
    for r in rows:
        code = str(r.get("f12") or "")
        market = "HK" if str(r.get("f13")) == "116" else "A"
        key = key_by_secid.get(secid(market, code)) or (market, code)
        ts = _num(r.get("f124"))
        stamp = None
        if ts:
            try:
                stamp = dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
                newest = max(newest, stamp) if newest else stamp
            except (OverflowError, OSError, ValueError):
                stamp = None
        out[key] = {
            "market": market,
            "code": code,
            "name": r.get("f14") or "",
            "price": _num(r.get("f2")),
            "change_pct": _num(r.get("f3")),
            "change": _num(r.get("f4")),
            "prev_close": _num(r.get("f18")),
            "trade_date": str(r.get("f297") or ""),
            "quote_time": stamp,
        }
    if not out:
        raise FetchError("시세 응답에 종목이 없습니다")
    return out, newest

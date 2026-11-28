"""중국 본토 A주(상하이·선전) 데이터 수집.

소스: 동방재산(eastmoney) 공개 API (무료, 키 불필요)
- 시세·시가총액·상장주식수·업종 : clist (f2 최신가, f38 총주식수, f20 총시가총액, f100 업종)
- 부채비율                    : RPT_DMSK_FN_BALANCE (TOTAL_LIABILITIES / TOTAL_EQUITY)
- 매출액                      : RPT_DMSK_FN_INCOME  (TOTAL_OPERATE_INCOME, 연결 누적)
- 배당                        : RPT_SHAREBONUS_DET  (PRETAX_BONUS_RMB = 10주당 세전 현금배당)
"""
import datetime as dt
from collections import defaultdict

from .em import DC_WEB, FetchError

A_FS = "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23"
A_FIELDS = "f2,f12,f14,f20,f21,f26,f38,f39,f100"

FIN_KEYWORDS = ("银行", "保险", "证券", "多元金融", "信托")

MARKET_NAME = {"SH": "상하이", "SZ": "선전"}


def ticket(code):
    if code.startswith("6"):
        return code + ".SH"
    if code.startswith(("0", "3")):
        return code + ".SZ"
    if code.startswith(("4", "8", "9")):
        return code + ".BJ"
    return code


def board(code):
    if code.startswith("688"):
        return "SH"
    if code.startswith("6"):
        return "SH"
    return "SZ"


def is_financial(industry):
    if not industry:
        return None
    name = str(industry).replace("Ⅱ", "").strip()
    return any(k in name for k in FIN_KEYWORDS)


def _num(value):
    if value in (None, "", "-", "--"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _quarter_ends(today, count=6):
    """오늘 이전 분기말 날짜를 최근 순으로."""
    out = []
    year, q = today.year, (today.month - 1) // 3 + 1
    for _ in range(count):
        month = q * 3
        day = 31 if month in (3, 12) else 30
        d = dt.date(year, month, day)
        if d < today:
            out.append(d.isoformat())
        q -= 1
        if q == 0:
            q = 4
            year -= 1
    return out


def fetch_universe(client, log=None):
    rows = client.clist(A_FS, A_FIELDS, log=log)
    out = []
    for r in rows:
        code = str(r.get("f12") or "").zfill(6)
        name = r.get("f14") or ""
        price = _num(r.get("f2"))
        shares = _num(r.get("f38"))
        if price is None or not shares:
            continue
        out.append({
            "market": "A",
            "code": code,
            "ticker": ticket(code),
            "board": MARKET_NAME.get(board(code), board(code)),
            "name": name,
            "industry": (r.get("f100") or "").strip(),
            "currency": "CNY",
            "price": price,
            "shares": shares,
            "mv_local": price * shares,
            "mv_src": _num(r.get("f20")),
            "float_mv_src": _num(r.get("f21")),
            "float_shares": _num(r.get("f39")),
            "listed": str(r.get("f26") or ""),
        })
    return out


def latest_balance_period(client, today, log=None):
    for period in _quarter_ends(today):
        try:
            probe = client.datacenter(DC_WEB, "RPT_DMSK_FN_BALANCE",
                                      columns="SECURITY_CODE,TOTAL_EQUITY",
                                      filter_="(REPORT_DATE='%s')" % period,
                                      page_size=1, max_pages=1)
        except FetchError:
            continue
        if probe:
            return period
    raise FetchError("A주 재무제표 기준 분기를 찾지 못했습니다")


def fetch_balance(client, period, log=None):
    rows = client.datacenter(
        DC_WEB, "RPT_DMSK_FN_BALANCE",
        columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,TOTAL_ASSETS,TOTAL_LIABILITIES,TOTAL_EQUITY,INDUSTRY_NAME",
        filter_="(REPORT_DATE='%s')" % period.replace("-", "-"),
        log=log)
    out = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(6)
        liab = _num(r.get("TOTAL_LIABILITIES"))
        equity = _num(r.get("TOTAL_EQUITY"))
        ratio = None
        if liab is not None and equity and equity > 0:
            ratio = liab / equity * 100.0
        out[code] = {"debt": ratio, "liab": liab, "equity": equity,
                     "period": str(r.get("REPORT_DATE") or "")[:10],
                     "assets": _num(r.get("TOTAL_ASSETS"))}
    return out


def latest_annual_period(client, today, log=None):
    for year in (today.year - 1, today.year - 2):
        period = "%d-12-31" % year
        try:
            probe = client.datacenter(DC_WEB, "RPT_DMSK_FN_INCOME",
                                      columns="SECURITY_CODE,TOTAL_OPERATE_INCOME",
                                      filter_="(REPORT_DATE='%s')" % period,
                                      page_size=1, max_pages=1)
        except FetchError:
            continue
        if probe:
            return period
    raise FetchError("A주 연간 매출 기준 회계연도를 찾지 못했습니다")


def fetch_revenue(client, period, log=None):
    rows = client.datacenter(
        DC_WEB, "RPT_DMSK_FN_INCOME",
        columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,TOTAL_OPERATE_INCOME,OPERATE_INCOME",
        filter_="(REPORT_DATE='%s')" % period,
        log=log)
    out = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(6)
        rev = _num(r.get("TOTAL_OPERATE_INCOME"))
        if rev is None:
            rev = _num(r.get("OPERATE_INCOME"))
        out[code] = {"revenue": rev, "period": str(r.get("REPORT_DATE") or "")[:10]}
    return out


def fetch_dividends(client, start, end, log=None):
    """지난 12개월 현금배당(주당, 세전) 합계."""
    filter_ = "(EX_DIVIDEND_DATE>='%s')(EX_DIVIDEND_DATE<='%s')" % (start.isoformat(), end.isoformat())
    rows = client.datacenter(
        DC_WEB, "RPT_SHAREBONUS_DET",
        columns="SECURITY_CODE,SECURITY_NAME_ABBR,EX_DIVIDEND_DATE,PRETAX_BONUS_RMB,REPORT_DATE,IMPL_PLAN_PROFILE",
        filter_=filter_, log=log)
    acc = defaultdict(float)
    cnt = defaultdict(int)
    last = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(6)
        per10 = _num(r.get("PRETAX_BONUS_RMB"))
        if not per10 or per10 <= 0:
            continue
        acc[code] += per10 / 10.0
        cnt[code] += 1
        exdate = str(r.get("EX_DIVIDEND_DATE") or "")[:10]
        if exdate > last.get(code, ""):
            last[code] = exdate
    return {code: {"ttm_ps": acc[code], "count": cnt[code], "last_ex": last.get(code, "")}
            for code in acc}

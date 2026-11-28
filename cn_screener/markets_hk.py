"""홍콩 상장주 데이터 수집.

소스: 동방재산(eastmoney) 공개 API (무료, 키 불필요)
- 시세·시가총액·상장주식수·업종 : clist (m:116 홍콩)
- 배당수익률(TTM)              : RPT_CUSTOM_HKF10_FN_MAININDICATORMAX (DIVIDEND_RATE, %)
- 부채비율                    : RPT_HKF10_FN_BALANCE_PC (总负债 / 股东权益合计)
- 매출액(최근 회계연도)        : RPT_HKF10_FN_INCOME_PC (营业额/营运收入/经营收入总额, DATE_TYPE_CODE='001')
"""
import datetime as dt
from collections import defaultdict

from .em import DC_SEC, FetchError

HK_FS = "m:116+t:3,m:116+t:4"
HK_FIELDS = "f2,f12,f14,f20,f21,f26,f38,f39,f100"

FIN_INDUSTRIES = {"银行", "保险", "其他金融", "证券", "多元金融", "投资及资产管理"}
FIN_KEYWORDS = ("银行", "保险", "证券", "金融", "信托")

EQUITY_ITEMS = ("股东权益合计", "总权益", "股东权益", "净资产")
REVENUE_ITEMS = ("营业额", "营运收入", "经营收入总额", "营业收入")

EXCLUDE_NAME_TOKENS = ("ETF", "基金", "杠杆", "反向", "期货", "FUTURES", "L&I")


def is_financial(industry):
    if not industry:
        return None
    name = str(industry).strip()
    if name in FIN_INDUSTRIES:
        return True
    return any(k in name for k in FIN_KEYWORDS)


def _num(value):
    if value in (None, "", "-", "--"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def fetch_universe(client, log=None):
    rows = client.clist(HK_FS, HK_FIELDS, log=log)
    out = []
    seen = set()
    for r in rows:
        code = str(r.get("f12") or "")
        name = r.get("f14") or ""
        if not (len(code) == 5 and code.isdigit()):
            continue
        if code.startswith("8"):          # 8xxxx = 인민폐 이중 카운터(중복)
            continue
        if any(tok in name for tok in EXCLUDE_NAME_TOKENS):
            continue
        if code in seen:
            continue
        price = _num(r.get("f2"))
        shares = _num(r.get("f38"))
        if price is None or not shares:
            continue
        seen.add(code)
        out.append({
            "market": "HK",
            "code": code,
            "ticker": code + ".HK",
            "board": "홍콩",
            "name": name,
            "industry": (r.get("f100") or "").strip(),
            "currency": "HKD",           # 시세 통화
            "price": price,
            "shares": shares,
            "mv_local": price * shares,
            "mv_src": _num(r.get("f20")),
            "float_mv_src": _num(r.get("f21")),
            "float_shares": _num(r.get("f39")),
            "listed": str(r.get("f26") or ""),
        })
    return out


def fetch_dividend_rates(client, log=None):
    """종목별 배당수익률 TTM(%). 전체 종목을 한 번에 받는다."""
    rows = client.datacenter(
        DC_SEC, "RPT_CUSTOM_HKF10_FN_MAININDICATORMAX",
        columns="SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,DIVIDEND_TTM,DIVIDEND_LFY,DIVI_RATIO,DIVIDEND_RATE,TOTAL_MARKET_CAP",
        page_size=2000, log=log)
    out = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(5)
        rate = _num(r.get("DIVIDEND_RATE"))
        out[code] = {
            "div_yield": rate,
            "div_ps": _num(r.get("DIVIDEND_TTM")),
            "period": str(r.get("REPORT_DATE") or "")[:10],
        }
    return out


CURRENCY_TOKENS = ("CNY", "RMB", "HKD", "USD", "SGD", "MYR", "EUR", "JPY")


def _par_currency(par_value):
    text = str(par_value or "").upper()
    for token in CURRENCY_TOKENS:
        if token in text:
            return "CNY" if token in ("CNY", "RMB") else token
    return None


def fetch_security_types(client, log=None):
    """상장 유형(H주/홍차오/비H주)과 액면가 통화 — 재무제표 표시통화 추정에 사용."""
    try:
        rows = client.datacenter(DC_SEC, "RPT_HKF10_INFO_SECURITYINFO",
                                 columns="SECUCODE,SECURITY_CODE,SECURITY_TYPE,PAR_VALUE",
                                 page_size=2000, max_pages=6)
    except FetchError:
        return {}
    out = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(5)
        sec_type = (r.get("SECURITY_TYPE") or "").strip()
        currency = _par_currency(r.get("PAR_VALUE"))
        if not currency:
            currency = "CNY" if sec_type in ("H股", "红筹股") else "HKD"
        out[code] = {"type": sec_type, "currency": currency}
    return out


def _pick_latest_by_stock(rows, value_key, item_priority):
    """같은 종목에 여러 보고서가 있으면 (최신 보고일, 항목 우선순위)로 하나 고른다."""
    best = {}
    priority = {name: i for i, name in enumerate(item_priority)}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").zfill(5)
        item = (r.get("STD_ITEM_NAME") or "").strip()
        if item not in priority:
            continue
        amount = _num(r.get("AMOUNT"))
        if amount is None:
            continue
        period = str(r.get("REPORT_DATE") or "")[:10]
        key = (period, -priority[item])
        if code not in best or key > best[code][0]:
            best[code] = (key, amount, period, item)
    return {code: {"value": v[1], "period": v[2], "item": v[3]} for code, v in best.items()}


def fetch_balance(client, today, log=None):
    """최근 보고서의 부채·자본(보고 통화 기준). 부채비율 = 总负债 / 자본 * 100."""
    start = (today - dt.timedelta(days=400)).isoformat()
    liab_rows = client.datacenter(
        DC_SEC, "RPT_HKF10_FN_BALANCE_PC",
        columns="SECUCODE,SECURITY_CODE,REPORT_DATE,STD_ITEM_NAME,AMOUNT",
        filter_='(STD_ITEM_NAME="总负债")(REPORT_DATE>=\'%s\')' % start, page_size=2000, log=log)
    eq_rows = []
    for item in EQUITY_ITEMS:
        try:
            eq_rows += client.datacenter(
                DC_SEC, "RPT_HKF10_FN_BALANCE_PC",
                columns="SECUCODE,SECURITY_CODE,REPORT_DATE,STD_ITEM_NAME,AMOUNT",
                filter_='(STD_ITEM_NAME="%s")(REPORT_DATE>=\'%s\')' % (item, start), page_size=2000)
        except FetchError:
            continue
    liab = _pick_latest_by_stock(liab_rows, "AMOUNT", ("总负债",))
    equity = _pick_latest_by_stock(eq_rows, "AMOUNT", EQUITY_ITEMS)
    out = {}
    for code, l in liab.items():
        e = equity.get(code)
        ratio = None
        if e and e["value"] and e["value"] > 0:
            ratio = l["value"] / e["value"] * 100.0
        out[code] = {
            "debt": ratio,
            "liab": l["value"],
            "equity": e["value"] if e else None,
            "period": max(l["period"], e["period"]) if e else l["period"],
            "equity_item": e["item"] if e else "",
        }
    return out


def fetch_revenue(client, today, log=None):
    """최근 회계연도 연간 매출(보고 통화 기준)."""
    start = (today - dt.timedelta(days=1100)).isoformat()
    rows = []
    for item in REVENUE_ITEMS:
        try:
            rows += client.datacenter(
                DC_SEC, "RPT_HKF10_FN_INCOME_PC",
                columns="SECUCODE,SECURITY_CODE,REPORT_DATE,STD_ITEM_NAME,AMOUNT",
                filter_='(STD_ITEM_NAME="%s")(DATE_TYPE_CODE="001")(REPORT_DATE>=\'%s\')' % (item, start),
                page_size=2000, log=log)
        except FetchError:
            continue
    picked = _pick_latest_by_stock(rows, "AMOUNT", REVENUE_ITEMS)
    return {code: {"revenue": v["value"], "period": v["period"], "item": v["item"]}
            for code, v in picked.items()}

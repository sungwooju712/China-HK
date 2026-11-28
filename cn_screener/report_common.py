"""HTML · 엑셀 · PDF가 공통으로 쓰는 표 정의와 서식 도우미."""

EQ = 100_000_000  # 억

COLUMNS = [
    {"key": "name", "label": "종목명(현지어)", "label_ko": "종목명(한글)",
     "short": "종목명", "short_ko": "종목명(한)", "align": "left", "w": 86},
    {"key": "ticker", "label": "티커", "short": "티커", "align": "left", "w": 58},
    {"key": "industry", "label": "업종", "short": "업종", "align": "left", "w": 64},
    {"key": "mv_local", "label": "시총·현재가(현지통화, 억)", "short": "시총·현지(억)", "align": "right", "w": 66},
    {"key": "mv_krw", "label": "시총·현재가(원화, 억)", "short": "시총·원화(억)", "align": "right", "w": 68},
    {"key": "mv_src", "label": "시총·소스 제공(현지통화, 억)", "short": "시총·소스(억)", "align": "right", "w": 64},
    {"key": "div_yield", "label": "배당수익률(%)", "short": "배당(%)", "align": "right", "w": 44},
    {"key": "debt", "label": "부채비율(%)", "short": "부채(%)", "align": "right", "w": 44},
    {"key": "revenue", "label": "매출액(현지통화, 억)", "short": "매출·현지(억)", "align": "right", "w": 64},
    {"key": "revenue_krw", "label": "매출액(원화, 억)", "short": "매출·원화(억)", "align": "right", "w": 66},
    {"key": "revenue_fy", "label": "매출 회계연도", "short": "회계연도", "align": "center", "w": 56},
    {"key": "debt_period", "label": "재무 기준일", "short": "재무기준일", "align": "center", "w": 56},
    {"key": "notes", "label": "비고", "short": "비고", "align": "left", "w": 90},
]

CURRENCY_LABEL = {"CNY": "CNY", "HKD": "HKD"}


def fmt_int(value):
    if value is None:
        return "—"
    try:
        return format(int(round(float(value))), ",d")
    except (TypeError, ValueError):
        return "—"


def fmt_1(value):
    if value is None:
        return "—"
    try:
        return format(float(value), ",.1f")
    except (TypeError, ValueError):
        return "—"


def eok(value):
    """원 → 억 단위 숫자(콤마)."""
    if value is None:
        return None
    return float(value) / EQ


def name_pair(row):
    """(한글명, 현지어명, 자동 음역 여부)."""
    ko = row.get("name_ko") or row.get("name") or ""
    local = row.get("name_local") or row.get("name") or ""
    return ko, local, row.get("name_ko_src") == "auto"


def row_display(row):
    """표에 그대로 찍을 문자열 목록."""
    debt = row.get("debt")
    # 금융주도 실제 부채비율을 보여준다(조건만 적용하지 않음). 값이 없으면 —.
    debt_text = fmt_1(debt)
    notes = list(row.get("notes") or [])
    return [
        row.get("name") or "",
        row.get("ticker") or "",
        row.get("industry") and str(row["industry"]).replace("Ⅱ", "") or "—",
        fmt_int(eok(row.get("mv_local"))),
        fmt_int(eok(row.get("mv_krw"))),
        fmt_int(eok(row.get("mv_src"))),
        fmt_1(row.get("div_yield")),
        debt_text,
        fmt_int(eok(row.get("revenue"))),
        fmt_int(eok(row.get("revenue_krw"))),
        (row.get("revenue_fy") or "—")[:10],
        (row.get("debt_period") or "—")[:10],
        ", ".join(notes),
    ]


def conditions_text(cfg):
    f = cfg["filters"]
    parts = [
        "시가총액 ≥ %s" % _krw(f["min_market_cap_krw"]),
        "배당수익률 ≥ %.1f%%" % float(f["min_dividend_yield_pct"]),
        "부채비율 ≤ %.0f%% (금융주 제외)" % float(f["max_debt_ratio_pct"]),
    ]
    if f.get("min_revenue_krw"):
        parts.append("매출액 ≥ %s" % _krw(f["min_revenue_krw"]))
    return " · ".join(parts)


def _krw(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)
    if value >= 1_0000_0000_0000:  # 1조
        return "%.2f조 원" % (value / 1_0000_0000_0000)
    return "%s억 원" % format(int(value / EQ), ",d")


def market_price_label(market):
    return "A주 종가 기준일" if market == "A" else "홍콩 종가 기준일"

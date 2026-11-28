"""조건 필터와 네 칸(A주 금융/비금융 · 홍콩 금융/비금융) 그룹핑."""

SECTION_DEFS = [
    ("A_fin", "A주 · 금융", "중국 본토 상장(상하이·선전) 금융주"),
    ("A_nonfin", "A주 · 비금융", "중국 본토 상장(상하이·선전) 비금융주"),
    ("HK_fin", "홍콩 · 금융", "홍콩 상장 금융주(H주 포함)"),
    ("HK_nonfin", "홍콩 · 비금융", "홍콩 상장 비금융주(H주 포함)"),
]


def fmt_ok(value, minimum):
    return value is not None and value >= minimum


def evaluate(stocks, cfg, fx, log=None):
    """stocks: 시장별 원천 데이터를 합친 dict 목록."""
    filters = cfg["filters"]
    min_mv = float(filters["min_market_cap_krw"])
    min_div = float(filters["min_dividend_yield_pct"])
    max_debt = float(filters["max_debt_ratio_pct"])
    min_rev = filters.get("min_revenue_krw")
    min_rev = float(min_rev) if min_rev not in (None, "") else None
    debt_for_fin = bool(filters.get("apply_debt_ratio_to_financials"))
    revenue_unknown = str(filters.get("revenue_unknown", "keep")).lower()
    debt_unknown = str(filters.get("debt_unknown", "drop")).lower()

    reasons = {}
    def bump(key):
        reasons[key] = reasons.get(key, 0) + 1

    missing = {"debt": 0, "revenue": 0, "industry": 0, "dividend": 0}
    universe = {"A": 0, "HK": 0}
    passed_mv = {"A": 0, "HK": 0}
    passed_div = {"A": 0, "HK": 0}
    rows = []

    for s in stocks:
        universe[s["market"]] += 1
        ccy = s["currency"]
        rate = (fx.get(ccy) or {}).get("krw_per_unit")
        if not rate:
            bump("fx_missing")
            continue
        mv_krw = s["mv_local"] * rate
        s["mv_krw"] = mv_krw
        s["fx_rate"] = rate

        if s.get("industry") in ("", "-"):
            missing["industry"] += 1
        if s.get("div_yield") is None:
            missing["dividend"] += 1
        if s.get("debt") is None:
            missing["debt"] += 1
        if s.get("revenue") is None:
            missing["revenue"] += 1

        # 1) 시가총액
        if mv_krw < min_mv:
            bump("mktcap")
            continue
        passed_mv[s["market"]] += 1

        # 2) 배당수익률
        if s.get("div_yield") is None or s["div_yield"] < min_div:
            bump("dividend")
            continue
        passed_div[s["market"]] += 1

        # 3) 부채비율 (금융주는 조건 미적용)
        is_fin = s.get("is_fin")
        notes = []
        if is_fin is None:
            is_fin = str(filters.get("industry_unknown", "nonfinancial")).lower() == "financial"
            notes.append("업종 미분류")
        s["is_fin"] = is_fin
        if (not is_fin) or debt_for_fin:
            if s.get("debt") is None:
                if debt_unknown == "drop":
                    bump("debt_missing")
                    continue
                notes.append("부채비율 판정 불가")
            elif s["debt"] > max_debt:
                bump("debt_over")
                continue
        else:
            notes.append("금융주·부채 제외")

        # 4) 매출액
        rev = s.get("revenue")
        rev_ccy = s.get("revenue_currency") or ccy
        rate_rev = (fx.get(rev_ccy) or {}).get("krw_per_unit") or rate
        if rev is None:
            s["revenue_krw"] = None
            if min_rev is not None and revenue_unknown == "drop":
                bump("revenue_missing")
                continue
            if min_rev is not None:
                notes.append("매출 판정 불가")
                bump("revenue_unknown_kept")
        else:
            s["revenue_krw"] = rev * rate_rev
            s["revenue_fx_rate"] = rate_rev
            if min_rev is not None and s["revenue_krw"] < min_rev:
                bump("revenue_below")
                continue

        s["notes"] = notes
        rows.append(s)

    sections = []
    for key, title, desc in SECTION_DEFS:
        if key.startswith("A_"):
            market = "A"
        else:
            market = "HK"
        fin = key.endswith("_fin")
        picked = [r for r in rows if r["market"] == market and bool(r["is_fin"]) == fin]
        picked.sort(key=lambda r: r["mv_krw"], reverse=True)
        sections.append({
            "key": key, "title": title, "desc": desc,
            "market": market, "fin": fin,
            "rows": picked, "count": len(picked),
        })

    return {
        "sections": sections,
        "rows": sorted(rows, key=lambda r: r["mv_krw"], reverse=True),
        "reasons": reasons,
        "missing": missing,
        "universe": universe,
        "passed_mv": passed_mv,
        "passed_div": passed_div,
    }

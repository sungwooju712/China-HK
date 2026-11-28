# -*- coding: utf-8 -*-
"""엑셀 보고서 — 맑은 고딕, 간결한 헤더 서식."""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .report_common import conditions_text, eok

FONT = "맑은 고딕"
HEAD_FILL = PatternFill("solid", fgColor="F5F5F7")
HEAD_FONT = Font(name=FONT, size=10, bold=True, color="1D1D1F")
BODY_FONT = Font(name=FONT, size=10, color="1D1D1F")
TITLE_FONT = Font(name=FONT, size=16, bold=True, color="1D1D1F")
LABEL_FONT = Font(name=FONT, size=10, bold=True, color="6E6E73")
THIN = Side(style="thin", color="E5E5EA")
BORDER = Border(bottom=THIN)

COLUMNS = [
    ("종목명(한글)", 20, "text"),
    ("종목명(현지어)", 18, "text"),
    ("티커", 12, "text"),
    ("시장", 10, "text"),
    ("업종", 14, "text"),
    ("통화", 7, "text"),
    ("재무 통화", 9, "text"),
    ("최신 종가", 11, "money"),
    ("상장주식수", 16, "int"),
    ("시총·현재가(현지통화)", 18, "int"),
    ("시총·현재가(원화)", 18, "int"),
    ("시총·소스제공(현지통화)", 18, "int"),
    ("배당수익률(%)", 12, "pct"),
    ("부채비율(%)", 11, "pct"),
    ("재무 기준일", 12, "text"),
    ("매출액(현지통화)", 18, "int"),
    ("매출 회계연도", 12, "text"),
    ("매출액(원화)", 18, "int"),
    ("비고", 30, "text"),
]

MONEY_FMT = "#,##0.00"
INT_FMT = "#,##0"
PCT_FMT = "0.00"


def _row_values(row):
    notes = ", ".join(row.get("notes") or [])
    ko = row.get("name_ko") or row.get("name") or ""
    if row.get("name_ko_src") == "auto":
        ko = ko + " ※"
    return [
        ko,
        row.get("name"),
        row.get("ticker"),
        "A주" if row.get("market") == "A" else "홍콩",
        (row.get("industry") or "").replace("Ⅱ", ""),
        row.get("currency"),
        row.get("revenue_currency") or row.get("currency"),
        row.get("price"),
        row.get("shares"),
        row.get("mv_local"),
        row.get("mv_krw"),
        row.get("mv_src"),
        row.get("div_yield"),
        row.get("debt"),
        (row.get("debt_period") or "")[:10],
        row.get("revenue"),
        (row.get("revenue_fy") or "")[:10],
        row.get("revenue_krw"),
        notes,
    ]


def _write_sheet(ws, title, rows, subtitle=""):
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A2"] = subtitle
    ws["A2"].font = Font(name=FONT, size=9, color="6E6E73")
    header_row = 4
    for idx, (label, width, _kind) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=header_row, column=idx, value=label)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.border = BORDER
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.row_dimensions[header_row].height = 30
    for r_i, row in enumerate(rows, start=header_row + 1):
        for c_i, (value, (_label, _w, kind)) in enumerate(zip(_row_values(row), COLUMNS), start=1):
            cell = ws.cell(row=r_i, column=c_i, value=value)
            cell.font = BODY_FONT
            cell.border = BORDER
            if kind == "int":
                cell.number_format = INT_FMT
                cell.alignment = Alignment(horizontal="right")
            elif kind == "money":
                cell.number_format = MONEY_FMT
                cell.alignment = Alignment(horizontal="right")
            elif kind == "pct":
                cell.number_format = PCT_FMT
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.freeze_panes = ws.cell(row=header_row + 1, column=2)
    if rows:
        last_col = get_column_letter(len(COLUMNS))
        ws.auto_filter.ref = "A%d:%s%d" % (header_row, last_col, header_row + len(rows))


def _summary_sheet(ws, report):
    cfg = report["cfg"]
    fx = report["fx"]
    s = report["summary"]
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 64
    ws["A1"] = report["title"]
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "기준 %s" % report["run_at"]
    ws["A2"].font = Font(name=FONT, size=10, color="6E6E73")

    lines = [
        ("적용 조건", conditions_text(cfg)),
        ("종목명", "한글명 · 현지어명 두 열로 표시. 한글명은 네이버 증권 종목 마스터 표기, "
                   "없는 종목만 한자 규칙 자동 음역(※)"),
        ("시장", "중국 본토 A주(상하이·선전) / 홍콩 상장주 — 보고서에서 구분"),
        ("A주 종가 기준일", report["price_dates"].get("A") or "—"),
        ("홍콩 종가 기준일", report["price_dates"].get("HK") or "—"),
        ("A주 재무 기준 분기", report["meta"].get("a_period") or "—"),
        ("A주 매출 회계연도", report["meta"].get("a_fy") or "—"),
        ("환율 CNY/KRW", _fx_text(fx, "CNY")),
        ("환율 HKD/KRW", _fx_text(fx, "HKD")),
        ("", ""),
        ("전체 조회 종목", s["universe"]["A"] + s["universe"]["HK"]),
        ("A주 금융", _count(report, "A_fin")),
        ("A주 비금융", _count(report, "A_nonfin")),
        ("홍콩 금융", _count(report, "HK_fin")),
        ("홍콩 비금융", _count(report, "HK_nonfin")),
        ("최종 통과 합계", sum(sec["count"] for sec in report["sections"])),
        ("", ""),
        ("데이터 누락", ""),
    ]
    for key, label in [("debt", "부채비율 없음"), ("revenue", "매출액 없음"),
                       ("industry", "업종 정보 없음"), ("dividend", "배당 없음")]:
        lines.append(("  · " + label, report["missing"].get(key, 0)))

    names = report.get("names") or {}
    if names:
        lines.append(("한글명 표시", "%d/%d종목 (네이버 공식 %d · 자동 음역 %d · 없음 %d)" % (
            names.get("total", 0) - names.get("none", 0), names.get("total", 0),
            names.get("official", 0) + names.get("official_en", 0),
            names.get("auto", 0), names.get("none", 0))))

    reasons = report["reasons"]
    labels = {
        "mktcap": "시가총액 미달", "dividend": "배당수익률 미달",
        "debt_over": "부채비율 초과", "debt_missing": "부채비율 데이터 없음",
        "revenue_below": "매출액 미달", "revenue_unknown_kept": "매출 판정 불가(통과)",
        "fx_missing": "환율 없음",
    }
    if reasons:
        lines.append(("", ""))
        lines.append(("제외 사유", ""))
        for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
            lines.append(("  · " + labels.get(k, k), v))

    start = 4
    for i, (label, value) in enumerate(lines):
        r = start + i
        a = ws.cell(row=r, column=1, value=label)
        a.font = LABEL_FONT if not str(label).startswith("  ") else Font(name=FONT, size=10, color="6E6E73")
        b = ws.cell(row=r, column=2, value=value)
        b.font = BODY_FONT
        if isinstance(value, int):
            b.number_format = INT_FMT
            b.alignment = Alignment(horizontal="left")

    warn_row = start + len(lines) + 1
    warnings = list(report["meta"].get("warnings") or []) + list(fx.get("_warnings") or [])
    if warnings:
        ws.cell(row=warn_row, column=1, value="확인이 필요한 사항").font = LABEL_FONT
        for i, w in enumerate(warnings, start=1):
            ws.cell(row=warn_row + i, column=1, value="·").font = BODY_FONT
            c = ws.cell(row=warn_row + i, column=2, value=w)
            c.font = BODY_FONT


def _fx_text(fx, cur):
    item = fx.get(cur) or {}
    if not item.get("krw_per_unit"):
        return "환율 없음"
    return "%.4f (%s, %s)" % (item["krw_per_unit"], item.get("source"), item.get("date"))


def _count(report, key):
    for sec in report["sections"]:
        if sec["key"] == key:
            return sec["count"]
    return 0


def render(report, out_path):
    wb = Workbook()
    summary = wb.active
    summary.title = "요약"
    _summary_sheet(summary, report)
    for sec in report["sections"]:
        ws = wb.create_sheet(sec["title"].replace(" · ", "-")[:31])
        subtitle = "%s · %d종목 · %s" % (sec["desc"], sec["count"], conditions_text(report["cfg"]))
        _write_sheet(ws, sec["title"], sec["rows"], subtitle)
    wb.save(out_path)
    return out_path

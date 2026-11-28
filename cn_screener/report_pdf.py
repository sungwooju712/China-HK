# -*- coding: utf-8 -*-
"""PDF 보고서 — 맑은 고딕(한글) + 중국어 보조 폰트 임베딩, 애플 톤 표 레이아웃.

한글 폰트는 윈도우 `malgun.ttf`를 우선 쓰고, 없으면 리눅스 대체 폰트(나눔/Noto)를 쓴다.
종목명·업종의 중국어는 한글 폰트에 없는 글자가 있어 별도 CJK 폰트(윈도우 msyh/simsun,
리눅스 wqy)로 렌더링한다. 폰트를 못 찾아도 예외로 죽지 않고 가능한 글자만 그린다.
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from .report_common import COLUMNS, conditions_text, name_pair, row_display

TEXT = colors.HexColor("#1D1D1F")
MUTED = colors.HexColor("#6E6E73")
LINE = colors.HexColor("#E5E5EA")
SECTION = colors.HexColor("#F5F5F7")
ACCENT = colors.HexColor("#0071E3")

FONT_NAME = "KorFont"
FONT_BOLD = "KorFontBold"
FONT_CJK = "KorFontCJK"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KOREAN_CANDIDATES = [
    (r"C:\Windows\Fonts\malgun.ttf", 0),
    (r"C:\Windows\Fonts\Malgun.ttf", 0),
    (os.path.expanduser("~/.fonts/NotoSansKR-Regular.ttf"), 0),
    (os.path.expanduser("~/.local/share/fonts/NotoSansKR-Regular.ttf"), 0),
    (os.path.join(BASE_DIR, "fonts", "NotoSansKR-Regular.ttf"), 0),
    ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 0),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
]
KOREAN_BOLD_CANDIDATES = [
    (r"C:\Windows\Fonts\malgunbd.ttf", 0),
    (r"C:\Windows\Fonts\Malgunbd.ttf", 0),
    (os.path.expanduser("~/.fonts/NotoSansKR-Bold.ttf"), 0),
    (os.path.expanduser("~/.local/share/fonts/NotoSansKR-Bold.ttf"), 0),
    (os.path.join(BASE_DIR, "fonts", "NotoSansKR-Bold.ttf"), 0),
    ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
]
CJK_CANDIDATES = [
    (r"C:\Windows\Fonts\msyh.ttc", 0),
    (r"C:\Windows\Fonts\msyh.ttf", 0),
    (r"C:\Windows\Fonts\simsun.ttc", 0),
    (r"C:\Windows\Fonts\simhei.ttf", 0),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
]

FONT_INFO = {"regular": None, "bold": None, "cjk": None, "substituted": False, "warnings": []}


def _register(name, path, index=0):
    try:
        pdfmetrics.registerFont(TTFont(name, path, subfontIndex=index))
        return True
    except Exception:
        return False


def _try_list(candidates, name):
    for path, index in candidates:
        if path and os.path.exists(path) and _register(name, path, index):
            return path
    return None


def ensure_fonts(cfg=None):
    """한글·중국어 폰트 등록(한 번만)."""
    if FONT_INFO.get("regular") and FONT_INFO.get("_done"):
        return FONT_INFO
    cfg = cfg or {}
    pdf_cfg = cfg.get("pdf") or {}
    warnings = FONT_INFO["warnings"]

    custom = pdf_cfg.get("font_path")
    if custom and os.path.exists(custom) and _register(FONT_NAME, custom, 0):
        FONT_INFO["regular"] = custom
    else:
        FONT_INFO["regular"] = _try_list(KOREAN_CANDIDATES, FONT_NAME)
    if not FONT_INFO["regular"]:
        warnings.append("한글 폰트를 찾지 못해 기본 폰트로 출력했습니다(한글이 깨질 수 있음).")
        try:
            pdfmetrics.registerFont(TTFont(FONT_NAME, r"C:\Windows\Fonts\arial.ttf"))
        except Exception:
            pass

    custom_bold = pdf_cfg.get("bold_font_path")
    if custom_bold and os.path.exists(custom_bold) and _register(FONT_BOLD, custom_bold, 0):
        FONT_INFO["bold"] = custom_bold
    else:
        FONT_INFO["bold"] = _try_list(KOREAN_BOLD_CANDIDATES, FONT_BOLD)
    if not FONT_INFO["bold"]:
        FONT_INFO["bold"] = FONT_INFO["regular"]

    FONT_INFO["cjk"] = _try_list(CJK_CANDIDATES, FONT_CJK)
    if FONT_INFO["cjk"]:
        for path, _index in CJK_CANDIDATES:
            if path == FONT_INFO["cjk"]:
                FONT_INFO["substituted"] = "malgun" not in os.path.basename(path).lower()
                break
    else:
        warnings.append("중국어 보조 폰트를 찾지 못했습니다(종목명의 한자가 일부 비어 보일 수 있음).")

    try:
        pdfmetrics.registerFontFamily(FONT_NAME, normal=FONT_NAME, bold=FONT_BOLD,
                                      italic=FONT_NAME, boldItalic=FONT_BOLD)
    except Exception:
        pass
    # 서로 다른 폰트를 한 줄에 섞어도 행 높이가 들쭉날쭉하지 않도록 세로 메트릭을 맞춘다
    for name in (FONT_NAME, FONT_BOLD, FONT_CJK):
        try:
            face = pdfmetrics.getFont(name).face
            face.ascent = 880
            face.descent = -220
        except Exception:
            pass
    FONT_INFO["_done"] = True
    return FONT_INFO


def is_cjk(ch):
    code = ord(ch)
    return (0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF
            or 0xF900 <= code <= 0xFAFF or 0x3000 <= code <= 0x303F)


def esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def rich(value):
    """문자열을 이스케이프하고, 중국어 구간만 CJK 폰트로 감싼다."""
    text = str(value if value is not None else "")
    if not text:
        return ""
    out = []
    buf = []
    buf_cjk = None
    for ch in text:
        flag = is_cjk(ch)
        if buf_cjk is None or flag == buf_cjk:
            buf.append(ch)
            buf_cjk = flag
            continue
        out.append((buf_cjk, "".join(buf)))
        buf = [ch]
        buf_cjk = flag
    if buf:
        out.append((buf_cjk, "".join(buf)))
    parts = []
    for flag, chunk in out:
        safe = esc(chunk)
        if flag and FONT_INFO.get("cjk"):
            parts.append('<font name="%s">%s</font>' % (FONT_CJK, safe))
        else:
            parts.append(safe)
    return "".join(parts)


def _styles():
    base = ParagraphStyle("base", fontName=FONT_NAME, fontSize=7.4, leading=9.4, textColor=TEXT,
                          alignment=TA_LEFT)
    right = ParagraphStyle("right", parent=base, alignment=TA_RIGHT)
    center = ParagraphStyle("center", parent=base, alignment=1)
    head = ParagraphStyle("head", fontName=FONT_BOLD, fontSize=6.4, leading=8.0, textColor=MUTED)
    head_r = ParagraphStyle("head_r", parent=head, alignment=TA_RIGHT)
    head_c = ParagraphStyle("head_c", parent=head, alignment=1)
    return {"base": base, "right": right, "center": center,
            "head": head, "head_r": head_r, "head_c": head_c}


def _section_table(section, styles):
    head = []
    for col in COLUMNS:
        st = styles["head_r"] if col["align"] == "right" else (
            styles["head_c"] if col["align"] == "center" else styles["head"])
        if col["key"] == "name":
            head.append(Paragraph(rich("종목명(한글)·현지어"), st))
            continue
        head.append(Paragraph(rich(col.get("short") or col["label"]), st))
    data = [head]
    for row in section["rows"]:
        line = []
        ko, local, auto = name_pair(row)
        for col, value in zip(COLUMNS, row_display(row)):
            st = styles["right"] if col["align"] == "right" else (
                styles["center"] if col["align"] == "center" else styles["base"])
            if col["key"] == "name":
                text = "%s%s<br/><font size=\"6.6\" color=\"#6E6E73\">%s</font>" % (
                    rich(ko), ("<super>*</super>" if auto else ""), rich(local))
                line.append(Paragraph(text, st))
                continue
            line.append(Paragraph(rich(value), st))
        data.append(line)
    widths = [(130 if c["key"] == "name" else c["w"]) for c in COLUMNS]
    scale = 787.0 / sum(widths)
    widths = [w * scale for w in widths]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SECTION),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
        ("BOX", (0, 0), (-1, -1), 0.4, LINE),
    ]))
    return table


def render(report, out_path, cfg=None):
    ensure_fonts(cfg or report.get("cfg"))
    styles = _styles()
    h1 = ParagraphStyle("h1", fontName=FONT_BOLD, fontSize=26, leading=32, textColor=TEXT)
    eyebrow = ParagraphStyle("eb", fontName=FONT_NAME, fontSize=8.5, leading=12, textColor=ACCENT)
    lead = ParagraphStyle("lead", fontName=FONT_NAME, fontSize=10, leading=15, textColor=MUTED)
    h2 = ParagraphStyle("h2", fontName=FONT_BOLD, fontSize=13, leading=17, textColor=TEXT)
    small = ParagraphStyle("small", fontName=FONT_NAME, fontSize=8, leading=12, textColor=MUTED)
    body = ParagraphStyle("body", fontName=FONT_NAME, fontSize=8.6, leading=13, textColor=TEXT)

    doc = SimpleDocTemplate(out_path, pagesize=landscape(A4),
                            leftMargin=27, rightMargin=27, topMargin=26, bottomMargin=30,
                            title=report["title"], author=report["title"])

    story = []
    story.append(Spacer(1, 24))
    story.append(Paragraph("MONTHLY SCREEN · A-SHARES &amp; HONG KONG", eyebrow))
    story.append(Spacer(1, 10))
    story.append(Paragraph(rich(report["title"]), h1))
    story.append(Spacer(1, 8))
    story.append(Paragraph("기준 %s · A주 종가 %s · 홍콩 종가 %s"
                           % (report["run_at"], report["price_dates"].get("A") or "—",
                              report["price_dates"].get("HK") or "—"), lead))
    story.append(Spacer(1, 22))

    s = report["summary"]
    counts = {sec["key"]: sec["count"] for sec in report["sections"]}
    fx = report["fx"]
    fx_c = fx.get("CNY") or {}
    fx_h = fx.get("HKD") or {}
    total = sum(counts.values())
    stat_rows = [
        [Paragraph("최종 통과", styles["head"]), Paragraph("A주", styles["head"]),
         Paragraph("홍콩", styles["head"]), Paragraph("환율", styles["head"])],
        [Paragraph("<b>%d</b>종목" % total, body),
         Paragraph("금융 %d · 비금융 %d" % (counts.get("A_fin", 0), counts.get("A_nonfin", 0)), body),
         Paragraph("금융 %d · 비금융 %d" % (counts.get("HK_fin", 0), counts.get("HK_nonfin", 0)), body),
         Paragraph("CNY/KRW %.2f · HKD/KRW %.2f" % (fx_c.get("krw_per_unit") or 0, fx_h.get("krw_per_unit") or 0), body)],
    ]
    stat = Table(stat_rows, colWidths=[150, 220, 220, 190])
    stat.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SECTION),
        ("BOX", (0, 0), (-1, -1), 0.4, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(stat)
    story.append(Spacer(1, 12))
    story.append(Paragraph(rich("적용 조건 — " + conditions_text(report["cfg"])), body))
    story.append(Spacer(1, 4))
    story.append(Paragraph("시가총액은 최신 종가 × 총상장주식수로 계산했고 조건 판정도 이 값(원화 환산)을 기준으로 했습니다. "
                           "소스가 제공하는 시가총액은 참고 열로 함께 표시합니다.", small))
    story.append(Spacer(1, 4))
    story.append(Paragraph("각 표의 단위 — 시총·매출 현지통화는 억 단위, 원화는 억 원 단위. "
                           "부채비율은 금융주에 적용하지 않아 ‘—’로 표시합니다. "
                           "종목명은 한글명(첫 줄)과 현지어명(둘째 줄)을 함께 적었고, * 는 공식 한글명이 아니라 "
                           "한자 상용어 규칙으로 자동 음역한 표기입니다.", small))
    story.append(Spacer(1, 8))
    story.append(Paragraph("전체 %s종목을 조회해 시총·배당·부채·매출 조건을 차례로 적용했습니다."
                           % format(s["universe"]["A"] + s["universe"]["HK"], ","), small))

    for sec in report["sections"]:
        story.append(PageBreak())
        story.append(Paragraph(rich(sec["title"]), h2))
        story.append(Spacer(1, 3))
        story.append(Paragraph(rich("%s · %d종목" % (sec["desc"], sec["count"])), small))
        story.append(Spacer(1, 8))
        if not sec["rows"]:
            story.append(Paragraph("조건을 통과한 종목이 없습니다(0건).", body))
            continue
        story.append(_section_table(sec, styles))

    story.append(PageBreak())
    story.append(Paragraph("데이터 점검 및 기준", h2))
    story.append(Spacer(1, 8))
    labels = {"mktcap": "시가총액 미달", "dividend": "배당수익률 미달", "debt_over": "부채비율 초과",
              "debt_missing": "부채비율 데이터 없음", "revenue_below": "매출액 미달",
              "revenue_unknown_kept": "매출 판정 불가(통과 처리)", "fx_missing": "환율 없음"}
    lines = ["%s: %s건" % (labels.get(k, k), format(v, ","))
             for k, v in sorted(report["reasons"].items(), key=lambda kv: -kv[1])]
    story.append(Paragraph("제외 사유 — " + " · ".join(lines), body))
    story.append(Spacer(1, 6))
    miss = report["missing"]
    story.append(Paragraph("데이터 누락 — 부채비율 %s건 · 매출액 %s건 · 업종 %s건 · 배당 %s건"
                           % (format(miss.get("debt", 0), ","), format(miss.get("revenue", 0), ","),
                              format(miss.get("industry", 0), ","), format(miss.get("dividend", 0), ",")), body))
    story.append(Spacer(1, 14))
    story.append(Paragraph("정의", h2))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "· 배당수익률 = 지난 12개월 주당 현금배당(세전) 합계 ÷ 최신 종가. A주는 실제 지급된 배당 이력에서 계산했고, "
        "홍콩은 동방재산이 제공하는 TTM 배당수익률을 그대로 사용했습니다.<br/>"
        "· 부채비율 = 부채총계 ÷ 자본총계 × 100. 금융주(은행·증권·보험·기타 금융)는 이 조건을 적용하지 않습니다.<br/>"
        "· 매출액 = 최근 회계연도 연간 매출(A주 %s, 홍콩 종목별 최근 연차 보고서).<br/>"
        "· A주와 홍콩에 함께 상장된 기업은 각 시장 칸에 따로 표시합니다." %
        (report["meta"].get("a_fy") or "—"), small))
    story.append(Spacer(1, 12))
    story.append(Paragraph("데이터 출처", h2))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "· 시세·시가총액·상장주식수·업종: 동방재산(Eastmoney) 공개 API (주가 기준일 A주 %s / 홍콩 %s)<br/>"
        "· 재무제표: 동방재산 — A주 %s 분기, 홍콩 종목별 최근 보고서<br/>"
        "· 배당: 동방재산 배당 이력(A주) · 종목 지표(홍콩 TTM)<br/>"
        "· 한글 종목명: 네이버 증권 종목 마스터(api.stock.naver.com)<br/>"
        "· 환율: %s (%s)<br/>"
        "· 문서 서체: %s%s" %
        (report["price_dates"].get("A") or "—", report["price_dates"].get("HK") or "—",
         report["meta"].get("a_period") or "—", (fx_c.get("source") or "—"), (fx_c.get("date") or "—"),
         os.path.basename(str(FONT_INFO.get("regular") or "—")),
         (" (맑은 고딕 대체 폰트로 출력)" if FONT_INFO.get("substituted") else "")),
        small))
    story.append(Spacer(1, 12))
    story.append(Paragraph("한계", h2))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "· 종목명은 한글명(네이버 증권 종목 마스터 표기)을 먼저 적고 현지어명을 함께 병기했습니다. "
        "네이버 마스터에 없는 종목은 공식 명칭이 아니라 한자 상용어 규칙으로 자동 음역한 표기(* )이며, "
        "현지어명이 영문인 종목(CATL·BYD 등)은 한국에서도 영문 상호를 쓰므로 그대로 표시했습니다.<br/>"
        "· 홍콩 종목의 재무제표 표시통화는 소스가 제공하지 않아 액면가 통화와 상장유형으로 추정했습니다. "
        "달러 등 제3통화로 보고하는 기업은 원화 환산값이 실제와 다를 수 있습니다.<br/>"
        "· A+H 복수상장 기업의 A주 시가총액은 소스 관행대로 A주 가격에 총주식수(H주 포함)를 곱한 값입니다.<br/>"
        "· 공개 데이터 기반 정보 정리이며 투자 권유가 아닙니다. 투자 판단의 최종 확인은 각 거래소 공시를 참고하세요.",
        small))

    warnings = list(report["meta"].get("warnings") or []) + list(fx.get("_warnings") or []) \
        + list(FONT_INFO.get("warnings") or [])
    if warnings:
        story.append(Spacer(1, 12))
        story.append(Paragraph("확인이 필요한 사항", h2))
        story.append(Spacer(1, 6))
        story.append(Paragraph("<br/>".join("· " + esc(w) for w in warnings), small))

    def _footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont(FONT_NAME, 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(27, 16, report["title"] + " · " + report["run_date"])
        canvas.drawRightString(landscape(A4)[0] - 27, 16, "%d" % doc_.page)
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return out_path

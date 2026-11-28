# -*- coding: utf-8 -*-
"""프로그램 진입점.

사용법(윈도우):
  중국주식스크리닝.exe            → 브라우저로 결과 화면 열기(진행 상황 표시)
  python -m cn_screener.cli       → 같은 동작(파이썬 실행)
  python -m cn_screener.cli --no-browser --out D:\\보고서
"""
import argparse
import datetime as dt
import os
import sys
import time
import traceback
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import APP_NAME, __version__, config as cfgmod
from . import fx as fxmod
from . import markets_a, markets_hk, screen
from . import names_ko
from .em import Client, FetchError
from .report_common import eok
from . import report_html, report_pdf, report_xlsx

PRICE_INDEX = {"A": "1.000001", "HK": "100.HSI"}   # 상하이종합 / 항셍


# ----------------------------------------------------------------- 콘솔 유틸
def setup_console():
    """윈도우 한국어 콘솔(cp949)에서 한글이 깨지지 않게."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream is not None and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def log_line(message):
    text = str(message)
    try:
        print(text, flush=True)
    except Exception:
        try:
            enc = (getattr(sys.stdout, "encoding", None) or "utf-8")
            sys.stdout.write(text.encode(enc, "replace").decode(enc, "replace") + "\n")
            sys.stdout.flush()
        except Exception:
            pass


def show_error_box(message):
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, APP_NAME, 0x10)
        except Exception:
            pass


class Reporter(object):
    """콘솔 + 웹 진행 화면에 동시에 진행 상황을 보낸다."""

    def __init__(self, server=None, echo=True):
        self.server = server
        self.echo = echo
        self.lines = []

    def detail(self, message):
        """진행 단계는 그대로 두고 세부 로그만 남긴다."""
        self.lines.append("  " + str(message))
        if self.echo:
            log_line("  " + str(message))

    def __call__(self, stage=None, detail=None, pct=None):
        if stage:
            self.lines.append(stage + ("  " + detail if detail else ""))
            if self.echo:
                log_line("· " + stage + ((" — " + detail) if detail else ""))
        if self.server:
            self.server.update(stage=stage, detail=detail, pct=pct)


# ------------------------------------------------------------------ 데이터
def collect(cfg, progress):
    net = cfg["network"]
    cache_dir = None
    if net.get("cache_hours"):
        cache_dir = cfgmod.app_dir() / ".cache"
    client = Client(timeout=net["timeout"], retries=net["retries"],
                    cache_dir=cache_dir, cache_ttl=float(net.get("cache_hours") or 0) * 3600,
                    log=None, workers=net.get("workers", 6))
    today = dt.date.today()
    warnings = []
    meta = {"warnings": warnings, "a_period": None, "a_fy": None,
            "sources": ["동방재산(Eastmoney) 공개 API"], "requests": 0}

    progress("환율 확인", "CNY/KRW · HKD/KRW", 6)
    fx = fxmod.fetch_rates(client=client, log=progress.detail)
    for cur in ("CNY", "HKD"):
        if not fx.get(cur):
            raise FetchError("%s 환율을 받지 못해 원화 환산을 할 수 없습니다. "
                             "네트워크 연결을 확인한 뒤 다시 실행해 주세요." % cur)

    stocks = []
    price_dates = {}

    if cfg["markets"].get("a_share", True):
        progress("A주 종목 목록", "상하이·선전 전체", 12)
        a_rows = markets_a.fetch_universe(client, log=progress.detail)
        progress("A주 재무·매출·배당", "부채 · 매출 · 배당", 24)
        a_period = markets_a.latest_balance_period(client, today)
        a_fy = markets_a.latest_annual_period(client, today)
        meta["a_period"] = a_period
        meta["a_fy"] = a_fy
        with ThreadPoolExecutor(max_workers=4) as pool:
            f_bal = pool.submit(markets_a.fetch_balance, client, a_period)
            f_rev = pool.submit(markets_a.fetch_revenue, client, a_fy)
            f_div = pool.submit(markets_a.fetch_dividends, client,
                                today - dt.timedelta(days=int(cfg.get("dividend_window_days", 365))), today)
            f_px = pool.submit(client.last_trade_date, PRICE_INDEX["A"])
            balance, revenue, dividends = f_bal.result(), f_rev.result(), f_div.result()
            try:
                price_dates["A"] = f_px.result()
            except FetchError:
                price_dates["A"] = None
        for s in a_rows:
            b = balance.get(s["code"]) or {}
            r = revenue.get(s["code"]) or {}
            d = dividends.get(s["code"]) or {}
            s["debt"] = b.get("debt")
            s["debt_period"] = b.get("period") or ""
            s["revenue"] = r.get("revenue")
            s["revenue_fy"] = r.get("period") or ""
            s["revenue_currency"] = "CNY"
            s["div_yield"] = (d["ttm_ps"] / s["price"] * 100.0) if d.get("ttm_ps") and s.get("price") else None
            s["div_note"] = ("%d회 지급" % d["count"]) if d.get("count") else ""
            s["is_fin"] = markets_a.is_financial(s["industry"])
            stocks.append(s)
        progress("A주 정리", "%s종목" % format(len(a_rows), ","), 46)

    if cfg["markets"].get("hong_kong", True):
        progress("홍콩 종목 목록", "홍콩 전체", 52)
        hk_rows = markets_hk.fetch_universe(client, log=progress.detail)
        progress("홍콩 배당·재무·매출", "TTM 배당 · 부채 · 매출", 64)
        with ThreadPoolExecutor(max_workers=5) as pool:
            f_div = pool.submit(markets_hk.fetch_dividend_rates, client)
            f_bal = pool.submit(markets_hk.fetch_balance, client, today)
            f_rev = pool.submit(markets_hk.fetch_revenue, client, today)
            f_type = pool.submit(markets_hk.fetch_security_types, client)
            f_px = pool.submit(client.last_trade_date, PRICE_INDEX["HK"])
            hk_div, hk_balance, hk_revenue = f_div.result(), f_bal.result(), f_rev.result()
            sec_types = f_type.result()
            try:
                price_dates["HK"] = f_px.result()
            except FetchError:
                price_dates["HK"] = None
        for s in hk_rows:
            x = hk_div.get(s["code"]) or {}
            b = hk_balance.get(s["code"]) or {}
            r = hk_revenue.get(s["code"]) or {}
            s["debt"] = b.get("debt")
            s["debt_period"] = b.get("period") or ""
            s["revenue"] = r.get("revenue")
            s["revenue_fy"] = r.get("period") or ""
            s["div_yield"] = x.get("div_yield")
            s["div_period"] = x.get("period") or ""
            s["div_note"] = ""
            s["is_fin"] = markets_hk.is_financial(s["industry"])
            s["report_currency"] = (sec_types.get(s["code"]) or {}).get("currency") or "HKD"
            s["revenue_currency"] = s["report_currency"]
            stocks.append(s)
        progress("홍콩 정리", "%s종목" % format(len(hk_rows), ","), 88)

    meta["requests"] = client.requests
    # 기준일 확인
    for market, label in (("A", "A주"), ("HK", "홍콩")):
        date_text = price_dates.get(market)
        if not date_text:
            warnings.append("%s 종가 기준일을 확인하지 못했습니다." % label)
            continue
        try:
            gap = (today - dt.date.fromisoformat(date_text)).days
        except ValueError:
            gap = 0
        if gap >= 4:
            warnings.append("%s 최신 종가가 %s자입니다(오늘 %s, 휴장 또는 장 마감 전)."
                            % (label, date_text, today.isoformat()))
    if dt.datetime.now().hour < 15 and today.weekday() < 5:
        warnings.append("실행 시각이 장중입니다. 종가는 직전 거래일 종가일 수 있습니다.")

    return stocks, fx, meta, price_dates


# ------------------------------------------------------------------ 리포트
def build_report(cfg, stocks, fx, meta, price_dates, today, progress=None):
    result = screen.evaluate(stocks, cfg, fx)
    for sec in result["sections"]:
        for row in sec["rows"]:
            row.setdefault("debt_applied", not row.get("is_fin"))
    # 한글 종목명(네이버 증권 마스터 → 없으면 한자 규칙 자동 음역)
    try:
        if progress:
            progress("한글 종목명", "네이버 증권 마스터 · 규칙 음역", 91)
        cache_dir = cfgmod.app_dir() / ".cache"
        name_stats = names_ko.attach(result["rows"], log=(progress.detail if progress else None),
                                     cache_dir=cache_dir,
                                     workers=int(cfg["network"].get("workers", 6)) + 2)
    except Exception as exc:  # 이름을 못 붙여도 보고서는 만든다
        name_stats = {"total": len(result["rows"]), "official": 0, "official_en": 0,
                      "auto": 0, "none": len(result["rows"]), "error": str(exc)}
        meta.setdefault("warnings", []).append("한글 종목명을 붙이지 못했습니다: %s" % exc)
    if name_stats.get("none"):
        meta.setdefault("warnings", []).append(
            "한글명을 표시하지 못한 종목 %d건(현지어로 표시)." % name_stats["none"])
    stamp = today.isoformat()
    label = str((cfg.get("output") or {}).get("label") or "").strip()
    base = "중국주식_월간스크리닝%s_%s" % (("_" + label) if label else "", stamp)
    return {
        "title": APP_NAME,
        "version": __version__,
        "run_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "run_date": stamp,
        "price_dates": price_dates,
        "fx": fx,
        "cfg": cfg,
        "summary": {"universe": result["universe"], "passed_mv": result["passed_mv"],
                    "passed_div": result["passed_div"]},
        "reasons": result["reasons"],
        "missing": result["missing"],
        "sections": result["sections"],
        "meta": meta,
        "names": name_stats,
        "file_names": {"html": (base + ".html") if label else "index.html",
                       "xlsx": base + ".xlsx", "pdf": base + ".pdf"},
    }


def write_outputs(cfg, report, progress):
    out_dir = cfgmod.report_root(cfg)
    if cfg["output"].get("date_folder", True):
        out_dir = out_dir / report["run_date"]
    out_dir.mkdir(parents=True, exist_ok=True)
    names = report["file_names"]
    progress("보고서 작성", "엑셀 · PDF · 화면", 92)
    report_xlsx.render(report, str(out_dir / names["xlsx"]))
    progress("보고서 작성", "PDF", 96)
    report_pdf.render(report, str(out_dir / names["pdf"]), cfg)
    report_html.render(report, str(out_dir / names["html"]))
    return out_dir


def print_summary(report):
    counts = {sec["key"]: sec["count"] for sec in report["sections"]}
    log_line("")
    log_line("  최종 통과: %s종목" % format(sum(counts.values()), ","))
    log_line("   · A주 금융 %d / A주 비금융 %d" % (counts.get("A_fin", 0), counts.get("A_nonfin", 0)))
    log_line("   · 홍콩 금융 %d / 홍콩 비금융 %d" % (counts.get("HK_fin", 0), counts.get("HK_nonfin", 0)))
    fx = report["fx"]
    log_line("  환율: CNY/KRW %.2f · HKD/KRW %.2f (%s)" % (
        (fx.get("CNY") or {}).get("krw_per_unit", 0), (fx.get("HKD") or {}).get("krw_per_unit", 0),
        (fx.get("CNY") or {}).get("source", "")))
    names = report.get("names") or {}
    if names.get("total"):
        log_line("  한글명: %d/%d종목 (네이버 공식 %d · 자동 음역 %d · 없음 %d)" % (
            names["total"] - names.get("none", 0), names["total"],
            names.get("official", 0) + names.get("official_en", 0),
            names.get("auto", 0), names.get("none", 0)))


# -------------------------------------------------------------------- main
def parse_args(argv):
    p = argparse.ArgumentParser(prog="cn-screener", description=APP_NAME)
    p.add_argument("--config", help="config.json 경로")
    p.add_argument("--out", help="보고서를 만들 폴더")
    p.add_argument("--no-browser", action="store_true", help="브라우저를 열지 않는다")
    p.add_argument("--static", action="store_true", help="진행 화면 없이 HTML 파일을 바로 연다")
    p.add_argument("--quiet", action="store_true", help="콘솔 출력 최소화")
    p.add_argument("--dump-data", help="수집한 원천 데이터를 JSON으로 저장(개발/재작성용)")
    p.add_argument("--from-data", help="저장한 JSON으로 네트워크 없이 보고서만 다시 만든다")
    p.add_argument("--label", help="산출물 파일명에 붙일 꼬리표(예: 최종 → 중국주식_월간스크리닝_최종_2026-11-28.pdf)")
    p.add_argument("--version", action="version", version="%s %s" % (APP_NAME, __version__))
    return p.parse_args(argv)


def run(cfg, args):
    reporter = Reporter(echo=not getattr(args, "quiet", False))
    today = dt.date.today()
    server = None
    started = time.time()

    if not args.static and not args.no_browser:
        try:
            from .ui import ProgressServer
            server = ProgressServer(APP_NAME, watch_path=cfgmod.app_dir() / "watchlist.json").start()
            reporter.server = server
            webbrowser.open(server.url)
        except Exception:
            server = None

    if server:
        reporter("시작", "데이터를 받아오는 중입니다", 3)
    log_line("")
    log_line("  %s  v%s" % (APP_NAME, __version__))
    log_line("  실행 %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    try:
        if args.from_data:
            import json
            with open(args.from_data, "r", encoding="utf-8") as f:
                dump = json.load(f)
            stocks, fx, meta, price_dates = dump["stocks"], dump["fx"], dump["meta"], dump["price_dates"]
            reporter("저장된 데이터 사용", args.from_data, 60)
        else:
            stocks, fx, meta, price_dates = collect(cfg, reporter)
        if args.dump_data:
            import json
            with open(args.dump_data, "w", encoding="utf-8") as f:
                json.dump({"stocks": stocks, "fx": fx, "meta": meta, "price_dates": price_dates},
                          f, ensure_ascii=False)
            log_line("  데이터 저장: %s" % args.dump_data)
        reporter("조건 필터", "시총 · 배당 · 부채 · 매출", 90)
        report = build_report(cfg, stocks, fx, meta, price_dates, today, progress=reporter)
        out_dir = write_outputs(cfg, report, reporter)
        report["out_dir"] = str(out_dir)
        report["elapsed"] = round(time.time() - started, 1)

        # 실행 로그 저장
        try:
            (out_dir / "run.log").write_text("\n".join(reporter.lines), encoding="utf-8")
        except Exception:
            pass

        if reporter.echo:
            print_summary(report)
        log_line("")
        log_line("  보고서 폴더: %s" % out_dir)
        log_line("   · 화면  %s" % report["file_names"]["html"])
        log_line("   · 엑셀  %s" % report["file_names"]["xlsx"])
        log_line("   · PDF   %s" % report["file_names"]["pdf"])
        log_line("  소요 %.1f초" % report["elapsed"])

        if server:
            server.finish(out_dir, report["file_names"]["html"])
            server.wait(idle_seconds=int(cfg["output"].get("ui_idle_seconds", 240)))
        elif not args.no_browser and cfg["output"].get("open_browser", True):
            webbrowser.open((out_dir / report["file_names"]["html"]).as_uri())
        if cfg["output"].get("open_folder") and os.name == "nt":
            try:
                os.startfile(str(out_dir))  # noqa: S606
            except Exception:
                pass
        return 0
    except Exception as exc:  # noqa: BLE001
        detail = "%s: %s" % (type(exc).__name__, exc)
        log_line("")
        log_line("  [오류] " + detail)
        tb = traceback.format_exc()
        log_line(tb)
        try:
            root = cfgmod.report_root(cfg) / today.isoformat()
            root.mkdir(parents=True, exist_ok=True)
            (root / "error.log").write_text(tb, encoding="utf-8")
        except Exception:
            pass
        if server:
            server.error(detail)
            server.wait(idle_seconds=600)
        else:
            show_error_box("실행 중 오류가 발생했습니다.\n\n%s\n\n네트워크 연결과 config.json을 확인한 뒤 다시 실행해 주세요." % detail)
        return 1


def main(argv=None):
    setup_console()
    args = parse_args(argv if argv is not None else sys.argv[1:])
    cfg = cfgmod.load_config(args.config)
    if args.out:
        cfg["output"]["dir"] = args.out
    if args.label:
        cfg["output"]["label"] = args.label
    return run(cfg, args)

if __name__ == "__main__":
    sys.exit(main())

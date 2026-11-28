"""설정 로딩.

설정은 프로그램 폴더의 `config.json` 하나로 관리한다(PyYAML 없이 표준 라이브러리만 사용).
exe로 묶으면 exe가 있는 폴더의 config.json을 읽고, 없으면 기본값을 쓴다.
"""
import copy
import json
import os
import sys
from pathlib import Path

APP_NAME = "중국 주식 월간 스크리닝"

# 기본 조건 (2026-11-28 사용자 확정)
DEFAULTS = {
    "filters": {
        # 시가총액: 최신 종가 기준, 원화 환산액
        "min_market_cap_krw": 500_000_000_000,
        # 배당수익률: 지난 12개월 지급 배당 / 최신 종가
        "min_dividend_yield_pct": 3.0,
        # 부채비율: 부채총계 / 자본총계
        "max_debt_ratio_pct": 100.0,
        # 금융주는 부채비율 조건을 적용하지 않는다
        "apply_debt_ratio_to_financials": False,
        # 매출액: 최근 회계연도 연간 매출, 원화 환산액
        "min_revenue_krw": 200_000_000_000,
        # 매출액 데이터가 없어 판정할 수 없는 종목 처리
        #   "keep"   = 필터를 통과시키고 '판정 불가'로 표시 (권장/기본)
        #   "drop"   = 필터에서 제외
        "revenue_unknown": "keep",
        # 업종 정보가 없어 금융/비금융을 판별할 수 없는 종목 처리
        #   "nonfinancial" = 비금융으로 보고 부채비율 조건 적용 (기본)
        #   "financial"    = 금융으로 보고 부채비율 조건 제외
        "industry_unknown": "nonfinancial",
    },
    "dividend_window_days": 365,
    "markets": {
        "a_share": True,        # 상하이 · 선전 본토 A주
        "hong_kong": True,      # 홍콩 상장주(H주 포함)
    },
    "output": {
        # 리포트를 만들 폴더(프로그램 폴더 기준 상대 경로)
        "dir": "reports",
        # 실행 후 결과 페이지를 기본 브라우저로 연다
        "open_browser": True,
        # 보고서 폴더를 탐색기로 연다(run.bat에서도 수행)
        "open_folder": False,
        # HTML 안에 날짜별 폴더 하위 링크를 건다
        "date_folder": True,
        # 진행 화면(브라우저)을 보고 닫은 뒤 스스로 종료하기까지 기다리는 시간(초)
        "ui_idle_seconds": 120,
        # 산출물 파일명에 붙일 꼬리표(빈 값이면 미적용). 예: "최종" → 중국주식_월간스크리닝_최종_2026-11-28.pdf
        "label": "",
    },
    "network": {
        "timeout": 45,
        "retries": 3,
        "workers": 6,
        # 디버깅/재실행용 캐시(시간 단위). 0이면 사용 안 함
        "cache_hours": 0,
    },
    "pdf": {
        # 윈도우 기본 '맑은 고딕'. 없으면 프로그램이 대체 폰트를 찾는다.
        "font_path": "",
        "bold_font_path": "",
    },
}


def app_dir() -> Path:
    """프로그램이 놓인 폴더. (exe면 exe 폴더, 소스면 프로젝트 폴더)"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_path(name: str) -> Path:
    """PyInstaller onefile 번들 내부 리소스 경로."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / name
    return app_dir() / name


def _deep_update(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_update(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path=None):
    """config.json을 읽고 기본값과 합친다."""
    if path is None:
        for candidate in (app_dir() / "config.json", resource_path("config.json")):
            if candidate.exists():
                path = candidate
                break
    cfg = copy.deepcopy(DEFAULTS)
    if path and Path(path).exists():
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                user_cfg = json.load(f)
            cfg = _deep_update(cfg, user_cfg)
            cfg["_config_path"] = str(path)
        except Exception as exc:  # 설정이 깨져도 실행은 계속한다
            cfg["_config_error"] = "config.json 읽기 실패: %s" % exc
    cfg.setdefault("_config_path", "")
    return cfg


def report_root(cfg) -> Path:
    out = Path(cfg["output"]["dir"])
    if not out.is_absolute():
        out = app_dir() / out
    return out

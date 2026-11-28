"""원화 환율 조회.

무료·키 불필요 소스를 순서대로 시도한다.
1) manana.kr (한국, 원/현지통화 고시)  2) frankfurter.app (ECB 기반)  3) open.er-api.com
환율을 하나도 받지 못하면 임의 가정하지 않고 예외를 던진다(보고서에도 실패로 남는다).
"""
from .net import FetchError, http_json

SOURCES = ("manana.kr", "frankfurter.app", "open.er-api.com")


def _manana(currency, client):
    data = client.get("https://api.manana.kr/exchange/rate/KRW/%s.json" % currency)
    if isinstance(data, list) and data:
        item = data[0]
        rate = float(item.get("rate"))
        if rate > 0:
            return {"krw_per_unit": rate, "date": str(item.get("date", ""))[:10],
                    "source": "manana.kr"}
    raise FetchError("manana.kr 응답 형식 오류")


def _frankfurter(currency, client):
    data = client.get("https://api.frankfurter.app/latest",
                      {"from": currency, "to": "KRW"})
    rate = float(((data or {}).get("rates") or {}).get("KRW") or 0)
    if rate > 0:
        return {"krw_per_unit": rate, "date": (data or {}).get("date", ""),
                "source": "frankfurter.app"}
    raise FetchError("frankfurter 응답에 KRW 없음")


def _erapi(currency, client):
    data = client.get("https://open.er-api.com/v6/latest/%s" % currency)
    rate = float(((data or {}).get("rates") or {}).get("KRW") or 0)
    if rate > 0:
        stamp = (data or {}).get("time_last_update_utc", "")
        return {"krw_per_unit": rate, "date": stamp, "source": "open.er-api.com"}
    raise FetchError("open.er-api.com 응답에 KRW 없음")


_FUNCS = {"manana.kr": _manana, "frankfurter.app": _frankfurter, "open.er-api.com": _erapi}


def fetch_rates(currencies=("CNY", "HKD"), client=None, log=None):
    """{'CNY': {'krw_per_unit':..,'date':..,'source':..}, 'HKD': {...}, '_warnings': [...]}"""
    result = {"_warnings": []}
    for cur in currencies:
        got = None
        errors = []
        for name in SOURCES:
            try:
                got = _FUNCS[name](cur, client)
                break
            except Exception as exc:  # noqa: BLE001
                errors.append("%s:%s" % (name, exc))
        if got:
            result[cur] = got
            if log:
                log("  · 환율 %s/KRW %.4f (%s, %s)" % (cur, got["krw_per_unit"], got["source"], got["date"]))
        else:
            result[cur] = None
            result["_warnings"].append("%s 환율을 받지 못했습니다 (%s)" % (cur, "; ".join(errors)))
            if log:
                log("  ! 환율 실패 %s" % cur)
    # 교차 확인: 두 소스가 크게 다르면 경고만 남긴다
    for cur in currencies:
        try:
            a = _manana(cur, client)["krw_per_unit"]
            b = _frankfurter(cur, client)["krw_per_unit"]
            if a and b and abs(a - b) / b > 0.03:
                result["_warnings"].append(
                    "%s 환율 소스 간 차이 %.1f%% (manana %.2f / frankfurter %.2f)" % (cur, abs(a - b) / b * 100, a, b))
        except Exception:
            pass
    return result

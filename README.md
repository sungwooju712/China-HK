# 중국·홍콩 주식 월간 스크리닝

[![윈도우 EXE 빌드](https://github.com/sungwooju712/China-HK/actions/workflows/build-windows.yml/badge.svg)](https://github.com/sungwooju712/China-HK/actions/workflows/build-windows.yml)

중국 본토 A주(상하이·선전)와 홍콩 상장주를 매달 한 번, 정해진 조건으로 걸러
**브라우저 화면 · 엑셀 · PDF** 세 가지 보고서로 만들어 주는 프로그램입니다.

- 저장소: https://github.com/sungwooju712/China-HK
- 만든 사람: 주성우 님 (DONK, Inc.)
- 기준 조건 확정: 2026-11-28
- 사용 데이터: 동방재산(Eastmoney) 공개 API + 무료 환율 API (가입·유료 결제·API 키 없음)
- 실행 환경: 윈도우 (내려받은 exe) 또는 파이썬 3.9 이상 (소스 실행)

---

## 1. 조건

| 항목 | 기준 |
|---|---|
| 시장 | 중국 본토 A주 + 홍콩 상장주 (보고서에서 **A주 / 홍콩을 따로 구분**) |
| 시가총액 | **최신 종가 × 상장주식수**를 원화로 환산해 **5,000억 원 이상** |
| 배당수익률 | **3% 이상** (지난 12개월 지급 배당 기준) |
| 부채비율 | **100% 이하** — **금융주는 이 조건을 적용하지 않음** |
| 매출액 | 최근 회계연도 연간 매출이 **원화 2,000억 원 이상** |
| 보고서 구성 | A주 금융 / A주 비금융 / 홍콩 금융 / 홍콩 비금융 **네 칸** |
| 주기 | 매월 1회 |

조건은 `config.json`에서 숫자만 바꿔 조정할 수 있습니다(아래 4번).

---

## 2. 실행 방법

### 방법 A — 내려받은 exe 실행 (윈도우, 권장)

1. 이 저장소의 **[Releases](../../releases)** 에서 최신 `cn-market-screener-windows.zip` 을 내려받아 압축을 풉니다.
2. `중국주식스크리닝.exe` 와 `config.json` 을 원하는 폴더(예: `D:\중국주식`)에 **함께** 둡니다.
3. `중국주식스크리닝.exe` 를 **더블클릭**합니다.
4. 잠시 기다리면 브라우저가 열리고 진행 상황이 표시되다가, 끝나면 결과 화면이 뜹니다.
5. 결과 파일은 exe 옆의 `reports\2026-11-28\` 폴더에 저장됩니다.

> - exe는 콘솔 창 없이 동작합니다. 문제가 생기면 브라우저에 안내가 뜨고,
>   `reports\<날짜>\error.log` 에 자세한 원인이 남습니다.
> - 보고서 탭을 닫으면 2분 안에, 열어 두면 계속 살아 있습니다(창을 닫으면 저절로 종료).
> - 서명이 없는 exe라 처음 실행할 때 윈도우 SmartScreen 경고가 나올 수 있습니다.
>   **추가 정보 → 실행** 을 누르면 됩니다.
> - Releases에 아직 exe가 없으면 아래 5번 방법으로 한 번 빌드하면 됩니다.

### 방법 B — 파이썬 소스로 실행

```bat
git clone https://github.com/sungwooju712/China-HK.git
cd China-HK
```

1. 파이썬 3.9 이상을 설치합니다 → 설치 첫 화면에서 **“Add python.exe to PATH”** 를 반드시 체크
2. 이 폴더에서 **`run.bat` 더블클릭**
   - 처음 실행할 때 필요한 패키지(`reportlab`, `openpyxl`)를 자동으로 설치합니다(1~2분).
3. 콘솔에 진행 상황이 표시되고, 끝나면 브라우저 결과 화면과 `reports` 폴더가 열립니다.

명령줄에서 직접 실행할 수도 있습니다.

```bat
python -m pip install -r requirements.txt
python -m cn_screener.cli
python -m cn_screener.cli --no-browser --static        :: 브라우저 없이 파일만 생성
python -m cn_screener.cli --out "D:\보고서"             :: 저장 위치 변경
python -m cn_screener.cli --from-data _data.json        :: 저장해 둔 데이터로 보고서만 재생성
```

---

## 3. 결과물

실행하면 `reports\<실행날짜>\` 폴더에 아래 파일이 만들어집니다.

| 파일 | 내용 |
|---|---|
| `index.html` | 결과 화면(브라우저). 상단에 엑셀·PDF 내려받기 버튼 |
| `중국주식_월간스크리닝_YYYY-MM-DD.xlsx` | 시트: 요약 / A주-금융 / A주-비금융 / 홍콩-금융 / 홍콩-비금융 |
| `중국주식_월간스크리닝_YYYY-MM-DD.pdf` | 표지 + 요약 + 네 칸 표 + 데이터 점검·정의·출처 |
| `run.log` / `error.log` | 실행 기록 / 오류 기록 |

표의 열은 다음과 같습니다.

- **종목명(현지어)·티커·업종**
- **시총·현지(억)** = 최신 종가 × 상장주식수 (현지통화, 억 단위)
- **시총·원화(억)** = 위 값을 환율로 환산한 원화 금액 (조건 판정 기준)
- **시총·소스(억)** = 데이터 제공처가 계산해 주는 시가총액(참고용)
- **배당(%)** = 지난 12개월 주당 현금배당 ÷ 최신 종가
- **부채(%)** = 부채총계 ÷ 자본총계 (금융주는 조건 미적용, 값은 표시)
- **매출·현지(억)·매출·원화(억)·회계연도**
- **재무기준일 · 비고**

### 데이터와 정의

| 항목 | 출처 | 정의 |
|---|---|---|
| 시세·시가총액·상장주식수·업종 | 동방재산 API | 총상장주식수 × 최신 종가. A+H 복수상장 기업은 A주 가격으로 총주식수를 평가(제공처 관행) |
| A주 배당 | 동방재산 배당 이력 | 최근 12개월 안에 실제 지급된 현금배당(세전) 합계 |
| 홍콩 배당 | 동방재산 종목 지표 | 제공처의 TTM 배당수익률(%) |
| 부채비율 | 동방재산 재무제표 | A주는 최근 분기, 홍콩은 종목별 최근 보고서 |
| 매출액 | 동방재산 재무제표 | A주는 최근 회계연도(연간), 홍콩은 종목별 최근 연차 보고서 |
| 환율 | manana.kr → frankfurter → open.er-api | CNY/KRW, HKD/KRW. 실패 시 임의 가정하지 않고 오류로 알림 |
| 금융주 판별 | 업종명 | 은행·증권·보험·기타(다원)금융·신탁 등 |

**알려진 한계**

- 홍콩 종목의 재무제표 표시통화는 데이터에 없어 액면가 통화·상장유형으로 추정합니다.
  달러(USD) 등 제3통화로 보고하는 기업(예: HSBC)은 매출의 원화 환산값이 실제와 다를 수 있습니다.
- A주와 홍콩에 함께 상장된 기업은 **각 시장 칸에 따로** 표시되므로 같은 회사가 두 번 나올 수 있습니다.
- 업종 정보가 없는 종목은 비금융으로 보고 부채비율 조건을 적용합니다(비고에 표시).
- 부채비율 데이터가 없는 비금융 종목은 판정할 수 없어 제외하며, 건수를 보고서에 적습니다.
  (매출액이 없는 종목은 “매출 판정 불가”로 표시하고 통과시킵니다.)
- 공개 데이터를 정리한 자료이며 **투자 권유가 아닙니다**.

---

## 4. 조건 바꾸기 — `config.json`

exe(또는 `run.bat`)와 같은 폴더의 `config.json`을 메모장으로 열어 숫자만 고치면 됩니다.

```json
{
  "filters": {
    "min_market_cap_krw": 500000000000,     // 5,000억 원
    "min_dividend_yield_pct": 3.0,          // 3%
    "max_debt_ratio_pct": 100.0,            // 100%
    "apply_debt_ratio_to_financials": false, // 금융주는 부채비율 조건 제외
    "min_revenue_krw": 200000000000,        // 2,000억 원 (null이면 매출 조건 적용 안 함)
    "revenue_unknown": "keep",              // 매출 데이터 없는 종목: keep(통과) / drop(제외)
    "debt_unknown": "drop",                 // 부채 데이터 없는 종목: drop(제외) / keep(통과)
    "industry_unknown": "nonfinancial"      // 업종 미분류 처리: nonfinancial / financial
  },
  "output": { "dir": "reports", "open_browser": true, "date_folder": true },
  "network": { "timeout": 45, "retries": 3, "cache_hours": 0 }
}
```

- 금액은 **원 단위**로 적습니다(5,000억 → `500000000000`).
- `"cache_hours": 12` 로 두면 같은 날 다시 실행할 때 API를 다시 부르지 않아 훨씬 빠릅니다.
  (매월 실행에서는 `0` 권장 — 항상 최신 데이터를 받습니다.)
- 파일이 깨져도 프로그램은 기본값으로 실행됩니다.

---

## 5. 윈도우 exe 빌드

> 이 프로그램은 리눅스 서버에서 개발·검증되었습니다. **`.exe`는 윈도우에서만 빌드할 수 있어**
> 아래 두 방법 중 하나로 만드셔야 합니다(리눅스에서 윈도우용 exe를 교차 빌드하는 것은 지원되지 않습니다).

### 방법 1 — GitHub Actions (윈도우 PC 없이, 권장)

`.github/workflows/build-windows.yml` 워크플로가 빌드를 대신 해 줍니다.

1. https://github.com/sungwooju712/China-HK/actions → **윈도우 EXE 빌드** → **Run workflow**
2. 2~5분 뒤 실행 결과 페이지 아래 **Artifacts** 에서 `cn-market-screener-windows.zip` 다운로드
   → 압축을 풀면 `중국주식스크리닝.exe` 와 `config.json`
3. (선택) 태그를 push 하면 Release에도 자동 첨부됩니다.

   ```bat
   git tag v1.0.0
   git push origin v1.0.0
   ```

### 방법 2 — 내 PC에서 빌드 (`build_exe.bat`)

1. 파이썬 3.9 이상 설치(PATH 체크)
2. 이 폴더에서 **`build_exe.bat` 더블클릭**
3. 2~5분 뒤 `dist\중국주식스크리닝.exe` 생성 → 이 파일 하나만 복사해 쓰면 됩니다.

---

## 6. 매월 자동 실행 (선택)

**윈도우 작업 스케줄러**에 등록하면 매월 1일 아침에 자동으로 보고서가 만들어집니다.

1. `작업 스케줄러` 실행 → `기본 작업 만들기`
2. 트리거: `매월`, 1일, 오전 9시
3. 동작: `프로그램 시작`
   - 프로그램: `D:\중국주식\중국주식스크리닝.exe`
   - 시작 위치: `D:\중국주식`
4. (선택) 결과를 메일로 받으려면 별도 메일 발송 단계가 필요합니다.

> 장 시작 전에 돌리면 전일 종가 기준으로 계산됩니다. 보고서 첫머리에 종가 기준일이 표시됩니다.

---

## 7. 폴더 구성

```
cn-market-screener/
├─ run.bat                   파이썬 실행용
├─ build_exe.bat             exe 빌드용(내 PC에서)
├─ cn-screener.spec          PyInstaller 스펙
├─ app_entry.py              exe 진입점
├─ config.json               조건 설정
├─ requirements.txt
├─ README.md
├─ .github/workflows/build-windows.yml   윈도우 exe 자동 빌드
├─ cn_screener/              프로그램 본체
│   ├─ cli.py                실행·진행 표시·결과 저장
│   ├─ ui.py                 브라우저 진행 화면(로컬 127.0.0.1)
│   ├─ markets_a.py          A주 데이터
│   ├─ markets_hk.py         홍콩 데이터
│   ├─ screen.py             조건 필터·네 칸 분류
│   ├─ report_html.py        결과 화면
│   ├─ report_xlsx.py        엑셀
│   ├─ report_pdf.py         PDF
│   ├─ fx.py                 환율
│   └─ em.py, net.py, config.py, report_common.py
└─ reports/                  결과물(날짜별 폴더, 저장소에는 올리지 않음)
```

---

## 8. 자주 나는 오류와 해결

| 증상 | 원인 | 해결 |
|---|---|---|
| `[안내] 파이썬이 설치되어 있지 않습니다` | PATH 미설정 | 파이썬 재설치 시 “Add python.exe to PATH” 체크, 또는 exe 사용 |
| `pip install` 실패 | 인터넷·회사 프록시 | 사내망이면 프록시 설정(`set HTTPS_PROXY=...`) 후 재실행 |
| `환율을 받지 못해…` | 환율 사이트 일시 차단 | 잠시 후 재실행. 계속되면 방화벽에서 `manana.kr`, `frankfurter.app` 허용 |
| 실행 후 화면이 안 열림 | 브라우저 차단 | `reports\<날짜>\index.html` 을 직접 열기 |
| 한글이 `???` 로 보임 | 콘솔 인코딩 | `run.bat` 사용(내부에서 `chcp 65001` 실행). exe는 해당 없음 |
| PDF 글자가 네모(□) | 한글 폰트 없음 | 윈도우 기본 `맑은 고딕` 을 씁니다. 없으면 `config.json`의 `pdf.font_path` 에 폰트 경로 지정 |
| 결과가 0종목 | 조건이 너무 빡빡 | `config.json`에서 기준 완화 |
| 실행이 느림(3~5분) | 전체 종목 조회 | 정상입니다(약 8,000종목). `cache_hours` 를 12로 두면 재실행이 빨라집니다 |
| `error.log` 확인 | 네트워크 오류 | 파일 안의 메시지를 그대로 보내 주세요 |

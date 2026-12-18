# tts_usage.py - 읽기(Google Cloud TTS) 이번 달 사용량 세기 · 세 곳(Paseo·이 앱·크롬 확장) 요금 브리지
#
# 왜 (2026-11-01 리규형님 지시 — Claude State Bar 대화에서, peer_mail 188410e0):
#   Paseo 상태바 플러그인 · 이 앱 · 크롬 읽기 확장 셋이 같은 Google 결제 계정(프로젝트 yeogiaen)의 Cloud TTS 를 쓴다.
#   무료분은 결제 계정 단위라 셋이 나눠 쓴다(Chirp 3 HD 월 100만 자, 넘으면 100만 자당 30달러 — 10월 약 8.6만 원).
#   리규형님 계획: Chirp 3 HD(Zephyr)로 쓰다가 무료분을 다 쓰기 전에 WaveNet A(100만 자당 4달러)로 바꾼다.
#   그 판단에 세 곳 합계가 필요해 이 앱이 한 화면에 모아 보인다(설정 창 "읽기 사용량" — whisperer.show_usage_dialog).
#
# 세는 법 = Paseo 와 같게(server/presentation/tts.ts countUsage, 11-01):
#   - 성공한 요청(예외 없이 돌아온 synthesize_speech)에 실제로 보낸 input 의 text 또는 markup 글자 수.
#     공백·줄바꿈·쉼 표지까지, 코드 포인트로 센다(Python len — 이모지 1자). 실패한 요청은 안 센다.
#     markup 이 400 으로 거절돼 평문으로 다시 보낸 경우는 평문만 센다. 미리 듣기도 센다.
#   - 종류 키: chirp3hd · wavenet (그 밖의 목소리는 종류 이름 소문자 — neural2·standard. 섞이지 않게 따로 쌓기만 한다)
#   - 달 키: Google 결제 달 = 미국 태평양 시간 "YYYY-MM"(billing_month). 2026-11 은 한국 시각 11-01 16:00 부터.
#   - 기록 모양: {"v":1,"months":{"2026-11":{"chirp3hd":12345,"wavenet":0}}} — 13달만 남김, 임시 파일에 쓰고 이름 바꾸기.
#
# 키별 칸 (2026-11-12 Claude State Bar 요청 peer_mail bf23afd1 — Paseo 가 11-12 부터 Google 키마다 따로 센다):
#   - 기록에 "keys":{"<id>":{"tail":"<키 끝 4글자>","months":{"2026-11":{"chirp3hd":N}}}} 칸을 더한다. months(종류별 합)는 그대로.
#     id = 키(앞뒤 공백 뗌)를 UTF-8 sha256 → 16진수 앞 12글자(key_mark — Paseo usageKeyMark 와 같은 계산). 키 값은 안 쓴다.
#   - 성공한 요청마다 months 와 같은 글자 수를 그 요청에 쓴 키 칸에 더한다. 키 칸마다 자기 달 중 최근 13개(Paseo pruneMonths).
#   - 키 칸이 없는 파일(옛 판)은 키 칸을 처음 만들 때 이번 달 몫을 지금 키로 옮긴다(지난달은 그대로 — Paseo adoptKeys 와 같게).
#     Paseo 는 키 칸이 있는 파일은 키 칸만 읽으므로(tts.ts keyedMonthCounts), 안 옮기면 이번 달 앞 몫이 Paseo 합계에서 빠진다.
#   - 크롬 확장 몫(tts-usage-extension.json)은 확장이 보낸 keys 를 그 설치(sources[source]) 칸에 그대로 둔다.
#   - 이 앱의 알약·사용량 창은 키별로 나누지 않는다(요청 범위 밖 — 나눌지는 리규형님 몫).
#
# 세 곳 모으기:
#   - Paseo 몫: Paseo PC 데몬이 5분마다 내보내는 파일(PC·서버 셋·직원 데몬 합) — PASEO_USAGE_ALL_PATH. 읽기만 한다.
#   - 크롬 확장 몫: 확장이 셀 때마다 자기 누적값을 이 앱의 받는 창구로 보낸다(UsageReceiver, 127.0.0.1:51888 TCP,
#     POST /v1/tts-usage). 규격은 크롬 확장 대화와 peer_mail 423b8e9a 로 맞췄다. 확장은 Aside·웨일·크롬에 따로 깔릴 수
#     있어 설치마다 source 가 다르고, 이 앱이 source 별로 더한다.
#   - 이 앱 몫: 개발 모드와 설치본이 같은 키(같은 결제 계정)를 쓰므로 한 파일에 같이 센다 → 작업 폴더가 아니라 %APPDATA%.
#
# OpenAI 크레딧 주기 (2026-12-03 Claude State Bar 사전 승인 요청 fc27a821 — Paseo speech.ts creditCycle·CREDIT_ANCHOR·creditOf ·
# tts.ts countUsage cycles·keyedCycleSec 와 같게):
#   - 리규형님은 매월 17일에 OpenAI 크레딧 100달러를 받아 그 안에서만 쓴다. 노을 금액은 결제 달이 아니라 크레딧 주기로 센다 —
#     한국 시각 17일 오후 5시 ~ 다음 달 17일 오후 5시(= 태평양 표준시 17일 0시), 이름 = 시작한 날짜 "2026-11-17"(credit_cycle).
#     2026-12-04 경계를 옮겼다(Claude State Bar 사전 승인 요청 3129c989 — 리규형님 "17일 오후 5시가 맞을 듯", 대시보드 11-17~12-04
#     $23.34 ↔ 우리 $23.15). 12-03 엔 한국 18일 0시, 주기 이름 "2026-11-18"이었다.
#   - 노을 과금 초를 셀 때 키 칸에 "cycles":{"2026-11-17":{"openaiSec":N}} 도 같이 더한다(최근 3 주기). months 는 그대로.
#     Paseo 가 이 앱 파일·확장 파일(대신 읽기 칸)의 이 칸을 읽어 다음 주기(12-17 17시~)부터 크레딧 합에 넣는다.
#   - 이번 주기(11-17 ~ 12-17)는 대시보드 16.83달러에서 출발한다(CREDIT_ANCHOR — 그 순간 Paseo 합계 12월 7,342초, 값은 12-04 에도 그대로).
#   - 알약 "gpt-live-1.2 $16.83 / $100", 100달러를 넘으면 빨강(credit_pill_text). 이 앱 몫은 지금처럼 자기 파일에서 실시간(credit_for).
#
# ⚠️ 여기 숫자는 세 곳이 스스로 센 값이다. 이 기능을 넣기 전에 쓴 양·다른 프로그램이 같은 키로 쓴 양은 빠진다.
#    실제 청구는 Google Cloud 결제 화면이 정본이다.

import decimal
import hashlib
import json
import math
import os
import re
import threading
from datetime import datetime, timedelta, timezone

from tts_engine import voice_type_of

USAGE_KEEP_MONTHS = 13            # 지난해 같은 달까지 (Paseo USAGE_KEEP_MONTHS 와 같게)

# 종류별 이름·100만 자 값(달러)·월 무료분(자) — Google 공식 가격표 cloud.google.com/text-to-speech/pricing
# (2026-11-01 Claude State Bar 확인 값: Chirp 3 HD 무료 100만·30달러 / WaveNet 무료 400만·4달러)
# GPT-Live(노을·비서형·낭독형)는 글자가 아니라 세션 시간으로 매긴다(Active 분당 0.05달러, 초 단위 — 공식 가격표 12-02 확인).
# openaiSec = OpenAI 가 세션마다 session.usage.updated·session.closed 로 알려 주는 과금 초(12-02 Claude State Bar 사전 승인 요청
# 186ff84b — 리규형님 "사용량을 보는 목적이 과금 확인인데 글자 수로는 할 수 없다", Paseo 와 같은 칸 이름).
# openai = 11-18~12-02 에 센 글자 수 — 더 늘리지 않고 화면에서도 쓰지 않는다(HIDDEN_KINDS, 지난 값은 지우지 않음 — 리규형님 버튼
# "오늘부터 초로 새로 세기"). 같은 날 오전엔 그 글자 칸을 "OpenAI" 줄로 보였다(요청 2d72423f).
# 2026-12-04 이름표를 Paseo USAGE_KIND_NAME 그대로 "gpt-live-1.1"(Claude State Bar 사전 승인 요청 ebc1abe9 — 리규형님 "PC앱 사용량칸도
# 파세오와 동일하게"). 그 전엔 "OpenAI"(12-02 "맞출지는 따로"). 설정 창 목소리 라벨은 따로 만든다(voice_label — 영향 없음)
# 2026-12-19 "gpt-live-1.2"(노을 모델을 1.2 로 올림 — 요청 aec9e44d, Paseo shared/presentation/speech.ts USAGE_KIND_NAME 도 두 칸 다 1.2)
KIND_NAME = {"chirp3hd": "Chirp 3 HD", "wavenet": "WaveNet", "openai": "gpt-live-1.2", "openaiSec": "gpt-live-1.2"}
KIND_PRICE = {"chirp3hd": 30, "wavenet": 4}
KIND_FREE = {"chirp3hd": 1_000_000, "wavenet": 4_000_000}
SHOWN_KINDS = ("chirp3hd", "wavenet")   # 요금 화면에 늘 보이는 종류(그 밖은 값이 있을 때만) — Google 키 기준일 때
OPENAI_SHOWN_KINDS = ("openaiSec",)     # OpenAI 목소리를 골라 OpenAI 키 기준일 때 늘 보이는 종류(과금 초)
HIDDEN_KINDS = ("openai",)              # 화면에 넣지 않는 종류 — 노을 옛 글자 수(12-02 부터 초로 셈)
TIME_KINDS = ("openaiSec",)             # 값이 초인 종류 — 시간·금액 글로 보인다
LIVE_PRICE_PER_MIN = 0.05               # GPT-Live Active 분당 달러(Paseo LIVE_PRICE_PER_MIN)
# OpenAI 크레딧 주기(12-03 요청 fc27a821) — 값은 모두 Paseo shared/presentation/speech.ts · server/presentation/tts.ts 그대로
CREDIT_LIMIT_USD = 100                  # 한 주기 크레딧(Paseo CREDIT_LIMIT_USD) — 넘으면 알약 빨강
CREDIT_RESET_DAY = 17                   # 이날 한국 시각 CREDIT_RESET_HOUR_KST 시에 새 주기(Paseo CREDIT_RESET_DAY — 12-04 18 → 17)
CREDIT_RESET_HOUR_KST = 17              # 한국 17시 = 태평양 표준시 0시(Paseo CREDIT_RESET_HOUR_KST, 12-04)
# 한국 시각에서 경계 시각만큼 당긴 시계 — 이 시계의 날짜가 17일로 넘어가는 순간이 한국 17일 17시(Paseo CREDIT_SHIFT_MS = (9 − 17)시간)
_CREDIT_SHIFT = timedelta(hours=9 - CREDIT_RESET_HOUR_KST)
CREDIT_KEEP_CYCLES = 3                  # 키 칸마다 남기는 주기 수(Paseo CREDIT_KEEP_CYCLES)
CREDIT_KINDS = ("openaiSec",)           # 주기 칸에도 더하는 종류(Paseo countUsage — 노을 과금 초만)
# 이번 주기 출발점(Paseo CREDIT_ANCHOR — 12-03 12:52 리규형님 "현재 $6.12 는 무시하고 $16.83 에서 출발"):
# 그 순간 이 key 의 12월 과금 초 합계 7,342초를 OpenAI 대시보드 11-18~12-03 총 지출 16.83달러에 맞춘다.
# cycle 은 12-04 경계를 17일로 옮기며 "2026-11-18" → "2026-11-17"(값은 그대로 — Paseo 리규형님 버튼 "출발값 그대로")
CREDIT_ANCHOR = {"cycle": "2026-11-17", "key_id": "d815a191c4d0", "month": "2026-12", "sec": 7342, "usd": 16.83}
CREDIT_PILL_NAME = "gpt-live-1.2"       # 크레딧 알약 이름표(Paseo USAGE_KIND_NAME.openaiSec — 요청 fc27a821 화면 모양, 12-19 1.2 — aec9e44d)
_KST = timedelta(hours=9)
# OpenAI 목소리 화면 이름(라이브 목소리 이름 → 언어별). 한국어 = Paseo OPENAI_VOICE_NAMES, 영어는 이 앱이 붙인 이름(12-02)
OPENAI_VOICE_NAMES = {"noeul": {"ko": "노을", "en": "Noeul"},
                      "ko_assistant": {"ko": "비서형", "en": "Assistant"},
                      "ko_narrator": {"ko": "낭독형", "en": "Narrator"}}

# 받는 창구 — 단일 실행 확인 UDP(prevent_multiple_instances)와 같은 번호. TCP 라 부딪히지 않는다(2026-11-01 Claude 가 정함)
RECEIVER_HOST = "127.0.0.1"
RECEIVER_PORT = 51888
RECEIVER_PATH = "/v1/tts-usage"
NOEUL_PATH = "/v1/tts/noeul"      # 확장 대신 노을로 읽어 WAV 를 돌려주는 길(2026-11-18, noeul_live.py)
NOEUL_STREAM_PATH = "/v1/tts/noeul/stream"   # 확장 흘려받기 노을 — 맡기기(2026-11-18 요청 20321079, noeul_live.ExtensionStreams)
_NOEUL_STREAM_ID = re.compile(r"^/v1/tts/noeul/stream/([A-Za-z0-9_-]{1,64})(/result)?$")   # 흘림 · 결과 · 취소
RECEIVER_MAX_BYTES = 16 * 1024
EXTENSION_MAX_SOURCES = 20        # 확장 설치가 이보다 많으면 가장 오래 소식 없는 것부터 버린다(Claude 가 정함)
# 확장 대신 읽은 노을 세션의 과금 초를 이 앱이 적는 칸(ExtensionReports.add_relay_seconds, 12-02 요청 186ff84b) —
# 확장 기록 파일 안이라 Paseo 가 "크롬 확장" 몫으로 모은다. 이름·라벨은 Claude 가 정함(라벨은 사용량 창 확장 줄에 보인다)
RELAY_SOURCE = "pc-app-noeul-relay"
RELAY_LABEL = "PC 앱 노을 대신 읽기"
RELAY_KIND = "openaiSec"
_COUNT_MAX = 10 ** 10             # 한 칸 값 상한 — 이보다 크면 잘못 보낸 값으로 보고 받지 않는다

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
_CYCLE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")   # 크레딧 주기 이름 "2026-11-17"(12-03 · 12-04 부터 17일)
# 종류 이름 — 소문자·숫자(11-01 확장과 맞춘 규격) + 12-02 노을 과금 초 칸 openaiSec 하나(Paseo 와 같은 이름). 소문자만 받던 때는
# openaiSec 칸 하나로 기록 전체(이 앱 파일·Paseo 합계 파일 keys)를 깨진 것으로 봤다. 다른 대문자 이름은 지금처럼 거절한다
_KIND_RE = re.compile(r"^(?:[a-z0-9]{1,16}|openaiSec)$")
_SOURCE_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
_KEY_ID_RE = re.compile(r"^[0-9a-f]{12}$")
_UTC = timezone.utc


def app_data_dir():
    """이 앱 사용량 파일을 두는 폴더 — %APPDATA%\\BluemingReadAloud (개발 모드·설치본이 같이 쓴다)."""
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return os.path.join(base, "BluemingReadAloud")


APP_USAGE_PATH = os.path.join(app_data_dir(), "tts-usage.json")
EXTENSION_USAGE_PATH = os.path.join(app_data_dir(), "tts-usage-extension.json")
# Paseo 가 내보내는 세 곳 합계용 파일(제안 위치 그대로 — Paseo tts.ts USAGE_ALL_FILE)
PASEO_USAGE_ALL_PATH = os.path.join(os.path.expanduser("~"), ".paseo", "claude-state-bar", "tts-usage-all.json")
# 그 파일 extra·keys[id].sources 에서 이 앱·크롬 확장 몫이 붙는 이름(Paseo 가 정함 — 2026-11-12 파일 실측).
# 키별 기준(2026-11-13)에서 Paseo 장비 몫과 가르고, 확장 몫은 Paseo 가 키별로 나눈 이 칸을 그대로 쓴다
PASEO_APP_LABEL = "PC 읽기 앱"
PASEO_EXT_LABEL = "크롬 확장"


# ════════════════════════════════════════════════════════════════════
# 결제 달 — 미국 태평양 시간
# ════════════════════════════════════════════════════════════════════

def _first_sunday(year, month):
    d = datetime(year, month, 1).weekday()   # 월=0 … 일=6
    return 1 + (6 - d) % 7


def _pacific_dst_utc(year):
    """그해 태평양 서머타임 구간(UTC). 2007 년부터의 미국 규칙:
    3월 둘째 일요일 02:00 PST(= 10:00 UTC) 시작 · 11월 첫째 일요일 02:00 PDT(= 09:00 UTC) 끝.
    시간대 자료(tzdata)는 Windows 파이썬에 없어(zoneinfo 가 못 찾음) 규칙을 직접 쓴다. 미국이 규칙을 바꾸면 여기를 고친다.
    """
    start = datetime(year, 3, _first_sunday(year, 3) + 7, 10, tzinfo=_UTC)
    end = datetime(year, 11, _first_sunday(year, 11), 9, tzinfo=_UTC)
    return start, end


def _pacific_offset(now_utc):
    start, end = _pacific_dst_utc(now_utc.year)
    return timedelta(hours=-7) if start <= now_utc < end else timedelta(hours=-8)


def _as_utc(now):
    if now is None:
        return datetime.now(_UTC)
    if now.tzinfo is None:
        return now.replace(tzinfo=_UTC)
    return now.astimezone(_UTC)


def billing_month(now=None):
    """Google 결제 달 "2026-11" — 미국 태평양 시간으로 나뉜다(Paseo speech.ts billingMonth 와 같은 값).
    now: datetime(시간대 없으면 UTC 로 본다). 없으면 지금."""
    utc = _as_utc(now)
    local = utc + _pacific_offset(utc)
    return f"{local.year:04d}-{local.month:02d}"


def month_start_utc(month):
    """결제 달 "YYYY-MM" 이 시작하는 순간(UTC) — 태평양 시간 그달 1일 0시. 형식이 틀리면 None."""
    if not isinstance(month, str) or not _MONTH_RE.match(month):
        return None
    year, mon = int(month[:4]), int(month[5:])
    if not 1 <= mon <= 12:
        return None
    guess = datetime(year, mon, 1, 8, tzinfo=_UTC)        # 0시 PST = 08:00 UTC 로 먼저 잡고
    if _pacific_offset(guess) == timedelta(hours=-7):     # 그 순간이 서머타임이면 0시 PDT = 07:00 UTC
        guess = datetime(year, mon, 1, 7, tzinfo=_UTC)
    return guess


def next_month(month):
    year, mon = int(month[:4]), int(month[5:])
    return f"{year + (mon == 12):04d}-{mon % 12 + 1:02d}"


# ════════════════════════════════════════════════════════════════════
# 목소리 → 종류 · 단추 글
# ════════════════════════════════════════════════════════════════════

def usage_kind(voice_name):
    """사용량 종류 키. "ko-KR-Chirp3-HD-Zephyr" → "chirp3hd", "ko-KR-Wavenet-A" → "wavenet",
    그 밖은 종류 이름 소문자("ko-KR-Neural2-A" → "neural2"). 종류를 모르면 "unknown"."""
    vt = voice_type_of(voice_name)
    if vt == "Chirp3-HD":
        return "chirp3hd"
    if vt == "Wavenet":
        return "wavenet"
    kind = re.sub(r"[^a-z0-9]", "", str(vt or "").lower())[:16]
    return kind or "unknown"


def short_voice_name(voice_name):
    """단추에 쓰는 짧은 이름 — Paseo 와 같게. Chirp 3 HD 는 끝 이름("Zephyr"), 그 밖은 언어 코드를 뗀 이름("Wavenet-A")."""
    name = str(voice_name or "")
    if voice_type_of(name) == "Chirp3-HD":
        return name.rsplit("-", 1)[-1]
    m = re.match(r"^[a-z]{2,3}-[A-Z]{2}-(.+)$", name)
    return m.group(1) if m else name


def group_digits(n):
    """세 자리 쉼표 — 12345 → "12,345" (Paseo groupDigits 와 같게 반올림)."""
    return f"{int(round(n)):,}"


def live_duration_text(sec, language="ko"):
    """과금 초 → "12분 34초"·"1시간 2분"·"13초" (en "12m 34s"·"1h 2m"·"13s") — Paseo shared/presentation/speech.ts
    liveDurationText 와 같게(초는 Math.round — .5 는 올림)."""
    s = int(math.floor(max(0.0, float(sec or 0)) + 0.5))
    h, m, r = s // 3600, (s % 3600) // 60, s % 60
    unit_h, unit_m, unit_s = ("h", "m", "s") if language == "en" else ("시간", "분", "초")
    if h:
        return f"{h}{unit_h} {m}{unit_m}"
    if m:
        return f"{m}{unit_m} {r}{unit_s}"
    return f"{r}{unit_s}"


def live_cost(sec):
    """과금 초 → 달러(분당 LIVE_PRICE_PER_MIN). 표시는 live_cost_text."""
    return max(0.0, float(sec or 0)) / 60 * LIVE_PRICE_PER_MIN


def live_cost_text(sec):
    """과금 초 → "$0.63" — Paseo liveCostText 의 toFixed(2) 와 같게(실제 이진값 기준, 한가운데면 올림)."""
    value = decimal.Decimal(live_cost(sec)).quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    return f"${value}"


# ════════════════════════════════════════════════════════════════════
# OpenAI 크레딧 주기 — 한국 시각 매월 17일 오후 5시마다 (12-03 요청 fc27a821 · 12-04 경계 옮김 3129c989, Paseo speech.ts 와 같게)
# ════════════════════════════════════════════════════════════════════

def credit_cycle(now=None):
    """크레딧 주기 {"key": "2026-11-17", "start": UTC datetime, "reset_at": UTC datetime} (Paseo creditCycle).
    한국 시각을 경계 시각만큼 당긴 시계(_CREDIT_SHIFT)의 날짜가 17일 이상이면 그달 17일, 아니면 지난달 17일이 주기 이름.
    start·reset_at = 그 주기 시작과 다음 주기 시작(한국 17일 17시 = 태평양 표준시 17일 0시)."""
    shifted = _as_utc(now) + _CREDIT_SHIFT
    y, m = shifted.year, shifted.month
    if shifted.day < CREDIT_RESET_DAY:
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    start = datetime(y, m, CREDIT_RESET_DAY, tzinfo=_UTC) - _CREDIT_SHIFT
    reset_at = datetime(ny, nm, CREDIT_RESET_DAY, tzinfo=_UTC) - _CREDIT_SHIFT
    return {"key": f"{y}-{m:02d}-{CREDIT_RESET_DAY}", "start": start, "reset_at": reset_at}


def _credit_anchored(cycle_key, key_id, month):
    return (cycle_key == CREDIT_ANCHOR["cycle"] and key_id == CREDIT_ANCHOR["key_id"]
            and month == CREDIT_ANCHOR["month"])


def credit_of(key_id, month, month_sec, cycle_sec, now=None):
    """그 key 의 이번 주기 크레딧 (Paseo creditOf). month = 지금 결제 달(태평양), month_sec = 그 key 의 그 결제 달 과금 초 합계,
    cycle_sec = 그 key 의 이번 주기 칸 과금 초 합계.
    출발점(주기 2026-11-17 · key d815a191c4d0 · 결제 달 2026-12)이면 16.83 + max(0, month_sec − 7342)초 값, 그 밖엔 cycle_sec 값.
    반환 {"usd","limit","cycle","start","reset_at","sec"(값에 든 노을 초 — 출발점 뒤 몫),"base"(출발값, 그 밖엔 0),"anchored"}."""
    c = credit_cycle(now)
    anchored = _credit_anchored(c["key"], key_id, month)
    raw = month_sec if anchored else cycle_sec
    try:
        raw = float(raw or 0)
    except (TypeError, ValueError):
        raw = 0.0
    raw = 0.0 if raw != raw else raw                                   # NaN → 0 (Paseo Number(x) || 0)
    sec = max(0.0, raw - CREDIT_ANCHOR["sec"]) if anchored else max(0.0, raw)
    base = CREDIT_ANCHOR["usd"] if anchored else 0.0
    return {"usd": base + sec / 60 * LIVE_PRICE_PER_MIN, "limit": CREDIT_LIMIT_USD, "cycle": c["key"],
            "start": c["start"], "reset_at": c["reset_at"], "sec": sec, "base": base, "anchored": anchored}


def _usd_text(usd):
    """달러 → "16.83" — Paseo toFixed(2) 와 같게(실제 이진값 기준, 한가운데면 올림 — live_cost_text 와 같은 방법)."""
    return str(decimal.Decimal(float(usd)).quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))


def credit_text(credit):
    """"$16.83 / $100" (Paseo creditText)."""
    return f"${_usd_text(credit['usd'])} / ${credit['limit']}"


def credit_days(credit):
    """주기의 첫날·마지막 날(한국 날짜 date) — 사용량 창 "OpenAI 크레딧 11월 17일 ~ 12월 17일" (Paseo creditRange:
    첫날 = 주기 이름의 날짜, 마지막 날 = 다음 주기 시작 1ms 전의 한국 날짜 — 12-04 경계가 17일 17시라 시작·끝 모두 17일)."""
    return (credit["start"] + _KST).date(), (credit["reset_at"] - timedelta(milliseconds=1) + _KST).date()


def voice_label(voice_name, used=None, price_text="{}", usage_text="{}", language="ko", time_text="{}"):
    """설정 창 목소리 칸 글 — "Zephyr · Chirp 3 HD · 100만 자 30달러 (이번 달 PC 앱 12,345자)" (Paseo speechProviders.tsx voiceLabel).
    price_text·usage_text 는 messages.py 문구("100만 자 {}달러", "이번 달 PC 앱 {}자"). used 가 None 이면 괄호를 뺀다.
    같은 종류 목소리는 같은 숫자다(무료분이 종류마다 따로라).
    OpenAI 목소리는 used = 과금 초(openaiSec, 12-02) → time_text("이번 달 PC 앱 {}")에 시간 글."""
    kind = usage_kind(voice_name)
    if kind == "openai":
        # 가격 출처: Paseo server/presentation/tts.ts:19 (분당 0.05달러, 글자 요금 아님).
        # 수정 허용 파일 안에서 ko/en 을 함께 둔다. Google 가격 문구(100만 자)는 재사용하지 않는다.
        # 목소리 이름 = Paseo shared/presentation/speech.ts OPENAI_VOICE_NAMES(12-02 비서형·낭독형). 영어 이름은 이 앱이 붙임
        live = str(voice_name).rsplit("-", 1)[-1]
        names = OPENAI_VOICE_NAMES.get(live, {"ko": live, "en": live})
        name = names.get(language, names["ko"])
        labels = {"ko": f"{name} · OpenAI 라이브 · 분당 0.05달러",
                  "en": f"{name} · OpenAI Live · $0.05 per minute"}
        label = labels.get(language, labels["ko"])
        if used is not None:
            label += " (" + time_text.format(live_duration_text(used, language)) + ")"
        return label
    name = KIND_NAME.get(kind) or voice_type_of(voice_name) or kind
    price = KIND_PRICE.get(kind)
    label = f"{short_voice_name(voice_name)} · {name}"
    if price:
        label += " · " + price_text.format(price)
    if used is not None:
        label += " (" + usage_text.format(group_digits(used)) + ")"
    return label


# ════════════════════════════════════════════════════════════════════
# 기록 파일 — 읽기·원자적으로 쓰기
# ════════════════════════════════════════════════════════════════════

def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return False   # 깨짐·못 읽음


def _write_json(path, data):
    """임시 파일에 쓰고 이름을 바꾼다 — 쓰는 도중에 읽어도 반쪽 파일을 보지 않게(Paseo 와 같게)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def _clean_counts(raw):
    """{"chirp3hd": 12, ...} 에서 올바른 칸만(키 형식·0 이상 숫자). 아니면 None.
    글자 수는 정수, 노을 과금 초(openaiSec)는 소수일 수 있어 소수는 그대로 둔다(12-02 — 정수로 자르면 초가 사라진다)."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for k, v in raw.items():
        if not isinstance(k, str) or not _KIND_RE.match(k):
            return None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not 0 <= v <= _COUNT_MAX:
            return None
        out[k] = _number(v)
    return out


def _number(v):
    """정수로 떨어지면 int, 아니면 소수 셋째 자리까지(초 누적의 부동소수 찌꺼기를 남기지 않게 — Claude 가 정한 자릿수)."""
    v = round(float(v), 3)
    return int(v) if v.is_integer() else v


def _clean_months(raw):
    """{"2026-11": {...}} 에서 최근 13달만. 하나라도 틀린 모양이면 None(통째로 받지 않음)."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for month, counts in raw.items():
        if not isinstance(month, str) or not _MONTH_RE.match(month):
            return None
        clean = _clean_counts(counts)
        if clean is None:
            return None
        out[month] = clean
    for old in sorted(out)[:-USAGE_KEEP_MONTHS]:
        del out[old]
    return out


def _prune_months(months):
    for old in sorted(months)[:-USAGE_KEEP_MONTHS]:
        del months[old]


def key_mark(key):
    """API 키 → 키별 칸 이름표 {"id","tail"} (Paseo tts.ts usageKeyMark 와 같은 계산). 키가 비었으면 None.
    id = 앞뒤 공백을 뗀 키의 UTF-8 sha256 16진수 앞 12글자, tail = 끝 4글자. 키 값 자체는 파일에 쓰지 않는다."""
    if not isinstance(key, str) or not key.strip():
        return None
    k = key.strip()
    return {"id": hashlib.sha256(k.encode("utf-8")).hexdigest()[:12], "tail": k[-4:]}


def _clean_cycles(raw):
    """키 칸의 크레딧 주기 칸 {"2026-11-17": {"openaiSec": N}} 에서 최근 CREDIT_KEEP_CYCLES 개만(12-03).
    하나라도 틀린 모양이면 None(months 와 같은 규칙)."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for cycle, counts in raw.items():
        if not isinstance(cycle, str) or not _CYCLE_RE.match(cycle):
            return None
        clean = _clean_counts(counts)
        if clean is None:
            return None
        out[cycle] = clean
    _prune_cycles(out)
    return out


def _prune_cycles(cycles):
    for old in sorted(cycles)[:-CREDIT_KEEP_CYCLES]:
        del cycles[old]


def _add_cycle(entry, kind, amount, now=None):
    """키 칸(entry)의 이번 크레딧 주기 칸에 노을 과금 초를 더한다(Paseo countUsage 12-03 — 크레딧은 OpenAI 조직 것이라 키 칸에만).
    CREDIT_KINDS 가 아니면 아무것도 안 한다."""
    if kind not in CREDIT_KINDS:
        return
    cycles = entry.setdefault("cycles", {})
    c = cycles.setdefault(credit_cycle(now)["key"], {})
    c[kind] = _number(c.get(kind, 0) + amount)
    _prune_cycles(cycles)


def _clean_keys(raw):
    """{"<id>":{"tail":"…","months":{...},"cycles":{...}}} 에서 올바른 칸만. 하나라도 틀린 모양이면 None(통째로 받지 않음 —
    months 와 같은 규칙). 키 칸마다 최근 13달만 두고, 달이 하나도 없는 키 칸은 뺀다.
    cycles(12-03 크레딧 주기 칸)는 있을 때만 — 다시 쓸 때 사라지지 않게 그대로 지킨다(최근 CREDIT_KEEP_CYCLES 개)."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for kid, entry in raw.items():
        if not isinstance(kid, str) or not _KEY_ID_RE.match(kid) or not isinstance(entry, dict):
            return None
        tail = entry.get("tail", "")
        if not isinstance(tail, str) or len(tail) > 4 or not tail.isprintable():
            return None
        months = _clean_months(entry.get("months"))
        if months is None:
            return None
        cycles = None
        if "cycles" in entry:
            cycles = _clean_cycles(entry["cycles"])
            if cycles is None:
                return None
        if months:
            out[kid] = {"tail": tail, "months": months}
            if cycles:
                out[kid]["cycles"] = cycles
    return out


def _parse_usage(data):
    """읽은 앱 사용량 기록 → (months, keys). 쓸 수 없는 모양이면 None.
    keys = None 은 키 칸이 없는 기록(옛 판, 또는 키 칸만 깨짐) — 키 칸을 처음 만들 때 이번 달 몫을 옮기려고 {} 와 구분한다."""
    if not isinstance(data, dict) or data.get("v") != 1:
        return None
    months = _clean_months(data.get("months"))
    if months is None:
        return None
    keys = _clean_keys(data.get("keys")) if "keys" in data else None
    return months, keys


def _read_usage(path):
    """없거나 깨진 기록은 처음부터 다시 센다(Paseo readUsage 와 같게) → ({}, None)."""
    return _parse_usage(_read_json(path)) or ({}, None)


def _adopt_keys(months, keys, month, mark):
    """키 칸이 없는 기록이면 키 칸을 만들고 이번 달 몫을 지금 키(mark) 칸으로 옮긴 keys 를 돌려준다(Paseo adoptKeys 와 같게).
    지난달은 옮기지 않는다 — 그 사이 키를 바꿨을 수 있다. 키 칸이 이미 있거나 키를 모르면 keys 그대로."""
    if keys is not None or mark is None:
        return keys
    keys = {}
    now_counts = {k: v for k, v in months.get(month, {}).items() if v}
    if now_counts:
        keys[mark["id"]] = {"tail": mark["tail"], "months": {month: now_counts}}
    return keys


def _usage_record(months, keys):
    record = {"v": 1, "months": months}
    if keys is not None:
        record["keys"] = keys
    return record


class UsageCounter:
    """이 앱이 보낸 글자 수를 이번 달에 더한다. 합성 스레드·미리 듣기 스레드가 같이 부르므로 락으로 차례를 지킨다.
    세기에 실패해도 읽기에는 영향이 없다(예외를 밖으로 내지 않는다)."""

    def __init__(self, path=APP_USAGE_PATH, log=None):
        self.path = path
        self._lock = threading.Lock()
        self._log = log or (lambda msg: None)

    def count(self, kind, sent, now=None, key=None):
        """key = 그 요청에 쓴 키의 이름표(key_mark). 주면 months 와 같은 글자 수를 그 키 칸에도 더한다(2026-11-12).
        안 주면 months 만 더한다(이미 있는 키 칸은 그대로 둔다 — 이 앱은 키 없이 합성하지 않으므로 실제로는 늘 준다).
        sent 가 숫자면 그 양을 그대로 더한다 — 노을 과금 초(kind openaiSec, 12-02 · Paseo countUsage 와 같게)."""
        if isinstance(sent, bool):
            chars = 0                                    # 숫자도 글도 아님 — 세지 않는다
        elif isinstance(sent, (int, float)):
            chars = sent if sent == sent and sent > 0 else 0
        elif sent is None or isinstance(sent, str):
            chars = len(sent or "")
        else:
            chars = 0
        if chars <= 0:
            return True
        try:
            with self._lock:
                months, keys = _read_usage(self.path)
                month = billing_month(now)
                keys = _adopt_keys(months, keys, month, key)   # 더하기 전에 — 옮기는 건 이미 센 몫만
                m = months.setdefault(month, {})
                m[kind] = _number(m.get(kind, 0) + chars)
                _prune_months(months)
                if key is not None:
                    entry = keys.setdefault(key["id"], {"tail": key["tail"], "months": {}})
                    entry["tail"] = key["tail"]
                    em = entry["months"].setdefault(month, {})
                    em[kind] = _number(em.get(kind, 0) + chars)
                    _add_cycle(entry, kind, chars, now)        # 노을 과금 초는 크레딧 주기 칸에도(12-03 요청 fc27a821)
                for kid in list(keys or ()):
                    _prune_months(keys[kid]["months"])
                    if not keys[kid]["months"]:
                        del keys[kid]
                _write_json(self.path, _usage_record(months, keys))
            return True
        except Exception as e:
            self._log(f"[사용량] 기록 실패(읽기는 그대로): {e}")
            return False

    def adopt_keys(self, key, now=None):
        """키 칸이 없는 기록에 키 칸을 만들고 이번 달 몫을 지금 키로 옮긴다 — 앱이 키로 합성기를 만들 때 부른다
        (Paseo adoptUsageKeysNow 와 같게: 아직 안 읽었어도 Paseo 가 이 앱 몫을 바로 키별로 보게).
        기록이 없거나 깨졌거나 키 칸이 이미 있거나 키를 모르면 아무것도 쓰지 않는다. 반환 True = 썼다."""
        if key is None:
            return False
        try:
            with self._lock:
                parsed = _parse_usage(_read_json(self.path))
                if parsed is None or parsed[1] is not None:
                    return False
                months, _ = parsed
                _write_json(self.path, _usage_record(months, _adopt_keys(months, None, billing_month(now), key)))
            return True
        except Exception as e:
            self._log(f"[사용량] 키별 칸 만들기 실패(다음에 셀 때 다시 한다): {e}")
            return False

    def month_counts(self, month=None, key=None, now=None):
        """그달 종류별 글자 수 {"chirp3hd": N, ...}. 기록이 없으면 {}.
        key = 키 이름표(key_mark)를 주면 그 키 칸 몫만(2026-11-13 리규형님 버튼 "이 앱이 쓰는 키 몫만"). 키 칸이 없는
        옛 기록이면 키 칸을 만들 때와 같게(_adopt_keys — 이번 달 몫만 지금 키로) 계산만 하고 파일은 쓰지 않는다."""
        month = month or billing_month(now)
        with self._lock:
            months, keys = _read_usage(self.path)
        if key is None:
            return dict(months.get(month, {}))
        keys = _adopt_keys(months, keys, billing_month(now), key) or {}
        return dict(keys.get(key["id"], {}).get("months", {}).get(month, {}))

    def cycle_seconds(self, key, cycle=None, now=None):
        """그 키(key_mark)의 크레딧 주기 칸 노을 과금 초(12-03) — 이 앱 몫, 실시간. 기록·키 칸·주기 칸이 없으면 0."""
        if key is None:
            return 0
        cycle = cycle or credit_cycle(now)["key"]
        with self._lock:
            _months, keys = _read_usage(self.path)
        entry = (keys or {}).get(key["id"], {})
        return _number(entry.get("cycles", {}).get(cycle, {}).get("openaiSec", 0))


# ════════════════════════════════════════════════════════════════════
# 크롬 확장이 보낸 값
# ════════════════════════════════════════════════════════════════════

def _clean_label(raw):
    if not isinstance(raw, str):
        return ""
    return "".join(ch for ch in raw if ch.isprintable())[:32].strip()


class ExtensionReports:
    """확장 설치(source)마다 마지막으로 받은 누적 기록을 둔다 — 받을 때마다 그 source 몫을 통째로 바꾼다.
    그래서 몇 번 받아도 같고, 한 번 놓쳐도 다음에 따라잡는다. 파일 모양:
    {"v":1,"sources":{"<source>":{"label":"Aside","updatedAt":"<ISO>","months":{"2026-11":{...}},
                                   "keys":{"<id>":{"tail":"…","months":{...}}}}}}
    keys(2026-11-12) = 확장이 보낸 키별 칸을 그대로 둔다. 안 보낸 설치는 keys 칸이 없다(Paseo 는 그 몫을 PC 키로 본다)."""

    def __init__(self, path=EXTENSION_USAGE_PATH):
        self.path = path
        self._lock = threading.Lock()

    def _read(self):
        data = _read_json(self.path)
        sources = data.get("sources") if isinstance(data, dict) and data.get("v") == 1 else None
        out = {}
        if isinstance(sources, dict):
            for sid, item in sources.items():
                if not isinstance(sid, str) or not _SOURCE_RE.match(sid) or not isinstance(item, dict):
                    continue
                months = _clean_months(item.get("months"))
                if months is None:
                    continue
                out[sid] = {"label": _clean_label(item.get("label")),
                            "updatedAt": item.get("updatedAt") if isinstance(item.get("updatedAt"), str) else "",
                            "months": months}
                keys = _clean_keys(item["keys"]) if "keys" in item else None
                if keys is not None:
                    out[sid]["keys"] = keys
        return out

    def accept(self, payload, now=None):
        """확장이 보낸 본문(dict)을 확인하고 저장한다. 반환 (True, source) 또는 (False, 거절 까닭)."""
        if not isinstance(payload, dict) or payload.get("v") != 1:
            return False, "v"
        source = payload.get("source")
        if not isinstance(source, str) or not _SOURCE_RE.match(source) or source == RELAY_SOURCE:
            return False, "source"     # RELAY_SOURCE 는 이 앱이 쓰는 칸 — 확장이 덮어쓰지 못하게
        months = _clean_months(payload.get("months"))
        if months is None:
            return False, "months"
        keys = None
        if payload.get("keys") is not None:   # 칸이 없거나 null = 키를 안 보낸 판(받아들인다)
            keys = _clean_keys(payload["keys"])
            if keys is None:
                return False, "keys"
        stamp = _as_utc(now).isoformat().replace("+00:00", "Z")
        with self._lock:
            sources = self._read()
            sources[source] = {"label": _clean_label(payload.get("label")), "updatedAt": stamp, "months": months}
            if keys is not None:
                sources[source]["keys"] = keys
            if len(sources) > EXTENSION_MAX_SOURCES:
                for sid in sorted(sources, key=lambda s: sources[s]["updatedAt"])[:len(sources) - EXTENSION_MAX_SOURCES]:
                    del sources[sid]
            _write_json(self.path, {"v": 1, "sources": sources})
        return True, source

    def add_relay_seconds(self, seconds, key=None, now=None):
        """확장 대신 읽은 노을 세션(POST /v1/tts/noeul · /stream)의 과금 초를 RELAY_SOURCE 칸에 더한다(12-02 Claude State Bar
        사전 승인 요청 186ff84b). Paseo 는 이 파일의 모든 출처를 "크롬 확장" 몫으로 모으므로(claude-state-bar
        server/presentation/tts.ts readReadAloudUsage·readReadAloudKeyed) 이 칸의 초가 그 몫으로 들어간다 — 확장은 노을 세션을
        직접 열지 않아 과금 초를 모르고, 노을 글자 세기도 멈추기로 했다. key = OpenAI 키 이름표(key_mark — 키별 칸).
        반환 True = 썼다(0 이하·숫자 아님은 쓰지 않음). 쓰기 실패는 예외 — 부르는 쪽이 기록만 남긴다."""
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not seconds > 0:
            return False
        month = billing_month(now)
        stamp = _as_utc(now).isoformat().replace("+00:00", "Z")
        with self._lock:
            sources = self._read()
            item = sources.get(RELAY_SOURCE) or {"months": {}}
            m = item["months"].setdefault(month, {})
            m[RELAY_KIND] = _number(m.get(RELAY_KIND, 0) + seconds)
            _prune_months(item["months"])
            if key is not None:
                entry = item.setdefault("keys", {}).setdefault(key["id"], {"tail": key["tail"], "months": {}})
                entry["tail"] = key["tail"]
                em = entry["months"].setdefault(month, {})
                em[RELAY_KIND] = _number(em.get(RELAY_KIND, 0) + seconds)
                _prune_months(entry["months"])
                _add_cycle(entry, RELAY_KIND, seconds, now)    # 크레딧 주기 칸에도(12-03 요청 fc27a821 — Paseo 가 "크롬 확장" 주기 몫으로 읽음)
            item["label"], item["updatedAt"] = RELAY_LABEL, stamp
            sources[RELAY_SOURCE] = item
            if len(sources) > EXTENSION_MAX_SOURCES:   # accept 와 같은 규칙 — 방금 쓴 이 칸은 가장 새것이라 남는다
                for sid in sorted(sources, key=lambda s: sources[s]["updatedAt"])[:len(sources) - EXTENSION_MAX_SOURCES]:
                    del sources[sid]
            _write_json(self.path, {"v": 1, "sources": sources})
        return True

    def month_by_source(self, month=None):
        """그달 값이 있는 설치 목록 [{"source","label","updatedAt","counts"}] — 받은 차례 아닌 이름 차례."""
        month = month or billing_month()
        with self._lock:
            sources = self._read()
        rows = []
        for sid, item in sources.items():
            if month in item["months"]:
                rows.append({"source": sid, "label": item["label"], "updatedAt": item["updatedAt"],
                             "counts": dict(item["months"][month])})
        return sorted(rows, key=lambda r: (r["label"] or r["source"], r["source"]))


# ════════════════════════════════════════════════════════════════════
# Paseo 몫 — Paseo PC 데몬이 내보낸 파일
# ════════════════════════════════════════════════════════════════════

def _clean_paseo_keys(raw, extra):
    """Paseo 합계 파일의 keys 칸(2026-11-12 ~) → {"<id>": {"tail","paseo","extension","hosts"}}.
    파일 모양 keys[id] = {"tail","counts"(세 곳 전부),"paseo"(Paseo 몫만),"sources":{"<장비 또는 extra 이름>": {...}}}.
    paseo = 그 키의 Paseo 몫, extension = Paseo 가 그 키로 나눈 크롬 확장 몫(확장이 키를 안 보내면 Paseo 는 PC 키로 본다 —
    2026-11-13 리규형님 버튼 "Paseo 가 나눈 대로"), hosts = 장비별 그 키 몫(extra 이름은 뺀다).
    칸이 없거나 하나라도 틀린 모양이면 None — 키 구분 없는 숫자로 메우지 않는다(그 경우 Paseo 몫을 모름으로 본다)."""
    if not isinstance(raw, dict):
        return None
    not_hosts = {PASEO_APP_LABEL, PASEO_EXT_LABEL} | (set(k for k in extra if isinstance(k, str))
                                                       if isinstance(extra, dict) else set())
    out = {}
    for kid, entry in raw.items():
        if not isinstance(kid, str) or not _KEY_ID_RE.match(kid) or not isinstance(entry, dict):
            return None
        tail = entry.get("tail", "")
        paseo = _clean_counts(entry.get("paseo"))
        sources = entry.get("sources", {})
        if not isinstance(tail, str) or len(tail) > 4 or not tail.isprintable() or paseo is None \
                or not isinstance(sources, dict):
            return None
        hosts, extension = {}, {}
        for label, counts in sources.items():
            clean = _clean_counts(counts)
            if not isinstance(label, str) or clean is None:
                return None
            if label == PASEO_EXT_LABEL:
                extension = clean
            elif label not in not_hosts:
                hosts[label] = clean
        out[kid] = {"tail": tail, "paseo": paseo, "extension": extension, "hosts": hosts}
    return out


def _clean_cycle_sec(raw):
    """{"<key id>": 초} 에서 올바른 칸만. 하나라도 틀린 모양이면 None."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for kid, sec in raw.items():
        if not isinstance(kid, str) or not _KEY_ID_RE.match(kid):
            return None
        if isinstance(sec, bool) or not isinstance(sec, (int, float)) or sec != sec or not 0 <= sec <= _COUNT_MAX:
            return None
        out[kid] = _number(sec)
    return out


def _clean_paseo_credit(data):
    """Paseo 합계 파일 맨 위 크레딧 칸(12-03, tts.ts exportUsageAll) → {"cycle", "keys": {id: 초}, "sources": {출처: {id: 초}}}.
    credit.keys = 그 주기 key 별 노을 과금 초(모든 출처 합 — "PC 읽기 앱"·"크롬 확장" 포함), sources = creditSources(출처별).
    없거나 하나라도 틀린 모양이면 None — 이 앱 몫을 갈라낼 수 없어 크레딧의 Paseo·확장 몫을 모름으로 본다."""
    credit = data.get("credit")
    if not isinstance(credit, dict) or not isinstance(credit.get("cycle"), str) or not _CYCLE_RE.match(credit["cycle"]):
        return None
    keys = _clean_cycle_sec(credit.get("keys"))
    raw_sources = data.get("creditSources", {})
    if keys is None or not isinstance(raw_sources, dict):
        return None
    sources = {}
    for name, sec in raw_sources.items():
        clean = _clean_cycle_sec(sec)
        if not isinstance(name, str) or clean is None:
            return None
        sources[name] = clean
    return {"cycle": credit["cycle"], "keys": keys, "sources": sources}


def read_paseo_usage(month=None, path=PASEO_USAGE_ALL_PATH):
    """Paseo 합계 파일을 읽는다. 반환 dict 의 state:
    "ok"(이번 달 값 — total·sources·stale·updatedAt, 키별 칸이 올바르면 keys 도 — _clean_paseo_keys) ·
    "missing"(파일 없음) · "broken"(못 읽음·모양 틀림) ·
    "other_month"(다른 달 파일 — Paseo 데몬이 이번 달에 아직 안 내보냄. 지난달 값을 이번 달로 보이지 않는다).
    "ok"·"other_month" 에는 크레딧 칸이 올바르면 credit 도(12-03 — 결제 달과 따로 가는 값이라 주기 이름으로 따로 맞춰 본다)."""
    month = month or billing_month()
    data = _read_json(path)
    if data is None:
        return {"state": "missing"}
    if not isinstance(data, dict) or data.get("v") != 1 or not isinstance(data.get("month"), str):
        return {"state": "broken"}
    updated = data.get("updatedAt") if isinstance(data.get("updatedAt"), str) else ""
    credit = _clean_paseo_credit(data)
    if data["month"] != month:
        result = {"state": "other_month", "month": data["month"], "updatedAt": updated}
        if credit is not None:
            result["credit"] = credit
        return result
    total = _clean_counts(data.get("total"))
    if total is None:
        return {"state": "broken"}
    sources = {}
    if isinstance(data.get("sources"), dict):
        for host, counts in data["sources"].items():
            clean = _clean_counts(counts)
            if isinstance(host, str) and clean is not None:
                sources[host] = clean
    stale = [h for h in data.get("stale", []) if isinstance(h, str)] if isinstance(data.get("stale"), list) else []
    result = {"state": "ok", "total": total, "sources": sources, "stale": stale, "updatedAt": updated}
    keyed = _clean_paseo_keys(data.get("keys"), data.get("extra"))
    if keyed is not None:
        result["keys"] = keyed
    if credit is not None:
        result["credit"] = credit
    return result


# ════════════════════════════════════════════════════════════════════
# 세 곳 합계 — 요금 화면이 그대로 그린다
# ════════════════════════════════════════════════════════════════════

def summarize(app_counts, paseo, extension_rows, month, key_id=None, shown=SHOWN_KINDS):
    """세 곳 값을 종류별로 합친다. paseo 는 read_paseo_usage 결과(state 가 "ok" 가 아니면 합계에서 빠진다).
    반환 {"month", "key_id", "paseo_known", "kinds": [{"kind","name","price","free","paseo","app","extension","total",
    "left","over","cost"}]}. paseo 칸은 Paseo 값을 모르면 None. left = 남은 무료분, over = 넘친 글자,
    cost = 넘친 만큼의 값(달러, 가격을 알 때만).

    key_id = 이 앱이 쓰는 키의 id(2026-11-13 리규형님 버튼 "이 앱이 쓰는 키 몫만" — Paseo 를 다른 키로 옮긴 뒤 키 구분 없는
    합계가 무료분을 넘긴 것처럼 보였다). 주면: app_counts 는 그 키 몫(UsageCounter.month_counts(key=…))이어야 하고,
    Paseo 몫·확장 몫은 Paseo 합계 파일 keys[key_id] 에서 꺼낸다(extension_rows 는 쓰지 않는다 — 확장 몫은 Paseo 가 나눈 대로).
    그 파일에 키별 칸이 없으면 Paseo·확장 둘 다 모름(None). 칸은 있는데 이 키가 없으면 둘 다 0(이번 달 그 키를 아무도 안 씀).

    shown = 값이 없어도 늘 보이는 종류(Google 키 기준 SHOWN_KINDS, OpenAI 키 기준 OPENAI_SHOWN_KINDS — 12-02). 나머지는 값이
    있을 때만 그 뒤에. openai 는 글자 값·무료분이 없어 free·left·over·cost 가 None."""
    ok = paseo.get("state") == "ok"
    if key_id is None:
        paseo_counts = paseo.get("total") if ok else None
        ext_counts = {}
        for row in extension_rows:
            for k, v in row["counts"].items():
                ext_counts[k] = ext_counts.get(k, 0) + v
    elif ok and "keys" in paseo:
        entry = paseo["keys"].get(key_id) or {}
        paseo_counts, ext_counts = entry.get("paseo", {}), entry.get("extension", {})
    else:
        paseo_counts = ext_counts = None
    extra = set(app_counts) | set(ext_counts or {}) | set(paseo_counts or {})
    kinds = list(shown) + sorted(k for k in extra
                                 if k not in shown and k not in HIDDEN_KINDS
                                 and (app_counts.get(k) or (ext_counts or {}).get(k)
                                      or (paseo_counts or {}).get(k)))
    rows = []
    for kind in kinds:
        p = None if paseo_counts is None else _number(paseo_counts.get(kind, 0))
        a = _number(app_counts.get(kind, 0))
        e = None if ext_counts is None else _number(ext_counts.get(kind, 0))
        total = _number((p or 0) + a + (e or 0))
        free = KIND_FREE.get(kind)
        price = KIND_PRICE.get(kind)
        over = max(0, total - free) if free is not None else None
        if kind in TIME_KINDS:
            cost = live_cost(total)      # 과금 초 → 달러(분당 0.05, 무료분 없음 — 12-02)
        else:
            cost = over * price / 1_000_000 if over is not None and price is not None else None
        rows.append({"kind": kind, "name": KIND_NAME.get(kind, kind), "price": price, "free": free,
                     "paseo": p, "app": a, "extension": e, "total": total,
                     "left": max(0, free - total) if free is not None else None, "over": over, "cost": cost})
    return {"month": month, "key_id": key_id, "paseo_known": paseo_counts is not None, "kinds": rows}


def pill_text(row, paseo_known, texts, language="ko"):
    """사용량 알약 글 (2026-11-01 리규형님 버튼 "글자·무료분, 넘으면 달러"). row = summarize 의 kinds 한 줄.
    texts = {"under": "{} {} / {}자", "over": "{} {}자 · {}자 넘음 · 약 {}달러", "plain": "{} {}자", "no_paseo": " · Paseo 빠짐",
    "time": "{} {} · 약 {}"} (messages.py pill_*). 반환 (글, 경고 여부) — 경고 = 무료분을 넘음(빨강).
    과금 초 줄(openaiSec, 12-02)은 "gpt-live-1.2 12분 34초 · 약 $0.63" — Paseo usagePillText 와 같은 글(리규형님 버튼 "시간과 금액
    둘 다", 무료분·빨강 없음. 이름표는 12-04 부터 Paseo 와 같은 모델 이름 — 요청 ebc1abe9, 12-19 부터 1.2 — 요청 aec9e44d).
    OpenAI 키가 없어 크레딧을 못 셀 때만 쓴다."""
    if row["kind"] in TIME_KINDS:
        text = texts["time"].format(row["name"], live_duration_text(row["total"], language), live_cost_text(row["total"]))
        return text + ("" if paseo_known else texts["no_paseo"]), False
    name, total = row["name"], group_digits(row["total"])
    if row["free"] is None:
        text, alert = texts["plain"].format(name, total), False
    elif row["over"]:
        cost = f"{row['cost']:.2f}" if row["cost"] is not None else "?"
        text, alert = texts["over"].format(name, total, group_digits(row["over"]), cost), True
    else:
        text, alert = texts["under"].format(name, total, group_digits(row["free"])), False
    if not paseo_known:
        text += texts["no_paseo"]
    return text, alert


def pill_row(summary, kind):
    """summarize 결과에서 그 종류 줄. 없으면(그 종류를 아무도 안 씀) 0 으로 채운 줄."""
    for row in summary["kinds"]:
        if row["kind"] == kind:
            return row
    free, price = KIND_FREE.get(kind), KIND_PRICE.get(kind)
    return {"kind": kind, "name": KIND_NAME.get(kind, kind), "price": price, "free": free, "paseo": None,
            "app": 0, "extension": 0, "total": 0, "left": free, "over": 0 if free is not None else None,
            "cost": 0.0 if (free is not None and price is not None) or kind in TIME_KINDS else None}


def credit_for(key_id, month, month_row, paseo, app_cycle_sec, now=None):
    """OpenAI key 의 이번 크레딧 주기 금액(12-03 요청 fc27a821) → (credit_of 결과, Paseo 몫을 아는가).
    이 앱 몫은 지금 원칙대로 자기 파일에서 실시간으로 넣고, Paseo 합계 안의 이 앱 사본은 뺀다(두 번 더하지 않게 — Paseo 합계는
    1분마다 늦게 쓰인다).
    - 출발점 주기: month_sec = month_row["total"] = summarize 의 openaiSec 줄(그 key 의 Paseo 몫 + 이 앱 실시간 + 확장 몫).
      Paseo 공식의 keys[id].counts(세 곳 전체 = paseo + "PC 읽기 앱" + "크롬 확장")에서 이 앱 사본만 실시간 값으로 바꾼 것과 같다.
    - 그 밖: cycle_sec = credit.keys[id] − creditSources["PC 읽기 앱"][id] + app_cycle_sec(이 앱 파일의 그 key 이번 주기 칸).
      합계 파일의 credit.cycle 이 지금 주기가 아니거나 칸이 없으면 이 앱 몫만, Paseo 몫은 모름(알약 " · Paseo 빠짐").
    month_row = pill_row(summary, "openaiSec"), paseo = read_paseo_usage 결과."""
    c = credit_cycle(now)
    month_known = month_row.get("paseo") is not None
    cr = paseo.get("credit")
    if cr is not None and cr["cycle"] == c["key"]:
        others = cr["keys"].get(key_id, 0) - cr["sources"].get(PASEO_APP_LABEL, {}).get(key_id, 0)
        cycle_sec, cycle_known = max(0, others) + (app_cycle_sec or 0), True
    else:
        cycle_sec, cycle_known = app_cycle_sec or 0, False
    credit = credit_of(key_id, month, month_row.get("total", 0), cycle_sec, now)
    return credit, (month_known if credit["anchored"] else cycle_known)


def credit_pill_text(credit, known, no_paseo):
    """크레딧 알약 글 "gpt-live-1.2 $16.83 / $100" (Paseo creditPillText) → (글, 경고 — 100달러를 넘음 = 빨강).
    no_paseo = Paseo 몫을 모를 때 붙이는 글(messages.py pill_no_paseo — 다른 알약과 같은 원칙)."""
    text = f"{CREDIT_PILL_NAME} {credit_text(credit)}" + ("" if known else no_paseo)
    return text, credit["usd"] > credit["limit"]


_KO_WEEKDAY = "월화수목금토일"
_EN_WEEKDAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_EN_MONTH = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _clock_text(dt, language, two_digit):
    """시각 글 — ko 는 Paseo 가 쓰는 Intl ko-KR 12시간제 그대로: "오후 5:00", 두 자리면 "오후 05:00", 0시 = "오전 12:00"
    (12-04 node toLocaleTimeString 실측). en 은 "5:00 PM"."""
    h12 = dt.hour % 12 or 12
    hour = f"{h12:02d}" if two_digit else str(h12)
    if language == "en":
        return f"{hour}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"
    return f"{'오전' if dt.hour < 12 else '오후'} {hour}:{dt.minute:02d}"


def _month_day(day, language):
    """date → "11월 17일" (Paseo creditRange 의 ko-KR month long·day numeric) / en "Nov 17"."""
    return f"{_EN_MONTH[day.month - 1]} {day.day}" if language == "en" else f"{day.month}월 {day.day}일"


def _parse_time(value):
    """Paseo 합계 파일 updatedAt("2026-12-04T08:30:18.860Z") → UTC datetime, 못 읽으면 None."""
    if not isinstance(value, str) or not value:
        return None
    try:
        return _as_utc(datetime.fromisoformat(value.replace("Z", "+00:00")))
    except (ValueError, TypeError):
        return None


def credit_lines(credit, known, key_tail, updated_at, texts, now=None, language="ko"):
    """사용량 창 맨 위 크레딧 줄(12-04 Claude State Bar 사전 승인 요청 ebc1abe9 — 리규형님 "PC앱 사용량칸도 파세오와 동일하게").
    Paseo client/speechUsageButton.tsx presentation()(노을 크레딧일 때)·creditRange()·resetLines() 의 글과 순서 그대로:
      "읽기 사용량 — gpt-live-1.2" · "키 끝 abcd" · "OpenAI 크레딧 11월 17일 ~ 12월 17일" · "대시보드 $16.83 + 노을 n분 n초" ·
      "모든 기기 합계 · 오후 05:30 기준" · 빈 줄 · "초기화 12월 17일 (목) 오후 5:00" · "12일 23시간 뒤 · 한국 17시"
    Paseo 는 금액을 머리줄 단추 글(알약)로 보이고 이 줄들은 그 마우스 설명이다 — 이 앱은 창 하나라 알약 글(credit_pill_text)을
    둘째 줄에 둔다. 출처별·다른 키 줄은 이 창 아래 표·호스트 줄이 이미 보여 줘서 뺀다.
    known = Paseo 몫을 아는가(credit_for) — 참 "모든 기기 합계", 거짓 "이 기기 몫만(합계가 아직 없거나 오래됨)".
    updated_at = Paseo 합계 파일 updatedAt(있으면 " · 오후 05:30 기준" — 이 PC 시각, Paseo toLocaleTimeString 처럼).
    texts = messages.py usage_credit_* + no_paseo (ko 는 Paseo 글자 그대로). now = 남은 시간 기준(시험용).
    반환 [(글, 모양)] — 모양 "title" 굵게 · "title_danger" 굵게 빨강 · "danger" 빨강 · None. ("", None) = 빈 줄."""
    now = _as_utc(now)
    pill, alert = credit_pill_text(credit, known, texts["no_paseo"])
    lines = [(texts["title_over"] if alert else texts["title"].format(CREDIT_PILL_NAME), "title_danger" if alert else "title"),
             (pill, "danger" if alert else None)]
    if key_tail:
        lines.append((texts["key"].format(key_tail), None))
    first, last = credit_days(credit)
    lines.append((texts["cycle"].format(_month_day(first, language), _month_day(last, language)), None))
    noeul = live_duration_text(credit["sec"], language)
    # 출발점 주기는 대시보드 금액 + 그 뒤 노을(Paseo: credit.base 가 있으면)
    lines.append((texts["detail_anchor"].format("$" + _usd_text(credit["base"]), noeul) if credit["base"]
                  else texts["detail"].format(noeul), None))
    updated = _parse_time(updated_at)
    when = texts["when"].format(_clock_text(updated.astimezone(), language, True)) if updated else ""
    lines.append(((texts["all"] if known else texts["self"]) + when, None))
    lines.append(("", None))
    # 초기화 — 한국 시각(Paseo resetLines: timeZone Asia/Seoul) "12월 17일 (목) 오후 5:00"
    at = credit["reset_at"]
    kst = at + _KST
    day = (f"{_EN_WEEKDAY[kst.weekday()]}, {_EN_MONTH[kst.month - 1]} {kst.day}" if language == "en"
           else f"{kst.month}월 {kst.day}일 ({_KO_WEEKDAY[kst.weekday()]})")
    lines.append((texts["reset"].format(day, _clock_text(kst, language, False)), None))
    # 남은 시간 — Paseo Math.max(0, Math.round(분)) · 일이 있으면 "n일 n시간", 시간이 있으면 "n시간 n분", 아니면 "n분"
    mins = max(0, math.floor((at - now).total_seconds() / 60 + 0.5))
    d, h, m = mins // 1440, (mins % 1440) // 60, mins % 60
    left = texts["left_dh"].format(d, h) if d else texts["left_hm"].format(h, m) if h else texts["left_m"].format(m)
    lines.append((texts["left"].format(left, CREDIT_RESET_HOUR_KST), None))
    return lines


# ════════════════════════════════════════════════════════════════════
# 받는 창구 — 크롬 확장이 자기 누적값을 보낸다 (127.0.0.1 에만 열림)
# ════════════════════════════════════════════════════════════════════

def peer_closed(sock):
    """요청을 보낸 쪽이 연결을 닫았나 — 기다리지 않고 본다(노을 길: 확장이 멈춤·건너뛰기로 요청을 끊으면 라이브 연결도 닫으려고).
    본문을 다 읽은 뒤라 읽을 거리가 생겼다면 닫힘(FIN → 엿보기 b"") 이나 끊김(RST → 오류)뿐이다."""
    import select
    import socket
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        if not readable:
            return False
        return sock.recv(1, socket.MSG_PEEK) == b""
    except (OSError, ValueError):
        return True


class UsageReceiver:
    """POST http://127.0.0.1:51888/v1/tts-usage 로 확장 기록을 받는다(GET /v1/health 는 살아 있는지만).

    - 내 PC 안(127.0.0.1)에서만 열린다. Origin 이 chrome-extension:// 로 시작할 때만 받는다 — 웹페이지는 Origin 을
      속일 수 없어서, 아무 페이지가 숫자를 바꿔 넣지 못한다. 받는 것은 숫자뿐이고 파일 경로·명령은 받지 않는다.
    - 따로 도는 스레드(daemon)라 앱이 끝나면 같이 끝난다. 포트를 다른 프로그램이 쓰고 있으면 start() 가 False.
    - on_report(source, label, months) 는 받은 스레드에서 불린다(Tk 를 만지지 말 것 — 로그 한 줄 정도).
    - on_reject(reason) — POST 를 거절할 때 까닭 이름만(origin_missing·origin_other·path·length·size·json·v·source·keys·
      months·write). 숫자·주소·Origin 값은 넘기지 않는다(2026-11-01 리규형님 버튼 "거절하면 까닭을 콘솔에" — 확장 몫이
      0 인 원인 찾기). 받은 스레드에서 불린다.
    - noeul(payload, cancelled) — POST /v1/tts/noeul(2026-11-18, 크롬 확장 대신 노을로 읽기 —
      noeul_live.handle_extension_request) → (상태 번호, Content-Type, 본문 bytes, 머리글 dict). 없으면 그 길은 404.
      cancelled() = 확장이 그 요청 연결을 닫았나(peer_closed). Origin 검사·크기 상한은 사용량 길과 같고, 거절 본문은
      {"ok":false,"code","error"}(확장이 error 를 화면에 그대로 쓴다). 요청마다 스레드가 따로라 겹쳐도 동시에 처리된다
      (노을 연결 상한 12 는 noeul_live). 거절 까닭은 log 로 한 줄(on_reject 는 사용량 길 전용).
    - noeul_stream — 확장 흘려받기 노을(2026-11-18 요청 20321079): noeul_live.ExtensionStreams 처럼 create(payload) ·
      stream(id, closed, begin, write) · result(id) · delete(id) 를 가진 것. 없으면 그 길들은 404.
      POST /v1/tts/noeul/stream · GET /v1/tts/noeul/stream/<id>(오디오 요소, 오는 대로 흘림) · GET …/<id>/result ·
      DELETE …/<id> · OPTIONS(브라우저 사전 확인). 맡기기 POST 는 Origin chrome-extension:// 만. 흘림·결과·취소는
      Origin 이 없어도 받는다 — 확장 오디오 요소의 GET 엔 Origin 이 안 붙는다(정정 요청 46919744 실측). 지키는 것은 일회용
      id 이고, 다른 웹사이트 출처가 붙어 오면 거절한다(_stream_id_origin_ok). 확장 출처가 붙어 오면 답에
      Access-Control-Allow-Origin(없어도 재생됨 — 확장 실측. 오디오 요소의 crossOrigin="anonymous" 는 필요).
    """

    def __init__(self, reports, host=RECEIVER_HOST, port=RECEIVER_PORT, on_report=None, log=None, on_reject=None,
                 noeul=None, noeul_stream=None):
        self.reports = reports
        self.host = host
        self.port = port
        self.on_report = on_report
        self.on_reject = on_reject
        self.noeul = noeul
        self.noeul_stream = noeul_stream
        self._log = log or (lambda msg: None)
        self._server = None
        self._thread = None

    def start(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "BluemingReadAloud"
            sys_version = ""

            def log_message(self, *args):   # 기본은 stderr 에 쓴다 — 설치본(창 없는 exe)엔 stderr 가 없다
                pass

            def _reply(self, code, body):
                raw = json.dumps(body).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if self.path == "/v1/health":
                    self._reply(200, {"ok": True})
                    return
                route = self._stream_route()
                if route is not None:
                    job_id, is_result = route
                    if is_result:
                        self._get_noeul_result(job_id)
                    else:
                        self._get_noeul_stream(job_id)
                    return
                self._reply(404, {"ok": False})

            # ── 확장 흘려받기 노을(2026-11-18 요청 20321079) ──
            def _stream_route(self):
                """흘림 id 길이면 (id, 결과 길이냐), 아니면 None. 확장이 주소에 ?… 를 붙여도 길만 본다."""
                from urllib.parse import urlsplit
                if receiver.noeul_stream is None:
                    return None
                found = _NOEUL_STREAM_ID.match(urlsplit(self.path).path)
                return (found.group(1), bool(found.group(2))) if found else None

            def _ext_origin(self):
                origin = str(self.headers.get("Origin", ""))
                return origin if origin.startswith("chrome-extension://") else None

            @staticmethod
            def _cors(origin):
                return {"Access-Control-Allow-Origin": origin, "Vary": "Origin",
                        "Access-Control-Expose-Headers": "X-Usage-Key"}

            def _stream_json(self, status, body, headers=None):
                extra = dict(headers or {})
                origin = self._ext_origin()
                if origin:
                    extra.update(self._cors(origin))
                extra["Cache-Control"] = "no-store"
                self._send(status, "application/json", json.dumps(body, ensure_ascii=False).encode("utf-8"), extra)

            def _stream_refuse(self, status, code, reason):
                receiver._log(f"[노을] 크롬 확장 흘림 요청 거절: {reason}")
                self._stream_json(status, {"ok": False, "code": code, "error": f"요청이 올바르지 않습니다({reason})"})

            def _stream_id_origin_ok(self):
                """흘림·결과·취소 길(id 를 아는 쪽)의 출처 검사 — Origin 이 없거나("null" 포함) 확장이면 받는다.
                확장 오디오 요소의 GET 에는 Origin 이 붙지 않는다(확장 실측 11-18, 정정 요청 46919744 — 모든 사이트 권한이
                있어 크롬이 출처 검사에서 뺀다). 지키는 것은 추측할 수 없는 일회용 id(24자 무작위 · 한 번 흘리면 끝 · 안 열리면
                10분 뒤 버림). 다른 웹사이트 출처가 붙어 오면(웹페이지가 crossOrigin 으로 부름) 거절한다.
                새 작업을 만드는(과금) 맡기기 POST 는 여전히 확장 출처만 받는다(_read_noeul_body)."""
                origin = str(self.headers.get("Origin", "")).strip()
                if not origin or origin == "null" or origin.startswith("chrome-extension://"):
                    return True
                self._stream_refuse(403, "origin", "origin_other")
                return False

            def _post_noeul_stream(self):
                found = self._read_noeul_body(self._stream_refuse)
                if found is None:
                    return
                try:
                    status, body, headers = receiver.noeul_stream.create(found[0])
                except Exception as e:
                    receiver._log(f"[노을] 크롬 확장 흘림 맡기기 처리 오류: {type(e).__name__}")
                    status, body, headers = 500, {"ok": False, "code": "internal", "error": "PC 읽기 앱 내부 오류"}, {}
                self._stream_json(status, body, headers)

            def _get_noeul_stream(self, job_id):
                """오디오 요소의 GET — 브라우저가 Range: bytes=0- 를 붙여도 200 으로 처음부터 준다(206 안 씀).
                길이를 모르니 Content-Length 없이 보내고 다 보내면 연결을 닫는다(HTTP/1.0 응답)."""
                if not self._stream_id_origin_ok():
                    return
                origin = self._ext_origin()      # 확장 출처가 붙어 왔을 때만 허용 출처 머리글(없어도 재생됨 — 확장 실측)
                connection = self.connection

                def begin():
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/wav")
                    for name, value in (self._cors(origin) if origin else {}).items():
                        self.send_header(name, value)
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Connection", "close")
                    self.end_headers()

                def write(data):
                    if data:
                        self.wfile.write(data)

                try:
                    refused = receiver.noeul_stream.stream(job_id, lambda: peer_closed(connection), begin, write)
                except Exception as e:
                    receiver._log(f"[노을] 크롬 확장 흘림 처리 오류: {type(e).__name__}")
                    return
                if refused is not None:
                    self._stream_json(*refused)

            def _get_noeul_result(self, job_id):
                if not self._stream_id_origin_ok():
                    return
                self._stream_json(*receiver.noeul_stream.result(job_id))

            def do_DELETE(self):
                self._read_body_first()   # 본문이 있으면 먼저 읽어 둔다(읽지 않고 닫으면 Windows 가 RST)
                route = self._stream_route()
                if route is None or route[1]:
                    self._reply(404, {"ok": False})
                    return
                if not self._stream_id_origin_ok():
                    return
                self._stream_json(*receiver.noeul_stream.delete(route[0]))

            def do_OPTIONS(self):
                """브라우저 사전 확인 — 확장의 fetch 는 보통 host_permissions 로 건너뛰지만 어느 문맥에서 불러도 되게."""
                from urllib.parse import urlsplit
                origin = self._ext_origin()
                path = urlsplit(self.path).path
                if receiver.noeul_stream is None or origin is None or not (
                        path == NOEUL_STREAM_PATH or _NOEUL_STREAM_ID.match(path)):
                    self._reply(404, {"ok": False})
                    return
                self.send_response(204)
                for name, value in self._cors(origin).items():
                    self.send_header(name, value)
                self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def _reject(self, code, reason):
                if receiver.on_reject:
                    try:
                        receiver.on_reject(reason)
                    except Exception:
                        pass
                self._reply(code, {"ok": False, "reason": reason})

            def _send(self, code, content_type, raw, headers=None):
                try:
                    self.send_response(code)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(raw)))
                    for name, value in (headers or {}).items():
                        self.send_header(name, value)
                    self.end_headers()
                    self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass   # 확장이 먼저 끊었다(기다림 초과 등) — 받은 소리는 버린다

            def _noeul_refuse(self, status, code, reason):
                receiver._log(f"[노을] 크롬 확장 요청 거절: {reason}")
                raw = json.dumps({"ok": False, "code": code, "error": f"요청이 올바르지 않습니다({reason})"},
                                 ensure_ascii=False).encode("utf-8")
                self._send(status, "application/json", raw)

            def _read_noeul_body(self, refuse):
                """노을 길 본문 → (payload, origin). 거절했으면 None(refuse(상태 번호, code, 까닭) 로 이미 답함).
                본문을 먼저 다 읽고 Origin 을 본다 — 읽지 않고 답한 뒤 닫으면 보내던 쪽엔 403 대신 연결 끊김으로 보일 수 있다."""
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    refuse(400, "bad_request", "length")
                    return None
                if length < 0 or length > RECEIVER_MAX_BYTES:
                    refuse(413, "size", "size")
                    return None
                raw_body = self.rfile.read(length)
                origin = str(self.headers.get("Origin", ""))
                if not origin.startswith("chrome-extension://"):
                    refuse(403, "origin", "origin_other" if origin else "origin_missing")
                    return None
                try:
                    payload = json.loads(raw_body.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    refuse(400, "bad_request", "json")
                    return None
                return payload, origin

            def _post_noeul(self):
                found = self._read_noeul_body(self._noeul_refuse)
                if found is None:
                    return
                payload = found[0]
                connection = self.connection
                try:
                    status, content_type, raw, headers = receiver.noeul(payload, lambda: peer_closed(connection))
                except Exception as e:
                    receiver._log(f"[노을] 크롬 확장 요청 처리 오류: {type(e).__name__}")
                    raw = json.dumps({"ok": False, "code": "internal", "error": "PC 읽기 앱 내부 오류"},
                                     ensure_ascii=False).encode("utf-8")
                    status, content_type, headers = 500, "application/json", {}
                self._send(status, content_type, raw, headers)

            def _read_body_first(self):
                """거절하기 전에 보낸 본문을 먼저 읽어 둔다. 읽지 않은 데이터가 남은 채 닫으면 Windows 가 연결을 끊어(RST)
                보낸 쪽엔 404·403 대신 연결 끊김이 간다(11-18 시험 실측 — 기준본 14번 중 0번, 노을 직접 읽기를 더한 뒤
                17번 중 6번 실패). 길이가 없거나 틀렸거나 상한을 넘으면 읽지 않는다(None). 거절 순서·까닭은 그대로다."""
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    return None
                if length < 0 or length > RECEIVER_MAX_BYTES:
                    return None
                return self.rfile.read(length)

            def do_POST(self):
                if self.path == NOEUL_PATH and receiver.noeul is not None:
                    self._post_noeul()
                    return
                if self.path == NOEUL_STREAM_PATH and receiver.noeul_stream is not None:
                    self._post_noeul_stream()
                    return
                body = self._read_body_first()
                if self.path != RECEIVER_PATH:
                    self._reject(404, "path")
                    return
                origin = str(self.headers.get("Origin", ""))
                if not origin.startswith("chrome-extension://"):
                    self._reject(403, "origin_other" if origin else "origin_missing")
                    return
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    self._reject(400, "length")
                    return
                if length < 0 or length > RECEIVER_MAX_BYTES:
                    self._reject(413, "size")
                    return
                try:
                    payload = json.loads(body.decode("utf-8"))   # 길이가 맞으면 _read_body_first 가 이미 읽었다
                except (ValueError, UnicodeDecodeError):
                    self._reject(400, "json")
                    return
                try:
                    ok, info = receiver.reports.accept(payload)
                except Exception as e:
                    receiver._log(f"[사용량] 확장 기록 저장 실패: {e}")
                    self._reject(500, "write")
                    return
                if not ok:
                    self._reject(400, info)
                    return
                if receiver.on_report:   # 답보다 먼저 — 답을 받은 쪽이 보면 이미 알림이 끝나 있게(콘솔 한 줄이라 빠르다)
                    try:
                        receiver.on_report(info, _clean_label(payload.get("label")), payload.get("months"))
                    except Exception:
                        pass
                self._reply(200, {"ok": True})

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = False   # 윈도우의 SO_REUSEADDR 는 남이 같은 포트를 가로채게 둔다 — 끈다

        try:
            self._server = Server((self.host, self.port), Handler)
        except OSError as e:
            self._log(f"[사용량] 받는 창구를 열지 못했습니다({self.host}:{self.port}): {e}")
            self._server = None
            return False
        self.port = self._server.server_address[1]   # port=0(시험)이면 실제로 받은 번호
        self._thread = threading.Thread(target=self._server.serve_forever, name="tts-usage-receiver", daemon=True)
        self._thread.start()
        return True

    @property
    def running(self):
        return self._server is not None

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

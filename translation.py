# -*- coding: utf-8 -*-
"""주 언어가 아닌 문장을 번역해서 읽기 (2026-09-29 추가).

규칙 (2026-09-29 사용자 확정)
  - 판별 단위는 문장. 주 언어 글자가 한 글자도 없는 문장만 번역한다.
    비율 기준(예: "주 언어 90% 미만")은 쓰지 않는다 — "React 컴포넌트에서 useState hook을 쓰면 됩니다" 는
    공백 빼고 영어 17자·한글 12자(한글 41%)라, 비율로 자르면 멀쩡한 한국어 문장이 번역으로 넘어간다.
    "한글이 한 글자라도 있으면 그대로" 로 자르면 한국어 문장 속 영어(대부분 용어·이름)는 저절로 남는다.
  - 주 언어 = 읽어 주는 음성의 언어. 음성 목록이 한국어뿐(whisperer.KOREAN_VOICES)이라 주 언어 글자 = 한글.
    다른 언어 음성이면 번역하지 않는다(supports).
  - 번역은 Gemini 글 모델, Gemini API(generativelanguage.googleapis.com) 를 API 키로 부른다.
    Gemini 3.5 Live Translate 는 음성→음성 전용(글 입력 없음)이라 쓸 수 없다.
    처음엔 서비스 계정(Vertex AI)으로 만들었다가 같은 날 사용자 결정으로 키 방식으로 바꿨다. 키는 TTS 키와 따로다 —
    구글이 Gemini 키는 서비스 계정에 묶게 하고 묶인 키는 TTS 를 못 부른다(실측: Gemini 키로 TTS 401,
    TTS 키로 Gemini 403). 그래서 인증 창에 키 두 칸(whisperer.show_api_key_dialog).
  - 2026-11-18 리규형님: 번역 공급자를 Paseo 처럼 고른다 — Google(Gemini)·OpenAI·Claude(인증 창 맨 위).
    OpenAI·Claude 의 모델·요청 모양·다시 보내기 규칙은 Paseo server/presentation/translate.ts·openaiText.ts 그대로.
    번역 지시문(SYSTEM_INSTRUCTION)은 이 앱 것 — Paseo 지시문은 "AI 생각 상자"용이다. make_translator 가 고른 공급자 번역기를 만든다.
  - 번역이 실패하면 그 조각을 읽을 차례에 읽기를 멈추고 알린다 → tts_engine.SegmentFailed.
    요청 하나가 TIMEOUT(10초)을 넘으면 실패다(2026-11-18 리규형님 "Paseo 와 같은 10초" — 처음엔 3초, 9-29 Gemini 실측 0.87~1.55초).
    거절·형식 오류는 같은 요청을 한 번만 다시 보낸다(Paseo translateBatch, 10-13 리규형님 결정).
  - 설정 창 체크(translate_enabled), 처음 값은 켬.

구현하며 정한 것 (2026-09-29 사용자에게 알림)
  - 숫자·기호만 있는 문장, URL 대체 문구(readaloud_text.URL_REPLACEMENT "HTTP URL.")는 번역하지 않는다.
  - 이어진 번역 대상 문장은 한 덩어리로 묶어(문맥 유지) 조각당 요청 한 번에 보낸다.
  - 번역 지시: 코드·식별자·파일명·명령어·제품명·프로그래밍 용어는 원문 그대로.
  - 번역 결과는 읽기 한 번(세션) 동안만 기억한다(make_translating_synthesize 안).

어디에 끼는가 (whisperer.speak_text)
  2026-10-28 부터 문단 단위: readaloud_text.split_paragraphs_for_reading(keep_whole=plan) 이 번역할 문장이 있는 문단을
  나누지 않고 "raw"(변환 전 글, 주소는 "URL" 로 가림)를 담는다 → mark_for_translation 이 그 조각의 text 를 raw 로
  바꾼다 → make_translating_synthesize 가 그 조각만 번역 → 읽기용 변환(spoken_text.make_spoken_text) → 합성.
  (그 전에는 줄 단위 split_for_reading(keep_raw=True) 를 썼다 — 판별 규칙 "한글 없는 문장만" 은 그대로다)
  엔진(tts_engine)은 모른다. 엔진의 소리 캐시 키가 (글, 속도)라 raw 가 키가 되고, 이동 뒤 되돌아와도 다시 번역하지 않는다.
  형광펜은 조각 번호·원문 위치로 칠하므로 그대로 원문(영어) 위에 칠해진다.
"""

import json
import re
import threading

import readaloud_text
from tts_engine import SegmentFailed

__all__ = [
    "MODEL", "API_BASE", "TIMEOUT", "KEY_CHECK_TIMEOUT", "PROVIDERS", "OPENAI_MODEL", "ANTHROPIC_MODEL",
    "TranslationError", "GeminiTranslator", "OpenAITranslator", "ClaudeTranslator", "MissingTranslator",
    "make_translator", "check_gemini_key", "check_anthropic_key",
    "supports", "has_primary", "needs_translation", "sentence_spans", "plan", "translate_segment",
    "mark_for_translation", "make_translating_synthesize",
]

MODEL = "gemini-3.5-flash-lite"   # 2026-09 Gemini API 문서가 새 프로젝트에 권하는 저지연 모델(정식판)
API_BASE = "https://generativelanguage.googleapis.com/v1beta"
# 번역 요청 하나의 제한 시간(초). 2026-11-18 리규형님 "Paseo 와 같은 10초"(Paseo translate.ts REQUEST_TIMEOUT_MS) —
# 처음엔 3초(2026-09-29 Gemini 실측 0.87~1.55초). 넘으면 그 조각 차례에 읽기를 멈추고 알린다.
TIMEOUT = 10.0
# 인증 창 "저장" 때 키 확인 요청의 제한 시간 — 예전 번역 제한 그대로 3초(Tk 화면에서 바로 하므로 짧게). 번역 10초와 따로 둔다.
KEY_CHECK_TIMEOUT = 3.0

PROVIDERS = ("google", "openai", "anthropic")   # 번역 공급자 — Paseo shared/presentation/speech.ts translateProviderSchema
OPENAI_MODEL = "gpt-4.1-mini"                   # Paseo server/presentation/openaiText.ts:3
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
ANTHROPIC_MODEL = "claude-haiku-5-5"            # Paseo server/presentation/translate.ts:13 (기획서 지정값)
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODELS_URL = "https://api.anthropic.com/v1/models"   # 키 확인(모델 목록 — 과금 없음)
ANTHROPIC_VERSION = "2023-06-01"                # Paseo translate.ts:82
ANTHROPIC_MAX_TOKENS = 128_000                  # Paseo translate.ts:88 (Haiku 5.5 공식 최대 출력)
ANTHROPIC_CHUNK = 5                             # Paseo translate.ts ANTHROPIC_CHUNK — 5문장씩 나눠 동시에(10-14 리규형님 결정)

SYSTEM_INSTRUCTION = (
    "You translate text for a Korean text-to-speech reader. "
    "The user message is a JSON array of strings. Translate each string into natural Korean and return "
    "a JSON array of the same length, in the same order. "
    "Keep code, identifiers, file names, commands, product names and programming terms exactly as written. "
    "Return only the JSON array."
)


class TranslationError(Exception):
    """번역 요청이 실패했거나 응답 모양이 이상하다."""


# ════════════════════════════════════════════════════════════════════
# 판별 — 어느 문장을 번역하나
# ════════════════════════════════════════════════════════════════════

# 한글: 자모(1100-11FF) · 호환 자모(3130-318F) · 음절(AC00-D7A3)
_HANGUL = re.compile("[ᄀ-ᇿ㄰-㆏가-힣]")
# 문장 경계: 문장부호 뒤 공백, 또는 줄바꿈. 경계 자체(공백·줄바꿈)는 어느 문장에도 넣지 않는다.
_BOUNDARY = re.compile("(?<=[.!?…。！？])[ \t 　]+|[ \t 　]*\r?\n[ \t 　\r\n]*")


# 주소를 가린 낱말 "URL"(spoken_text.mask_urls) — 낱말 하나일 때만(CURLY 같은 낱말 속은 아님)
_URL_WORD = re.compile(r"(?<![A-Za-z])URL(?![A-Za-z])")


def supports(lang):
    """음성 언어("ko-KR")가 번역을 지원하는 주 언어인가. 지금은 한국어만(주 언어 글자 = 한글)."""
    return (lang or "").lower().split("-")[0] == "ko"


def has_primary(text):
    """주 언어(한국어) 글자가 하나라도 있나."""
    return bool(_HANGUL.search(text or ""))


def needs_translation(sentence):
    """이 문장을 번역하나 — 한글이 한 글자도 없고, 번역할 글자(문자)가 있을 때.

    숫자·기호뿐인 문장, URL 대체 문구만 있는 문장은 번역하지 않는다 — 옛 줄 단위 경로의 "HTTP URL." 과
    문단 단위 경로(2026-10-28, readaloud_text.split_paragraphs_for_reading)가 주소를 가린 "URL" 둘 다.
    """
    s = (sentence or "").strip()
    if not s or has_primary(s):
        return False
    rest = _URL_WORD.sub("", s.replace(readaloud_text.URL_REPLACEMENT, ""))
    return any(c.isalpha() for c in rest)


def sentence_spans(text):
    """글 → 문장 구간 [(시작, 끝)] (반열린, 앞뒤 공백 제외). 경계는 문장부호 뒤 공백과 줄바꿈."""
    spans = []
    pos = 0
    for m in _BOUNDARY.finditer(text):
        if m.start() > pos:
            spans.append((pos, m.start()))
        pos = m.end()
    if pos < len(text):
        spans.append((pos, len(text)))
    # 앞뒤 공백을 뗀다(경계 정규식이 못 먹은 앞머리 공백 등)
    out = []
    for s, e in spans:
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        if s < e:
            out.append((s, e))
    return out


def plan(text):
    """조각 글 → 번역할 구간 [(시작, 끝)]. 이어진 번역 대상 문장은 한 구간으로 묶는다(사이 공백·줄바꿈 포함)."""
    runs = []
    prev_selected = False
    for s, e in sentence_spans(text or ""):
        if needs_translation(text[s:e]):
            if prev_selected:
                runs[-1] = (runs[-1][0], e)
            else:
                runs.append((s, e))
            prev_selected = True
        else:
            prev_selected = False
    return runs


def translate_segment(text, translate):
    """조각 글에서 번역 대상 구간만 번역해 끼워 넣은 글을 돌려준다. 대상이 없으면 그대로.

    translate(list[str]) -> list[str] (같은 길이). 실패하면 예외가 그대로 올라간다.
    """
    runs = plan(text)
    if not runs:
        return text
    sources = [text[s:e] for s, e in runs]
    outs = translate(sources)
    if not isinstance(outs, list) or len(outs) != len(sources) or not all(isinstance(o, str) for o in outs):
        raise TranslationError(f"번역 결과 개수가 맞지 않습니다 (보냄 {len(sources)}, 받음 {outs!r:.200})")
    parts = []
    pos = 0
    for (s, e), out in zip(runs, outs):
        parts.append(text[pos:s])
        parts.append(out.strip())
        pos = e
    parts.append(text[pos:])
    return "".join(parts)


# ════════════════════════════════════════════════════════════════════
# 번역기 — 공급자 셋(Gemini·OpenAI·Claude). 고르는 건 make_translator
# ════════════════════════════════════════════════════════════════════

def _new_session():
    import requests   # google-cloud-texttospeech 가 이미 끌고 온 패키지(requirements.txt 에도 적어 둠)
    return requests.Session()


class _Retry(TranslationError):
    """거절·형식 오류 — 같은 요청을 한 번만 다시 보낸다(Paseo translate.ts translateBatch, 10-13 리규형님 결정).
    시간 초과·HTTP 오류·키가 섞인 응답은 다시 보내지 않는다(그건 TranslationError)."""


def _strip_code_fence(raw):
    """응답을 감싼 ```json … ``` 를 벗긴다 — Paseo translate.ts stripCodeFence(Haiku 5.5 가 가끔 감싼다, 10-12 실측 7번 중 3번)."""
    m = re.match(r"^```[A-Za-z]*[ \t]*\r?\n([\s\S]*?)\r?\n?```$", raw.strip())
    return m.group(1) if m else raw


def _restore_source_backslashes(source, translated):
    """Claude 가 원문 경로의 역슬래시를 두 겹으로 돌려준 것만 원문 토큰과 대조해 되돌린다 — Paseo restoreSourceBackslashes."""
    for token in re.findall(r"[^\s\"`'<>]*\\[^\s\"`'<>]+", source):
        translated = translated.replace(token.replace("\\", "\\\\"), token)
    return translated


def _parse_translations(raw, texts, key):
    """응답 글 → 번역 목록. Paseo translateOnce 의 공통 검사(JSON 배열·같은 개수·빈 번역 없음·키 섞임 없음)."""
    try:
        out = json.loads(_strip_code_fence(raw))
    except ValueError:
        raise _Retry("번역 응답 형식 오류(JSON 아님)") from None
    if not isinstance(out, list):
        raise _Retry("번역 응답 형식 오류(배열 아님)")
    if len(out) != len(texts):
        raise _Retry(f"번역 응답 형식 오류(문장 수 {len(out)}/{len(texts)})")
    if not all(isinstance(t, str) and t.strip() for t in out):
        raise _Retry("번역 응답 형식 오류(빈 번역)")
    if key and any(key in t for t in out):
        raise TranslationError("번역 응답 형식 오류(응답에 키가 섞임)")
    return out


def _twice(once, texts):
    """once(texts) 가 _Retry 로 실패하면 한 번만 다시. 두 번째도 실패면 Paseo 처럼 " · 다시 보내도 실패" 를 붙인다."""
    try:
        return once(texts)
    except _Retry:
        try:
            return once(texts)
        except TranslationError as second:
            raise TranslationError(f"{second} · 다시 보내도 실패") from None


class GeminiTranslator:
    """translate(list[str]) -> list[str]. Gemini API generateContent 를 API 키(x-goog-api-key 머리글)로 부른다.

    키를 URL(?key=)에 넣지 않는다 — 오류 로그·예외 문구에 URL 이 찍혀도 키가 새지 않게.
    session 은 테스트가 가짜를 넣을 때만 준다.
    """

    def __init__(self, api_key, model=MODEL, timeout=TIMEOUT, session=None):
        if not api_key:
            raise TranslationError("Gemini 키가 없습니다")
        self.url = f"{API_BASE}/models/{model}:generateContent"
        self.model = model
        self._key = api_key
        self._headers = {"x-goog-api-key": api_key}
        self._session = session or _new_session()
        self._timeout = timeout

    def __call__(self, texts):
        return _twice(self._once, list(texts))

    def _once(self, texts):
        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(texts, ensure_ascii=False)}]}],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
                "responseSchema": {"type": "ARRAY", "items": {"type": "STRING"}},
            },
        }
        try:
            resp = self._session.post(self.url, json=body, headers=self._headers, timeout=self._timeout)
        except Exception as e:
            raise TranslationError(f"번역 요청 실패: {e}") from e
        if resp.status_code != 200:
            raise TranslationError(f"번역 요청 실패 (HTTP {resp.status_code}): {_error_message(resp)}")
        try:
            parts = resp.json()["candidates"][0]["content"]["parts"]
            raw = "".join(p.get("text", "") for p in parts if not p.get("thought"))   # Paseo 처럼 생각 조각은 뺀다
        except Exception as e:
            raise _Retry(f"번역 응답을 읽지 못했습니다: {e}") from e
        return _parse_translations(raw, texts, self._key)


class OpenAITranslator:
    """OpenAI 글 모델 번역 — Paseo openaiText.ts 와 같은 요청(chat completions, temperature 0)."""

    def __init__(self, api_key, model=OPENAI_MODEL, timeout=TIMEOUT, session=None):
        if not api_key:
            raise TranslationError("OpenAI 키가 없습니다")
        self.model = model
        self._key = api_key
        self._session = session or _new_session()
        self._timeout = timeout

    def __call__(self, texts):
        return _twice(self._once, list(texts))

    def _once(self, texts):
        body = {"model": self.model, "temperature": 0, "messages": [
            {"role": "system", "content": SYSTEM_INSTRUCTION},
            {"role": "user", "content": json.dumps(texts, ensure_ascii=False)},
        ]}
        try:
            resp = self._session.post(OPENAI_URL, json=body, headers={"Authorization": f"Bearer {self._key}"},
                                      timeout=self._timeout)
        except Exception as e:
            raise TranslationError(f"번역 요청 실패: {e}") from e
        if resp.status_code != 200:
            raise TranslationError(f"OpenAI HTTP {resp.status_code}")
        try:
            choice = resp.json()["choices"][0]
            message = choice.get("message") or {}
            value = message.get("content")
        except Exception:
            raise TranslationError("OpenAI 응답 형식 오류") from None
        # Paseo openaiText: 끝난 이유·거절·글 아님·키 섞임은 "OpenAI 응답 형식 오류"로 끝낸다(다시 보내지 않는다)
        if choice.get("finish_reason") != "stop" or message.get("refusal") or not isinstance(value, str) or self._key in value:
            raise TranslationError("OpenAI 응답 형식 오류")
        return _parse_translations(value, texts, self._key)


class ClaudeTranslator:
    """Claude 번역 — Paseo translate.ts 의 anthropic 요청 그대로. 5문장보다 많으면 5개씩 나눠 동시에 보낸다(ANTHROPIC_CHUNK).
    나눈 요청은 각자 새 세션을 쓴다(requests 세션은 여러 스레드가 함께 쓰라고 만든 것이 아니다). session 은 시험용."""

    def __init__(self, api_key, model=ANTHROPIC_MODEL, timeout=TIMEOUT, session=None, chunk=ANTHROPIC_CHUNK):
        if not api_key:
            raise TranslationError("Claude 키가 없습니다")
        self.model = model
        self._key = api_key
        self._session_for = (lambda: session) if session is not None else _new_session
        self._timeout = timeout
        self._chunk = chunk

    def __call__(self, texts):
        texts = list(texts)
        groups = [texts[i:i + self._chunk] for i in range(0, len(texts), self._chunk)] or [texts]
        if len(groups) == 1:
            return _twice(self._once, texts)
        results, errors = [None] * len(groups), [None] * len(groups)

        def run(i):
            try:
                results[i] = _twice(self._once, groups[i])
            except Exception as e:
                errors[i] = e

        threads = [threading.Thread(target=run, args=(i,), name="claude-translate", daemon=True) for i in range(len(groups))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for e in errors:
            if e is not None:
                raise e if isinstance(e, TranslationError) else TranslationError(str(e))
        return [t for group in results for t in group]

    def _once(self, texts):
        # Haiku 5.5 는 temperature 를 받지 않는다(Paseo translate.ts:84 — 넣으면 HTTP 400)
        body = {"model": self.model, "system": SYSTEM_INSTRUCTION, "max_tokens": ANTHROPIC_MAX_TOKENS,
                "messages": [{"role": "user", "content": json.dumps(texts, ensure_ascii=False)}]}
        headers = {"x-api-key": self._key, "anthropic-version": ANTHROPIC_VERSION}
        try:
            resp = self._session_for().post(ANTHROPIC_URL, json=body, headers=headers, timeout=self._timeout)
        except Exception as e:
            raise TranslationError(f"번역 요청 실패: {e}") from e
        if resp.status_code != 200:
            raise TranslationError(f"Anthropic HTTP {resp.status_code}")
        try:
            data = resp.json()
        except Exception:
            raise _Retry("번역 응답 형식 오류(JSON 아님)") from None
        if data.get("stop_reason") == "refusal":   # 안전 검사 거절은 HTTP 200 + refusal(Paseo 주석) — 한 번 다시
            category = (data.get("stop_details") or {}).get("category")
            raise _Retry("번역 거절됨(안전 검사" + (f": {category}" if category else "") + ")")
        if data.get("stop_reason") != "end_turn":
            raise _Retry(f"번역 응답 형식 오류(끝난 이유 {data.get('stop_reason') or '없음'})")
        raw = "".join(p.get("text", "") for p in (data.get("content") or []) if p.get("type") == "text")
        out = _parse_translations(raw, texts, self._key)
        return [_restore_source_backslashes(s, t) for s, t in zip(texts, out)]


def _error_message(resp):
    try:
        return resp.json()["error"]["message"][:300]
    except Exception:
        return (resp.text or "")[:300]


def check_gemini_key(api_key, model=MODEL, timeout=KEY_CHECK_TIMEOUT, session=None):
    """인증 창 "설정" 때 Gemini 키가 맞는지 확인한다 — 모델 정보 요청(GET) 한 번. 틀리면 TranslationError.

    실측(2026-09-29): Gemini 키 200(0.49초), TTS 키 403 — 두 칸을 바꿔 넣어도 잡힌다.
    """
    if not api_key:
        raise TranslationError("Gemini 키가 없습니다")
    session = session or _new_session()
    try:
        resp = session.get(f"{API_BASE}/models/{model}", headers={"x-goog-api-key": api_key}, timeout=timeout)
    except Exception as e:
        raise TranslationError(f"확인 요청 실패: {e}") from e
    if resp.status_code != 200:
        raise TranslationError(f"HTTP {resp.status_code}: {_error_message(resp)}")


class MissingTranslator:
    """번역기를 만들지 못했을 때(인증 오류 등) 넣는 자리. 부르면 항상 실패 → 사용자 결정대로 그 조각에서 멈추고 알림."""

    def __init__(self, reason):
        self.reason = reason

    def __call__(self, texts):
        raise TranslationError(f"번역기를 준비하지 못했습니다: {self.reason}")


def check_anthropic_key(api_key, timeout=KEY_CHECK_TIMEOUT, session=None):
    """인증 창 "저장" 때 Claude 키를 한 번 확인한다 — 모델 목록 조회(과금 없음). 틀리면 TranslationError.
    Paseo 는 짧은 번역 한 번으로 확인하지만, 이 앱은 Google·OpenAI 키처럼 과금 없는 조회로 맞춘다(11-18 리규형님 "Google 키처럼").
    문장은 오류 종류(error.type)만 — 설명문(message)엔 키 일부가 들어갈 수 있다."""
    if not api_key:
        raise TranslationError("Claude 키가 없습니다")
    session = session or _new_session()
    try:
        resp = session.get(ANTHROPIC_MODELS_URL, headers={"x-api-key": api_key, "anthropic-version": ANTHROPIC_VERSION},
                           timeout=timeout)
    except Exception as e:
        raise TranslationError(f"확인 요청 실패: {type(e).__name__}") from e
    if resp.status_code != 200:
        try:
            kind = resp.json()["error"]["type"]
        except Exception:
            kind = ""
        raise TranslationError(f"HTTP {resp.status_code}" + (f" {kind}" if kind else ""))


def make_translator(provider, *, gemini_key=None, openai_key=None, anthropic_key=None):
    """고른 번역 공급자의 번역기. 키가 없거나 만들지 못하면 MissingTranslator — 읽기는 되고, 번역할 문장에서 멈추고 알린다."""
    name, key, cls = {
        "openai": ("OpenAI", openai_key, OpenAITranslator),
        "anthropic": ("Claude", anthropic_key, ClaudeTranslator),
    }.get(provider, ("Gemini", gemini_key, GeminiTranslator))
    if not key:
        return MissingTranslator(f"{name} 키가 설정되지 않았습니다 (설정 창 → 인증 설정)")
    try:
        return cls(key)
    except Exception as e:
        return MissingTranslator(str(e))


# ════════════════════════════════════════════════════════════════════
# 읽기에 끼우기
# ════════════════════════════════════════════════════════════════════

def mark_for_translation(segments):
    """split_for_reading(keep_raw=True) 결과를 고친다: 번역할 문장이 있는 조각은 text 를 raw(변환 전 글)로 바꾼다.

    모든 조각에서 "raw" 키는 뺀다(엔진·UI 가 보는 모양을 예전과 같게). 번역 대상 raw 글의 집합을 돌려준다.
    번역 대상이 아닌 조각의 text(변환 뒤)가 이 집합의 글과 같아질 일은 없다 — 대상 raw 에는 한글이 없는 문장이
    있고, 읽기용 변환은 한글을 새로 만들지 않으므로 대상이 아닌 조각의 text 에는 그런 문장이 없다.
    """
    raw_texts = set()
    for seg in segments:
        raw = seg.pop("raw", None)
        if raw and plan(raw):
            seg["text"] = raw
            raw_texts.add(raw)
    return raw_texts


def make_translating_synthesize(synthesize, translate, prepare, raw_texts, log=None, on_translated=None):
    """synthesize(text, rate) 를 감싼다. text 가 raw_texts 에 있으면 번역 → prepare(읽기용 변환) → 합성.

    번역 실패는 tts_engine.SegmentFailed 로 바꿔 던진다(엔진이 그 조각 차례에 멈춘다).
    합성 실패는 예전처럼 그대로 올라간다(엔진이 그 조각만 건너뛴다).
    번역 결과는 이 함수(= 읽기 한 번) 안에서만 기억한다. 속도는 합성이 아니라 재생에서 적용하므로 번역 키는 글뿐이다.
    돌려주는 함수에 translated_of(글) 가 붙어 있다 — 그 조각 글의 번역문(읽기용 변환 전, 막에 쓸 글)이나 None.
      whisperer 가 원문 위 번역문 막(source_highlight caption)에 쓴다. 어느 스레드에서 불러도 된다(락).
    on_translated(글): 번역이 막 끝났을 때 합성 스레드에서 부른다(빨리 돌아와야 한다 — whisperer 는 gui_queue 에 넣기만).
      ⚠️ 첫 조각은 번역보다 "그 조각 칠하기"(segment 알림)가 먼저다(2026-09-29 실사용 로그: 형광펜 칠하기 → 번역 도착 순).
         그래서 segment 알림 때 translated_of 만 보면 첫 조각은 늘 번역문이 없다 → 도착 알림으로 다시 칠한다.
    """
    log = log or (lambda msg: None)
    cache = {}      # 조각 글(raw) → (번역문, 읽기용 변환한 글)
    lock = threading.Lock()

    def prepared(text):
        if text not in raw_texts:
            return text
        with lock:
            done = cache.get(text)
        if done is None:
            try:
                translated = translate_segment(text, translate)
            except Exception as e:
                raise SegmentFailed(str(e) or type(e).__name__) from e
            log(f"[번역] {text[:60]!r} → {translated[:60]!r}")
            done = (translated, prepare(translated))
            with lock:
                cache[text] = done
            if on_translated is not None:
                try:
                    on_translated(text)
                except Exception as e:
                    log(f"[번역] 도착 알림 처리 오류: {e}")
        return done[1]

    def synth(text, rate):
        return synthesize(prepared(text), rate)

    if getattr(synthesize, "stream", None) is not None:
        def stream(text, plan_rate, *, cancelled, wake, **kw):
            # 계획 속도·취소·PCM 도착 알림·준비 연결 묶음 이름(warm, 12-14)은 번역 감싸기를 지나도 그대로 넘긴다.
            return synthesize.stream(prepared(text), plan_rate, cancelled=cancelled, wake=wake, **kw)
        synth.stream = stream
    # 노을 무입력 준비 연결(12-14 요청 b5bc11c1) — 준비 부탁·거두기도 그대로(번역은 준비 연결과 상관없다)
    for name in ("prepare_warm", "release_warm"):
        if callable(getattr(synthesize, name, None)):
            setattr(synth, name, getattr(synthesize, name))

    def translated_of(text):
        with lock:
            done = cache.get(text)
        return done[0] if done else None

    synth.translated_of = translated_of
    return synth

# -*- coding: utf-8 -*-
"""노을 문단 사이 빈틈 · 문단 안 끊김 · 과금 초 실측(2026-12-14 Claude State Bar 사전 승인 요청 b5bc11c1).

    python -X utf8 tools/measure_noeul_gap.py [--code 폴더] [--rate 1.5] [--voice ko_narrator] [--label 이름]

- 실제 OpenAI 라이브로 읽는다(과금 — 아래 글 약 320자면 한 번에 1분 남짓). 키 = 개발 모드 설정 파일(whisperer_settings.json)의
  openai_api_key. 값은 화면·기록에 남기지 않는다. 과금 초는 이 앱 사용량 파일(openaiSec, 그 키 칸)에 앱과 똑같이 적는다.
- 소리는 내지 않는다. 출력 장치 대신 실제 장치처럼 실시간으로 막히는 가짜 장치(장치 버퍼 DEVICE_BUFFER_S)로 재생을 흉내 내고,
  버퍼가 빈 시간을 잰다 — 문단이 바뀌는 자리 = 문단 사이 빈틈, 같은 문단 안 = 끊김.
- --code = 읽을 앱 코드 폴더(고치기 전 판을 꺼낸 폴더를 주면 전후 비교). 기본은 이 저장소. 준비 연결이 없는 옛 판은 warm 없이 돈다.
- 끝에 JSON 한 줄(MEASURE …)을 찍는다. 글 내용은 찍지 않는다(길이·시간만).
"""

import argparse
import inspect
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEVICE_BUFFER_S = 0.2   # 가짜 장치가 미리 받아 두는 소리(초) — 실제 sounddevice 출력도 이 정도를 쌓아 둔다
PARAS = [
    "좋습니다. 바로 확인해 보겠습니다.",
    "먼저 설정 파일을 읽어 지금 값이 무엇인지 봅니다. 그다음 바뀐 부분만 골라, 하나씩 고치겠습니다.",
    "문제의 원인은 연결을 여는 순서에 있었습니다. 문단을 열 때마다 새 연결을 만들고, 그 연결이 준비될 때까지 기다리느라, "
    "첫 소리가 몇 초씩 늦어졌습니다. 그래서 미리 연결을 열어 두고, 문단이 오면 바로 넘겨받게 했습니다.",
    "시험은 모두 통과했습니다.",
    "실제로 들어 보시면, 문단과 문단 사이가 전보다 짧게 이어질 겁니다. 다만 처음 읽기를 시작할 때는, "
    "연결을 새로 여는 만큼 조금 기다리셔야 합니다.",
    "끝났습니다. 확인 부탁드립니다.",
]
# --text list — 짧은 문단이 줄줄이(목록·대화). 미리 연 두 문단이 금방 끝나 세 번째부터 새 연결을 기다리기 쉬운 글
LIST_PARAS = [
    "설정 파일을 읽었습니다.", "키가 들어 있습니다.", "목소리는 낭독형입니다.", "속도는 1.5배입니다.",
    "연결을 미리 열어 둡니다.", "문단이 오면 넘겨받습니다.", "시험은 모두 통과했습니다.", "과금은 그대로입니다.",
    "끊김은 없었습니다.", "확인 부탁드립니다.",
]


class Device:
    """실시간으로 막히는 가짜 출력 장치. 쓸 때마다 지금 문단 번호(엔진의 _audio_idx — 측정용으로 락 없이 읽음)와
    버퍼가 빈 시간을 기록한다."""

    def __init__(self, holder, sr):
        self.holder, self.sr = holder, sr
        self.buf_end = None
        self.first_at = None
        self.last_idx = None
        self.boundaries = []   # (앞 문단, 다음 문단, 빈틈 초)
        self.stalls = []       # (문단, 끊긴 초)

    def start(self):
        pass

    def write(self, block):
        n = len(block)
        if not n:
            return
        now = time.monotonic()
        idx = self.holder["session"]._audio_idx
        if self.buf_end is None:
            self.first_at = self.buf_end = now
        gap = max(0.0, now - self.buf_end)
        if self.last_idx is not None and idx != self.last_idx:
            self.boundaries.append((self.last_idx, idx, round(gap, 3)))
        elif gap > 0.005:
            # 끊긴 순간 문단 안 위치(원본 초)·받아 두고 아직 안 쓴 원본 소리(초)·문단 소리가 다 왔나 — 남은 소리가 있었으면
            # 소리 부족이 아니라 재생 쪽이 늦은 것
            s = self.holder["session"]
            a = s._audio
            off = s._off
            avail = (len(a) - off) / self.sr if a is not None and hasattr(a, "done") else None
            self.stalls.append({"para": idx, "gap": round(gap, 3), "at_s": round(off / self.sr, 2),
                                "left_s": None if avail is None else round(avail, 2),
                                "done": getattr(a, "done", None)})
        self.buf_end = max(self.buf_end, now) + n / self.sr
        self.last_idx = idx
        wait = self.buf_end - DEVICE_BUFFER_S - time.monotonic()
        if wait > 0:
            time.sleep(wait)

    def abort(self):
        pass

    def stop(self):
        pass

    def close(self):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", default=ROOT)
    ap.add_argument("--rate", type=float, default=1.5)
    ap.add_argument("--voice", default="ko_narrator")
    ap.add_argument("--label", default="")
    ap.add_argument("--text", choices=("paras", "list"), default="paras")
    args = ap.parse_args()
    paras = LIST_PARAS if args.text == "list" else PARAS
    sys.path.insert(0, os.path.abspath(args.code))
    import readaloud_text
    import tts_engine
    import tts_usage

    with open(os.path.join(ROOT, "whisperer_settings.json"), encoding="utf-8") as f:
        key = (json.load(f).get("openai_api_key") or "").strip()
    if not key:
        sys.exit("개발 모드 설정에 OpenAI 키가 없습니다")
    mark = tts_usage.key_mark(key)
    counter = tts_usage.UsageCounter(log=print)
    billed, logs = [], []
    lock = threading.Lock()

    def on_billed(sec):
        with lock:
            billed.append(sec)
        counter.count("openaiSec", sec, key=mark)   # 앱 _count_noeul_seconds 와 같게 — 실제로 나간 과금이다

    def log(msg):
        # 엔진 줄 중 글이 섞인 것(조각 합성 줄)은 버리고 판정·시간 줄만 남긴다
        if "합성 (" not in msg and "] '" not in msg:
            logs.append(f"{time.monotonic():.3f} {msg}")

    text = "\n\n".join(paras)
    segments = readaloud_text.split_paragraphs_for_reading(text, "ko-KR", "OpenAI", streaming=True)
    synth = tts_engine.make_noeul_synthesize(key, voice=f"ko-KR-OpenAI-{args.voice}", log=log, on_billed=on_billed)
    holder = {}
    device = Device(holder, tts_engine.SAMPLE_RATE)
    kw = {"warm": True} if "warm" in inspect.signature(tts_engine.TtsSession).parameters else {}
    session = tts_engine.TtsSession(text, segments, synth, lambda: device, None, rate=args.rate, log=log, **kw)
    holder["session"] = session
    t0 = time.monotonic()
    session.start()
    session.join_playback(300)
    t_end = time.monotonic()
    session.stop()
    time.sleep(4.5)   # 닫기 스레드가 최종 과금 초(session.closed)를 받을 시간(CLOSE_DELAY_S 3초 + 여유)
    with lock:
        total_billed = round(sum(billed), 3)
        n_billed = len(billed)
    retries = [line.split(" ", 1)[1] for line in logs if "다시 시도" in line]
    firsts = [line.split(" ", 1)[1] for line in logs if "첫 소리" in line]
    errors = [line.split(" ", 1)[1] for line in logs if "실패" in line or "오류" in line or "재생 종료" in line]
    result = {
        "label": args.label, "text": args.text, "warm_supported": bool(kw), "rate": args.rate, "voice": args.voice,
        "paragraphs": len(segments), "chars": sum(len(p) for p in paras), "errors": errors,
        "first_sound_s": round(device.first_at - t0, 3) if device.first_at else None,
        "play_s": round(t_end - t0, 3),
        "boundary_gaps_s": [b[2] for b in device.boundaries],
        "stalls": device.stalls,
        "billed_s": total_billed, "billed_connections": n_billed, "retries": retries,
        "first_sound_lines": firsts,
        "pieces": [len(readaloud_text.stream_pieces_growing(s["text"], args.rate)) for s in segments],
    }
    print("MEASURE " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

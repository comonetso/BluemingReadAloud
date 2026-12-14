# -*- coding: utf-8 -*-
"""노을 무입력 준비 연결(2026-12-14 Claude State Bar 사전 승인 요청 b5bc11c1 — Paseo tts.ts warmOpen·warmMaintain·warmTake·
warmTakeSpare·prepareSpeechStream·releaseSpeechWarm, thinkingPlayer.ts warmWatch) 시험.

실제 OpenAI 는 부르지 않는다. 준비 연결은 스레드가 실제 시간으로 기다리므로 실제 시간으로 기다리는 가짜 연결(LiveFake)을 쓰고,
시간 판정(12·14·22·8초)은 가짜 시계로 warm_maintain 을 직접 부른다. 엔진 감시는 확인 간격을 줄여 실제 스레드로 돌린다.
"""

import base64
import json
import os
import queue
import sys
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import noeul_live as live  # noqa: E402
import readaloud_text as text  # noqa: E402
import translation  # noqa: E402
import tts_engine as engine  # noqa: E402
from test_noeul_live import LOUD, STARTED, TEXT, audio, said  # noqa: E402
from test_tts_engine import FakeClock, FakeStream, wait_until  # noqa: E402

SR = engine.SAMPLE_RATE
KEY = "sk-warm-test"


class LiveFake:
    """실제 시간으로 기다리는 가짜 라이브 연결. reply(conn, event) 가 보낸 이벤트에 대한 대답을 큐에 넣는다."""

    def __init__(self, reply):
        self.q = queue.Queue()
        self.sent = []
        self.closed = False
        self.reply = reply

    def send_text(self, raw):
        event = json.loads(raw)
        self.sent.append(event)
        self.reply(self, event)

    def push(self, item):
        self.q.put(item)

    def recv(self, timeout):
        try:
            item = self.q.get(timeout=max(0.0, timeout))
        except queue.Empty:
            return None
        if item == "close":
            self.closed = True
            raise live.LiveClosed()
        return json.dumps(item, ensure_ascii=False)

    def close(self):
        self.closed = True

    def types(self):
        return [e["type"] for e in self.sent]


def reads_aloud(conn, event):
    """session.start → started · 읽기 지시 → 소리와 받아쓴 글(문장부호 끝 + 0.3초에서 닫힘) · session.close → 과금 0 으로 닫힘."""
    kind = event["type"]
    if kind == "session.start":
        conn.push(STARTED)
    elif kind == "session.instructions.append":
        conn.push(audio(LOUD))
        conn.push(said("안녕하세요 반갑습니다", start_ms=0))
        conn.push(said(".", end_ms=150))
        for _ in range(4):
            conn.push(audio(LOUD))
    elif kind == "session.close":
        conn.push({"type": "session.closed", "usage": {"active_seconds": 0}})


def slow_reads_aloud(conn, event):
    """읽기 지시엔 0.25초 뒤에 대답 — 그 사이 무음 펌프(0.1초마다)가 도는지 본다."""
    if event["type"] == "session.instructions.append":
        threading.Timer(0.25, reads_aloud, args=(conn, event)).start()
    else:
        reads_aloud(conn, event)


def silent_reader(conn, event):
    """started 까지만 — 읽기 지시엔 대답하지 않는다(준비 연결 무응답)."""
    if event["type"] == "session.start":
        conn.push(STARTED)


class Opener:
    def __init__(self, reply=reads_aloud):
        self.conns = []
        self.reply = reply
        self.lock = threading.Lock()

    def __call__(self, url, headers, timeout):
        conn = LiveFake(self.reply)
        conn.headers = headers
        with self.lock:
            self.conns.append(conn)
        return conn


def free_slots():
    with live._slots._cond:
        return live._slots._free


class WarmBase(unittest.TestCase):
    def setUp(self):
        self.scopes = []
        self.assertEqual(free_slots(), live.LIVE_SESSIONS_MAX)

    def tearDown(self):
        for scope in self.scopes:
            live.warm_release(scope)
        # 닫기는 따로 도는 스레드라 자리 반환을 잠깐 기다린다
        self.assertTrue(wait_until(lambda: free_slots() == live.LIVE_SESSIONS_MAX, 3), f"자리 {free_slots()}")

    def prepare(self, scope, opener, voice=live.LIVE_VOICE, key=KEY, **kw):
        if scope not in self.scopes:
            self.scopes.append(scope)
        return live.warm_prepare(scope, key, voice, "ko", opener=opener, ticker=False, **kw)

    def ready(self, scope, n):
        pool = live._warm_pools.get(scope)
        return wait_until(lambda: pool is not None and sum(1 for w in pool.warms if w.started_at is not None) >= n, 3)


class TestWarmPool(WarmBase):
    def test_opens_three_with_session_start_only(self):
        opener = Opener()
        self.assertEqual(self.prepare("s1", opener), 0)
        self.assertTrue(self.ready("s1", 3))
        self.assertEqual(len(opener.conns), live.WARM_PER_SCOPE)
        self.assertEqual(free_slots(), live.LIVE_SESSIONS_MAX - 3)
        time.sleep(0.15)
        for conn in opener.conns:
            # 무입력 — 시작만 보내고 무음·지시는 보내지 않는다(과금 0)
            self.assertEqual(conn.types(), ["session.start"])
            self.assertEqual(conn.headers, {"Authorization": f"Bearer {KEY}"})
            self.assertEqual(conn.sent[0]["session"], live.live_session(live.LIVE_VOICE, "ko"))
        self.assertEqual(self.prepare("s1", opener), 3)
        self.assertEqual(len(opener.conns), 3)     # 이미 셋이면 더 열지 않는다

    def test_waiting_reader_blocks_new_warm(self):
        ticket = live._slots.ticket()     # 자리를 기다리는 실제 읽기
        try:
            opener = Opener()
            self.prepare("s2", opener)
            time.sleep(0.1)
            self.assertEqual(opener.conns, [])
        finally:
            live._slots.drop(ticket)

    def test_release_closes_and_returns_slots(self):
        opener = Opener()
        self.prepare("s3", opener)
        self.assertTrue(self.ready("s3", 3))
        live.warm_release("s3")
        self.assertTrue(wait_until(lambda: all(c.closed for c in opener.conns), 5))
        for conn in opener.conns:
            self.assertEqual(conn.types(), ["session.start", "session.close"])
        self.assertNotIn("s3", live._warm_pools)

    def test_unused_warm_billed_seconds_counted_only_if_not_zero(self):
        billed = []

        def bills(conn, event):
            if event["type"] == "session.start":
                conn.push(STARTED)
            elif event["type"] == "session.close":
                conn.push({"type": "session.closed", "usage": {"active_seconds": 1.25}})

        self.prepare("s4", Opener(bills), on_billed=billed.append)
        self.assertTrue(self.ready("s4", 3))
        live.warm_release("s4")
        self.assertTrue(wait_until(lambda: len(billed) == 3, 5))
        self.assertEqual(billed, [1.25, 1.25, 1.25])
        zero = []
        self.prepare("s5", Opener(), on_billed=zero.append)
        self.assertTrue(self.ready("s5", 3))
        live.warm_release("s5")
        time.sleep(0.3)
        self.assertEqual(zero, [])     # 무입력이면 0 — 적지 않는다

    def test_take_front_pieces_and_mismatch(self):
        self.prepare("s6", Opener())
        self.assertTrue(self.ready("s6", 3))
        self.assertEqual(live.warm_take("s6", 2, "ko_narrator", "ko", KEY), [])     # 목소리가 다르면 안 준다
        self.assertEqual(live.warm_take("s6", 2, live.LIVE_VOICE, "ko", "sk-other"), [])
        self.assertEqual(live.warm_take("nope", 2, live.LIVE_VOICE, "ko", KEY), [])
        got = live.warm_take("s6", 5, live.LIVE_VOICE, "ko", KEY)     # 조각 5개 → 있는 만큼(3) 앞에서부터
        self.assertEqual(len(got), 3)
        self.assertEqual(live._warm_pools["s6"].warms, [])
        for w in got:
            self.assertTrue(w.taken and w.idle.is_set() and not w.adopted)
            live.warm_drop(w)     # 쓰지 않으면 돌려준다

    def test_maintain_follows_paseo_times(self):
        clock = FakeClock(100.0)
        spawned = []
        pool = live._WarmPool(KEY, live.LIVE_VOICE, "ko", clock, None, live.LIVE_URL, spawned.append)
        live._warm_pools["m"] = pool
        self.scopes.append("m")

        def at(t):
            clock.advance(t - clock())
            live.warm_maintain(pool, t)

        at(100.0)
        self.assertEqual(len(pool.warms), 3)
        for w in pool.warms:
            w.started_at = 100.0
        at(113.0)          # 14초 전 — 그대로
        self.assertEqual(len(pool.warms), 3)
        at(115.0)          # 14초 지남 — 바꿀 새 연결 하나를 먼저(최대 넷)
        self.assertEqual(len(pool.warms), 4)
        newest = pool.warms[-1]
        newest.started_at = 115.5
        at(116.0)          # 새것이 started → 가장 오래된 것을 닫는다
        self.assertEqual(sum(1 for w in pool.warms if w.started_at is not None), 3)
        self.assertIn(newest, pool.warms)
        at(123.0)          # 22초 넘은 것은 무조건 닫고 모자란 만큼 연다
        self.assertEqual([w for w in pool.warms if w.started_at is not None], [newest])
        self.assertEqual(len(pool.warms), 3)
        opened = [w for w in pool.warms if w is not newest]     # 116초(넘친 것을 닫고 채움)·123초에 연 것 — 아직 started 전
        self.assertEqual(sorted(w.opened_at for w in opened), [116.0, 123.0])
        at(131.5)          # 열고 8초 안에 started 가 안 온 것은 버린다(새로 연다)
        self.assertTrue(all(w.closed for w in opened))
        self.assertTrue(all(w.opened_at == 131.5 for w in pool.warms if w is not newest))
        self.assertEqual(len(pool.warms), 4)     # 남은 하나도 14초를 넘어 새것이 0 → 셋을 새로(최대 넷 — Paseo 와 같은 수)

    def test_scopes_max_four(self):
        clock = FakeClock(0.0)
        for i in range(live.WARM_SCOPES_MAX + 1):
            clock.advance(1)
            self.prepare(f"cap{i}", Opener(silent_reader), clock=clock)
        self.assertEqual(len([s for s in live._warm_pools if s.startswith("cap")]), live.WARM_SCOPES_MAX)
        self.assertNotIn("cap0", live._warm_pools)     # 가장 오래 안 부른 것부터


class TestReadWithWarm(WarmBase):
    def test_read_uses_warm_without_new_connection_or_start(self):
        opener = Opener(slow_reads_aloud)
        self.prepare("r1", opener)
        self.assertTrue(self.ready("r1", 3))
        (w,) = live.warm_take("r1", 1, live.LIVE_VOICE, "ko", KEY)
        other = Opener()
        pcm = live.read_noeul(TEXT, KEY, "ko", opener=other, close_delay=0, warm=w)
        self.assertTrue(pcm)
        self.assertEqual(other.conns, [])     # 새로 열지 않았다
        types = w.conn.types()
        self.assertEqual(types.count("session.start"), 1)     # 준비 때 한 번뿐
        self.assertEqual(types[1], "session.instructions.append")
        self.assertIn("session.input_audio.append", types)
        self.assertEqual(types[-1], "session.close")
        self.assertTrue(w.adopted and w.conn.closed)

    def test_silent_warm_retries_with_spare_warm(self):
        logs = []
        silent = Opener(silent_reader)
        good = Opener()
        self.prepare("r2", silent)
        self.prepare("r3", good)
        self.assertTrue(self.ready("r2", 3) and self.ready("r3", 3))
        (w,) = live.warm_take("r2", 1, live.LIVE_VOICE, "ko", KEY)
        live._warm_close_pool("r2")     # 남은 무응답 준비는 거둔다 — 다른 scope 의 준비만 남김
        fresh = Opener()
        with patch.object(live, "LIVE_WARM_REPLY_S", 0.3):
            pcm = live.read_noeul(TEXT, KEY, "ko", opener=fresh, close_delay=0, warm=w, log=logs.append)
        self.assertTrue(pcm)
        self.assertEqual(fresh.conns, [])     # 두 번째 시도는 남은 준비 연결로 — 새 연결 없음
        self.assertTrue(any("준비 연결 무응답" in line for line in logs))
        used = [c for c in good.conns if "session.instructions.append" in c.types()]
        self.assertEqual(len(used), 1)
        self.assertEqual(len(live._warm_pools["r3"].warms), 2)

    def test_closed_warm_falls_back_to_new_connection(self):
        self.prepare("r4", Opener())
        self.assertTrue(self.ready("r4", 3))
        (w,) = live.warm_take("r4", 1, live.LIVE_VOICE, "ko", KEY)
        live.warm_drop(w)
        fresh = Opener()
        pcm = live.read_noeul(TEXT, KEY, "ko", opener=fresh, close_delay=0, warm=w)
        self.assertTrue(pcm)
        self.assertEqual(len(fresh.conns), 1)
        self.assertEqual(fresh.conns[0].types()[0], "session.start")

    def test_stream_takes_warm_for_front_pieces(self):
        self.prepare("r5", Opener())
        self.assertTrue(self.ready("r5", 3))
        seen = {}
        done = threading.Event()

        def reader(piece, key, lang, *, voice, log, cancelled, sink, warm=None, **kw):
            seen[piece] = warm
            sink(np.full(2400, 1000, np.int16).tobytes())
            if len(seen) == 2:
                done.set()
            return b""

        synth = engine.make_noeul_synthesize(KEY, reader=reader)
        para = "가가가가가가가가가. " + "나" * 56 + "."
        audio_ = synth.stream(para, 1.5, cancelled=lambda: False, wake=lambda: None, warm="r5")
        self.assertTrue(done.wait(3))
        self.assertTrue(wait_until(lambda: audio_.done, 3))
        pieces = text.stream_pieces_growing(para, 1.5)
        self.assertEqual(audio_.warm_count, 2)
        self.assertEqual(audio_.start_sec, text.stream_start_sec(pieces, 1.5, 2))
        self.assertTrue(all(isinstance(seen[p], live.Warm) for p in pieces))
        self.assertEqual(len(live._warm_pools["r5"].warms), 1)     # 셋 중 둘을 넘겨받음
        # 가짜 읽기는 넘겨받기를 하지 않았다 → 끝나면 돌려준다(자리 반환은 tearDown 이 본다)
        self.assertTrue(wait_until(lambda: all(w.closed for w in seen.values()), 3))

    def test_stream_without_warm_scope_keeps_old_path(self):
        seen = []

        def reader(piece, key, lang, *, voice, log, cancelled, sink, **kw):
            seen.append(kw)
            return b""

        synth = engine.make_noeul_synthesize(KEY, reader=reader)
        a = synth.stream("한 문장입니다.", 1.5, cancelled=lambda: False, wake=lambda: None)
        self.assertTrue(wait_until(lambda: a.done, 3))
        self.assertEqual(seen, [{}])
        self.assertEqual(a.warm_count, 0)


def fake_noeul(calls, seconds=1.0):
    """준비 함수가 달린 가짜 노을 합성기 — 문단마다 seconds 초 소리를 바로 다 준다."""

    def synth(t, rate):
        return np.zeros(0, np.int16)

    def stream(t, plan_rate, *, cancelled, wake, warm=None):
        calls.append(("stream", t, warm))
        a = engine.GrowingAudio(0.1, cancelled=cancelled, wake=wake)
        a.append(np.full(round(seconds * SR), 1000, np.int16).tobytes())
        a.finish()
        return a

    synth.stream = stream
    synth.prepare_warm = lambda scope: calls.append(("prepare", scope))
    synth.release_warm = lambda scope: calls.append(("release", scope))
    return synth


class TestEngineWatch(unittest.TestCase):
    def run_session(self, synth, *, warm=True, paras=5, pace=8.0, logs=None):
        clock = FakeClock()

        def on_write(arr):
            time.sleep(len(arr) / SR / pace)     # 실제 시간으로 pace 배속 재생 — 감시 스레드가 그 사이 깬다

        stream = FakeStream(clock, on_write)
        segments = [{"text": f"문단 {i}.", "para": i} for i in range(paras)]
        session = engine.TtsSession("원문", segments, synth, lambda: stream, None, clock=clock, warm=warm,
                                    log=(logs.append if logs is not None else None))
        session.start()
        self.assertTrue(session.join_playback(10))
        session.stop()
        time.sleep(0.2)
        return session

    def test_watch_prepares_and_later_paragraphs_take_warm(self):
        calls, logs = [], []
        synth = fake_noeul(calls)
        with patch.object(engine, "WARM_TICK", 0.05), patch.object(engine, "WARM_PREPARE_EVERY", 0.3):
            session = self.run_session(synth, logs=logs)
        scope = session._warm_scope
        streams = [c for c in calls if c[0] == "stream"]
        self.assertEqual([c[2] for c in streams[:3]], [None, None, None])     # 처음 세 문단은 시작 때 바로 — 준비 전
        self.assertIn(scope, [c[2] for c in streams[3:]])                       # 그 뒤 문단은 준비 연결 묶음을 넘긴다
        self.assertIn(("prepare", scope), calls)
        self.assertEqual(calls[-1], ("release", scope))                         # 끝나면 거둔다
        firsts = [line for line in logs if "첫 소리" in line]
        self.assertTrue(any("문단 2/5 첫 소리 — 앞 문단 끝 뒤 " in line for line in firsts), firsts)
        self.assertFalse(any("문단 1/5 첫 소리 — 앞 문단" in line for line in firsts))

    def test_pause_releases_and_resume_prepares_again(self):
        calls = []
        synth = fake_noeul(calls, seconds=2.0)
        with patch.object(engine, "WARM_TICK", 0.05), patch.object(engine, "WARM_PREPARE_EVERY", 5.0):
            clock = FakeClock()
            stream = FakeStream(clock, lambda arr: time.sleep(len(arr) / SR / 4))
            segments = [{"text": f"문단 {i}.", "para": i} for i in range(3)]
            session = engine.TtsSession("원문", segments, synth, lambda: stream, None, clock=clock, warm=True)
            session.start()
            scope = session._warm_scope
            self.assertTrue(wait_until(lambda: ("prepare", scope) in calls, 2))
            session.pause()
            self.assertTrue(wait_until(lambda: ("release", scope) in calls, 2))
            mark = len(calls)
            time.sleep(0.3)
            self.assertNotIn(("prepare", scope), calls[mark:])     # 멈춘 동안은 부탁하지 않는다
            session.resume()
            self.assertTrue(wait_until(lambda: ("prepare", scope) in calls[mark:], 2))
            session.stop()
            self.assertTrue(session.join_playback(5))
        self.assertTrue(wait_until(lambda: calls[-1] == ("release", scope), 2))

    def test_warm_off_or_no_prepare_function(self):
        calls = []
        with patch.object(engine, "WARM_TICK", 0.05):
            self.run_session(fake_noeul(calls), warm=False, paras=2)
        self.assertFalse([c for c in calls if c[0] != "stream"])
        self.assertTrue(all(c[2] is None for c in calls))

    def test_translation_wrapper_passes_warm(self):
        calls = []
        inner = fake_noeul(calls)
        wrapped = translation.make_translating_synthesize(inner, translation.MissingTranslator("x"), lambda t: t, set())
        self.assertIs(wrapped.prepare_warm, inner.prepare_warm)
        self.assertIs(wrapped.release_warm, inner.release_warm)
        wrapped.stream("한 문단.", 1.5, cancelled=lambda: False, wake=lambda: None, warm="w1")
        self.assertEqual(calls[-1], ("stream", "한 문단.", "w1"))


if __name__ == "__main__":
    unittest.main()

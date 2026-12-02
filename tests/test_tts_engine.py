# -*- coding: utf-8 -*-
"""tts_engine 테스트 — 가짜 합성·가짜 출력 스트림·가짜 시계로 소리 없이 돌린다.

가짜 출력(FakeStream)은 write 한 블록을 기록하고, 블록 길이만큼 가짜 시계를 앞으로 민다.
→ "재생된 소리 시간 = 가짜 시계" 가 되어 3초 규칙·750ms 연타 묶기·총 시간 추정을 실제 시간 없이 정확히 잴 수 있다.
가짜 소리의 샘플 값은 (조각 번호+1)*1000 + (조각 안 블록 번호) 라서, 기록된 블록만 보고
"어느 조각의 몇 번째 블록이 나왔는지" 를 되살린다(처음부터 다시 읽으면 블록 번호가 0 으로 돌아간다).
whisperer.py 는 import 하지 않는다(트레이·키보드 훅이 뜬다). 실제 Google 호출도 하지 않는다.
"""

import os
import sys
import threading
import time
import types
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import readaloud_text  # noqa: E402
import translation  # noqa: E402
import tts_engine  # noqa: E402
from tts_engine import TtsSession  # noqa: E402

SR = tts_engine.SAMPLE_RATE
BLOCK = tts_engine.BLOCK_SAMPLES
POLL = 0.002          # 테스트에서는 대기 주기를 짧게
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ════════════════════════════════════════════════════════════════════
# 가짜 부품
# ════════════════════════════════════════════════════════════════════

class FakeClock:
    """가짜 시계. FakeStream.write 가 재생한 만큼 앞으로 민다. 테스트가 직접 advance 할 수도 있다."""

    def __init__(self, t=0.0):
        self._t = t
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            return self._t

    def advance(self, dt):
        with self._lock:
            self._t += dt


class FakeStream:
    """가짜 출력 스트림. 소리를 내지 않고 블록을 기록한다. on_write(블록) 훅은 재생 스레드에서 불린다."""

    def __init__(self, clock, on_write=None):
        self.clock = clock
        self.on_write = on_write
        self.blocks = []
        self.lock = threading.Lock()
        self.started = self.stopped = self.aborted = self.closed = False

    def start(self):
        self.started = True

    def write(self, block):
        if self.aborted or self.closed:
            raise RuntimeError("stream aborted")
        arr = np.array(block, copy=True)
        with self.lock:
            self.blocks.append(arr)
        self.clock.advance(len(arr) / SR)
        if self.on_write is not None:
            self.on_write(arr)
        time.sleep(0)  # 다른 스레드에 차례를 준다

    def abort(self):
        self.aborted = True

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True

    def written(self):
        with self.lock:
            return list(self.blocks)


def block_audio(idx, seconds):
    """조각 idx 의 가짜 소리: 값 = (idx+1)*1000 + 조각 안 블록 번호."""
    n = int(round(seconds * SR))
    return ((idx + 1) * 1000 + (np.arange(n) // BLOCK)).astype(np.int16)


def decode(block):
    """기록된 블록 → (조각 번호, 블록 번호). 무음(드레인)이면 None."""
    v = int(block[0])
    if v == 0:
        return None
    return v // 1000 - 1, v % 1000


def runs_of(blocks):
    """기록된 블록들 → [(조각, 시작 블록, 연속 블록 수)]. 처음부터 다시 읽으면 새 run 이 된다."""
    runs = []
    for b in blocks:
        d = decode(b)
        if d is None:
            continue
        seg, blk = d
        if runs and runs[-1][0] == seg and runs[-1][1] + runs[-1][2] == blk:
            runs[-1] = (seg, runs[-1][1], runs[-1][2] + 1)
        else:
            runs.append((seg, blk, 1))
    return runs


class FakeSynth:
    """가짜 합성. texts[i] 를 받으면 조각 i 의 가짜 소리를 돌려준다.

    seconds(idx, rate): 소리 길이, fail: 예외를 던질 조각, gates: {idx: Event} 열릴 때까지 멈춤(네트워크 지연 흉내),
    audio_of(idx, rate, seconds): 소리 모양을 바꾸고 싶을 때.
    """

    def __init__(self, texts, seconds=None, fail=(), gates=None, audio_of=None):
        self.index = {t: i for i, t in enumerate(texts)}
        self.seconds = seconds or (lambda idx, rate: 0.5)
        self.fail = set(fail)
        self.gates = gates or {}
        self.audio_of = audio_of or (lambda idx, rate, sec: block_audio(idx, sec))
        self.calls = []
        self.lock = threading.Lock()

    def __call__(self, text, rate):
        idx = self.index[text]
        with self.lock:
            self.calls.append((idx, rate))
        gate = self.gates.get(idx)
        if gate is not None:
            gate.wait(5)
        if idx in self.fail:
            raise RuntimeError("가짜 API 오류")
        return self.audio_of(idx, rate, self.seconds(idx, rate))

    def called(self):
        with self.lock:
            return list(self.calls)


def wait_until(pred, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.001)
    return pred()


class Harness:
    """세션 하나를 가짜 부품으로 조립한다. hooks: [(조건 함수(블록, h) → bool, 실행 함수(h))] — 한 번씩만 실행."""

    def __init__(self, texts, seconds=None, fail=(), gates=None, audio_of=None, hooks=None,
                 open_stream=None, on_event_error=None, paras=None, **kwargs):
        self.texts = list(texts)
        self.clock = FakeClock()
        self.events = []
        self.ev_lock = threading.Lock()
        self.hooks = [[cond, act, False] for cond, act in (hooks or [])]
        self.stream = FakeStream(self.clock, on_write=self._on_write)
        self.synth = FakeSynth(self.texts, seconds=seconds, fail=fail, gates=gates, audio_of=audio_of)
        self.segments = [{"text": t, "src_start": None, "src_end": None} for t in self.texts]
        if paras is not None:   # 문단 번호(readaloud_text.split_paragraphs_for_reading 의 "para")
            for seg, p in zip(self.segments, paras):
                seg["para"] = p
        self.on_event_error = on_event_error
        self.session = TtsSession(
            "원문", self.segments, self.synth, open_stream or (lambda: self.stream), self._on_event,
            clock=self.clock, poll=POLL, **kwargs)

    def _on_event(self, kind, data):
        with self.ev_lock:
            self.events.append((kind, data))
        if self.on_event_error and kind == self.on_event_error:
            raise RuntimeError("받는 쪽 오류 흉내")

    def _on_write(self, block):
        for hook in self.hooks:
            cond, act, done = hook
            if not done and cond(block, self):
                hook[2] = True
                act(self)

    # 조회 도우미
    def all_events(self):
        with self.ev_lock:
            return list(self.events)

    def kinds(self):
        return [k for k, _ in self.all_events()]

    def states(self):
        return [d for k, d in self.all_events() if k == "state"]

    def segment_events(self):
        return [d for k, d in self.all_events() if k == "segment"]

    def run(self, timeout=10.0):
        self.session.start()
        ok = self.session.join(timeout)
        assert ok, "세션이 제때 끝나지 않았다"
        return runs_of(self.stream.written())


def at_block(seg, blk):
    """훅 조건: 조각 seg 의 blk 번째 블록을 막 썼을 때."""
    return lambda block, h: decode(block) == (seg, blk)


# ════════════════════════════════════════════════════════════════════
# 테스트
# ════════════════════════════════════════════════════════════════════

class EngineTestBase(unittest.TestCase):
    def tearDown(self):
        # 어떤 테스트든 끝나면 tts- 스레드가 남아 있으면 안 된다(좀비 방지)
        self.assertTrue(wait_until(lambda: not [t for t in threading.enumerate() if t.name.startswith("tts-")], 3.0),
                        "tts 스레드가 남아 있다: %r" % [t.name for t in threading.enumerate()])


class TestPlaybackOrder(EngineTestBase):
    def test_plays_segments_in_order_with_event_order(self):
        h = Harness(["첫 줄.", "둘째 줄.", "셋째 줄."], seconds=lambda i, r: 0.5)
        runs = h.run()
        self.assertEqual(runs, [(0, 0, 5), (1, 0, 5), (2, 0, 5)])
        # 끝에 드레인 무음(0.25초)을 한 번 흘리고 stop(abort 아님)으로 닫는다
        last = h.stream.written()[-1]
        self.assertEqual(len(last), int(SR * tts_engine.DRAIN_SECONDS))
        self.assertFalse(last.any())
        self.assertTrue(h.stream.started and h.stream.stopped and h.stream.closed)
        self.assertFalse(h.stream.aborted)

        events = h.all_events()
        kinds = [k for k, _ in events]
        self.assertEqual(kinds[0], "session_start")
        self.assertEqual(events[0][1]["source_text"], "원문")
        self.assertEqual(events[0][1]["segments"], h.segments)
        self.assertEqual(kinds[-1], "session_end")
        self.assertEqual(kinds.count("session_end"), 1)
        self.assertEqual(kinds.count("session_start"), 1)
        self.assertEqual(events[-2], ("state", events[-2][1]))
        self.assertEqual(events[-2][1]["state"], "STOPPED")
        self.assertEqual(h.segment_events(), [0, 1, 2])
        # 조각 k 의 segment 알림은 그 조각 소리보다 먼저 나간다(형광펜이 늦지 않게)
        keys = {"state", "elapsed", "total", "progress", "can_prev", "can_next",
                "can_mute", "muted", "rate", "volume"}
        for st in h.states():
            self.assertEqual(set(st), keys)
            self.assertIn(st["state"], ("LOADING", "PLAYING", "PAUSED", "STOPPED"))
            self.assertGreaterEqual(st["progress"], 0.0)
            self.assertLessEqual(st["progress"], 1.0)

    def test_failed_and_blank_segments_are_skipped_but_indexes_kept(self):
        texts = ["하나.", "   ", "둘.", ".", "셋."]
        h = Harness(texts, seconds=lambda i, r: 0.3, fail={2})
        runs = h.run()
        # 조각 2 는 합성 실패, 1·3 은 공백/마침표라 합성 요청도 안 한다. 4 의 소리는 여전히 "조각 4" 의 소리다
        self.assertEqual(runs, [(0, 0, 3), (4, 0, 3)])
        called = sorted({i for i, _ in h.synth.called()})
        self.assertEqual(called, [0, 2, 4])
        segs = h.segment_events()
        self.assertEqual(segs[0], 0)
        self.assertEqual(segs[-1], 4)
        self.assertEqual(segs, sorted(segs))
        self.assertNotIn(1, segs)
        self.assertNotIn(3, segs)

    def test_on_event_errors_do_not_break_playback(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 0.2, on_event_error="state")
        self.assertEqual(h.run(), [(0, 0, 2), (1, 0, 2)])
        self.assertEqual(h.kinds()[-1], "session_end")

    def test_open_stream_failure_ends_session_cleanly(self):
        def broken():
            raise RuntimeError("장치 없음")
        h = Harness(["가."], open_stream=broken)
        h.session.start()
        self.assertTrue(h.session.join(5))
        kinds = h.kinds()
        self.assertEqual(kinds[0], "session_start")
        self.assertEqual(kinds[-1], "session_end")
        self.assertEqual(h.states()[-1]["state"], "STOPPED")


class TestPauseResume(EngineTestBase):
    def test_pause_stops_writing_and_resume_continues_without_loss(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(0, 3), lambda h: h.session.command("togglePause"))])
        h.session.start()
        self.assertTrue(wait_until(lambda: any(s["state"] == "PAUSED" for s in h.states())))
        paused = [s for s in h.states() if s["state"] == "PAUSED"][0]
        self.assertTrue(paused["can_prev"] and paused["can_next"])
        n1 = len(h.stream.written())
        t1 = h.clock()
        time.sleep(0.05)
        self.assertEqual(len(h.stream.written()), n1, "일시정지 중에 소리를 썼다")
        self.assertEqual(h.clock(), t1)
        h.session.command("togglePause")
        self.assertTrue(h.session.join(5))
        self.assertEqual(runs_of(h.stream.written()), [(0, 0, 10), (1, 0, 10)])
        names = [s["state"] for s in h.states()]
        dedup = [n for i, n in enumerate(names) if i == 0 or names[i - 1] != n]
        self.assertEqual(dedup, ["PLAYING", "PAUSED", "PLAYING", "STOPPED"])


class TestStopAndThreads(EngineTestBase):
    def test_stop_leaves_no_zombie_threads(self):
        baseline = threading.active_count()
        reached = threading.Event()
        # 6조각: 합성 스레드는 앞으로 2조각까지만 만들고 대기 → 그 대기 중에 멈춰도 빠져나와야 한다(옛 좀비 상황)
        h = Harness([f"조각{i}." for i in range(6)], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(0, 5), lambda h: reached.set())])
        h.session.start()
        self.assertTrue(reached.wait(5))
        h.session.stop()
        self.assertTrue(h.session.join(2.0))
        self.assertFalse(h.session.is_alive())
        self.assertTrue(wait_until(lambda: threading.active_count() == baseline, 2.0))
        self.assertTrue(h.stream.aborted and h.stream.closed)
        self.assertEqual(h.kinds().count("session_end"), 1)
        self.assertEqual(h.kinds()[-1], "session_end")
        self.assertEqual(h.states()[-1]["state"], "STOPPED")
        # 멈춤 신호는 한 번 켜지면 꺼지지 않는다(finally 에서 clear 하던 옛 좀비 함정 방지)
        self.assertTrue(h.session._stop_event.is_set())
        h.session.stop()   # 두 번 불러도 괜찮다
        self.assertEqual(h.kinds().count("session_end"), 1)

    def test_stop_aborts_a_blocked_write(self):
        # 실제 장치의 write 는 버퍼가 빌 때까지 막힌다. stop() 이 abort 로 풀어 주지 않으면 여기서 5초 걸린다
        class BlockingStream(FakeStream):
            def __init__(self, clock):
                super().__init__(clock)
                self.unblock = threading.Event()
                self.entered = threading.Event()

            def write(self, block):
                super().write(block)
                if len(self.blocks) >= 3:
                    self.entered.set()
                    self.unblock.wait(5)

            def abort(self):
                super().abort()
                self.unblock.set()
        clock = FakeClock()
        stream = BlockingStream(clock)
        s = TtsSession("원문", [{"text": "가.", "src_start": 0, "src_end": 2}],
                       FakeSynth(["가."], seconds=lambda i, r: 5.0), lambda: stream, None, clock=clock, poll=POLL)
        s.start()
        self.assertTrue(stream.entered.wait(5))
        started = time.monotonic()
        s.stop()
        self.assertTrue(s.join(1.0))
        self.assertLess(time.monotonic() - started, 1.0)
        self.assertTrue(stream.aborted)

    def test_stop_while_synthesis_in_flight(self):
        baseline = threading.active_count()
        gate = threading.Event()
        reached = threading.Event()
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 2.0, gates={1: gate},
                    hooks=[(at_block(0, 2), lambda h: reached.set())])
        h.session.start()
        self.assertTrue(reached.wait(5))
        h.session.command("stop")
        gate.set()   # 늦게 돌아온 합성 결과 — 멈춘 뒤라 버려져야 한다
        self.assertTrue(h.session.join(2.0))
        self.assertTrue(wait_until(lambda: threading.active_count() == baseline, 2.0))
        self.assertNotIn(1, [r[0] for r in runs_of(h.stream.written())])

    def test_new_session_waits_for_previous_player(self):
        # 앞 읽기가 스트림을 닫은 다음에야 새 스트림을 연다 (옛 스트림 close 를 일부러 느리게).
        # 옛 스트림 write 도 실제 장치처럼 천천히(블록당 10ms) — stop() 순간에 옛 읽기가 아직 재생 중이어야
        # stop() 이 abort 만 하고 바로 돌아오고, close 는 옛 재생 스레드가 나중에 한다(그걸 기다리는지 보는 것)
        class SlowCloseStream(FakeStream):
            def write(self, block):
                super().write(block)
                time.sleep(0.01)

            def close(self):
                time.sleep(0.2)
                super().close()
        old = Harness(["가."], seconds=lambda i, r: 5.0)
        old.stream = SlowCloseStream(old.clock)
        old.session._open_stream = lambda: old.stream
        old.session.start()
        self.assertTrue(wait_until(lambda: len(old.stream.written()) > 2))
        order = []
        new_clock = FakeClock()
        new_stream = FakeStream(new_clock)

        def open_new():
            order.append(("open_new", old.stream.closed))
            return new_stream
        new = TtsSession("원문2", [{"text": "나.", "src_start": 0, "src_end": 2}],
                         FakeSynth(["나."], seconds=lambda i, r: 0.2), open_new, None,
                         clock=new_clock, poll=POLL, previous=old.session)
        old.session.stop()
        new.start()
        self.assertTrue(new.join(5))
        self.assertTrue(old.session.join(5))
        self.assertEqual(order, [("open_new", True)])


class TestParagraphMoves(EngineTestBase):
    """문단 단위 이전·다음(2026-10-28 Paseo 상태바 플러그인 기준) — 조각에 "para" 가 있으면 문단 첫 조각으로 움직인다."""

    def test_forward_goes_to_next_paragraph_start(self):
        h = Harness(["가.", "나.", "다.", "라."], paras=[0, 0, 1, 1], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(0, 3), lambda h: h.session.forward())])
        runs = h.run()
        self.assertEqual([r[0] for r in runs], [0, 2, 3])
        self.assertEqual(h.segment_events(), [0, 2, 3])

    def test_rewind_within_3s_of_paragraph_goes_to_previous_paragraph(self):
        # 문단 1(조각 2·3)이 시작된 지 1.1초 — 조각 3 의 1블록. 3초 안이라 앞 문단(조각 0)부터
        h = Harness(["가.", "나.", "다.", "라."], paras=[0, 0, 1, 1], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(3, 0), lambda h: h.session.rewind())])
        h.run()
        self.assertEqual(h.segment_events(), [0, 1, 2, 3, 0, 1, 2, 3])

    def test_rewind_after_3s_restarts_paragraph_not_piece(self):
        # 문단 1 이 시작된 지 3.5초(조각 2 의 2초 + 조각 3 의 1.5초) → 지금 문단 처음(조각 2)부터 바로.
        # 같은 문단 안에서 조각 3 으로 넘어갈 때 시각을 다시 재지 않아야 한다(재면 0.5초라 앞 문단으로 간다)
        h = Harness(["가.", "나.", "다.", "라."], paras=[0, 0, 1, 1], seconds=lambda i, r: 2.0,
                    hooks=[(at_block(3, 15), lambda h: h.session.rewind())])
        h.run()
        self.assertEqual(h.segment_events(), [0, 1, 2, 3, 2, 3])

    def test_next_disabled_in_last_paragraph(self):
        h = Harness(["가.", "나.", "다."], paras=[0, 1, 1], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(1, 3), lambda h: h.session.forward())])
        h.run()
        self.assertEqual(h.segment_events(), [0, 1, 2])    # 마지막 문단의 첫 조각에서 다음 → 무시
        current = None
        seen = {}
        for kind, data in h.all_events():
            if kind == "segment":
                current = data
            elif kind == "state" and data["state"] == "PLAYING" and current is not None:
                seen.setdefault(current, set()).add(data["can_next"])
        self.assertEqual(seen.get(0), {True})
        self.assertEqual(seen.get(1), {False})
        self.assertEqual(seen.get(2), {False})


class TestMoves(EngineTestBase):
    def test_rewind_within_3s_goes_to_previous_after_750ms(self):
        # 조각 1 을 1.1초 들은 때 이전 → 750ms 동안 조각 1 이 계속 나오다가 조각 0 처음부터
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(1, 10), lambda h: h.session.rewind())])
        runs = h.run()
        self.assertEqual(runs[0], (0, 0, 50))
        seg, start, count = runs[1]
        self.assertEqual((seg, start), (1, 0))
        self.assertTrue(18 <= count <= 20, runs)     # 11블록 + 0.75초(7~8블록)
        self.assertEqual(runs[2:], [(0, 0, 50), (1, 0, 50), (2, 0, 50)])
        self.assertEqual(h.segment_events(), [0, 1, 0, 1, 2])
        self.assertEqual([i for i, _ in h.synth.called()].count(0), 2)   # 옮긴 뒤 다시 합성

    def test_rewind_after_3s_restarts_current_immediately(self):
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(1, 35), lambda h: h.session.rewind())])
        runs = h.run()
        self.assertEqual(runs, [(0, 0, 50), (1, 0, 36), (1, 0, 50), (2, 0, 50)])
        self.assertEqual(h.segment_events(), [0, 1, 2])

    def test_rewind_on_first_segment_restarts_it(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(0, 10), lambda h: h.session.command("rewind"))])
        runs = h.run()
        self.assertEqual(runs, [(0, 0, 11), (0, 0, 50), (1, 0, 50)])

    def test_forward_is_disabled_on_last_segment(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(1, 3), lambda h: h.session.forward())])
        runs = h.run()
        self.assertEqual(runs, [(0, 0, 10), (1, 0, 10)])
        self.assertEqual(h.segment_events(), [0, 1])
        current = None
        seen_true = seen_false = False
        for kind, data in h.all_events():
            if kind == "segment":
                current = data
            elif kind == "state" and data["state"] == "PLAYING":
                if current == 0:
                    self.assertTrue(data["can_next"])
                    seen_true = True
                elif current == 1:
                    self.assertFalse(data["can_next"])
                    self.assertTrue(data["can_prev"])
                    seen_false = True
        self.assertTrue(seen_true and seen_false)

    def test_rapid_forward_presses_are_combined(self):
        # 0.6초·1.1초에 다음을 두 번(두 번째는 첫 이동이 적용되기 전) → 마지막 누름 0.75초 뒤(1.85초)에
        # 한 번만 이동하고 조각 1 은 건너뛴다. 첫 누름 기준이었다면 1.35초에 옮겨 14블록만 나왔을 것이다
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 3.0,
                    hooks=[(at_block(0, 5), lambda h: h.session.forward()),
                           (at_block(0, 10), lambda h: h.session.command("forward"))])
        runs = h.run()
        seg, start, count = runs[0]
        self.assertEqual((seg, start), (0, 0))
        self.assertTrue(18 <= count <= 20, runs)     # 1.1초 + 0.75초 = 1.85초 → 19블록 안팎
        self.assertEqual(runs[1:], [(2, 0, 30), (3, 0, 30)])
        self.assertEqual(h.segment_events(), [0, 1, 2, 3])

    def test_double_rewind_within_delay_goes_back_two(self):
        # 조각 2 를 2.6초 들은 때 이전(→1, 대기), 3.2초 때 또 이전 → 첫 누름 시각이 새 기준이라 3초 규칙에
        # 걸리지 않고 목표만 0 으로 한 칸 더 간다(확장: 이동을 누를 때마다 ts = Date.now())
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(2, 25), lambda h: h.session.rewind()),
                           (at_block(2, 31), lambda h: h.session.rewind())])
        runs = h.run()
        self.assertEqual(runs[:2], [(0, 0, 50), (1, 0, 50)])
        seg, start, count = runs[2]
        self.assertEqual((seg, start), (2, 0))
        self.assertTrue(38 <= count <= 41, runs)     # 3.2초 + 0.75초
        self.assertEqual(runs[3:], [(0, 0, 50), (1, 0, 50), (2, 0, 50)])
        self.assertEqual(h.segment_events(), [0, 1, 2, 1, 0, 1, 2])

    def test_late_result_from_old_generation_is_dropped(self):
        gate = threading.Event()
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 2.0, gates={1: gate},
                    hooks=[(at_block(0, 3), lambda h: h.session.forward()),
                           (at_block(0, 4), lambda h: h.session.forward())])
        h.session.start()
        # 이동이 적용될 때까지(조각 1 합성은 아직 네트워크에 걸려 있음)
        self.assertTrue(wait_until(lambda: h.session._cur == 2))
        gate.set()   # 이제서야 조각 1 결과가 도착 — 옛 세대라 버려져야 한다
        self.assertTrue(h.session.join(10))
        runs = runs_of(h.stream.written())
        self.assertEqual(runs[0][:2], (0, 0))
        self.assertEqual(runs[1:], [(2, 0, 20), (3, 0, 20)])
        self.assertNotIn(1, [r[0] for r in runs])
        self.assertIn(1, [i for i, _ in h.synth.called()])   # 요청은 했지만 재생하지 않음


class TestRateVolume(EngineTestBase):
    def test_rate_change_applies_immediately_without_new_request(self):
        # 2026-09-28 사용자 요청 "하단 바 속도가 즉시 반영돼야(확장처럼)": 합성은 늘 1.0, 속도를 바꾸면 다음 블록부터
        # 재생 쪽에서 늘이고 줄인다(_Stretcher). 받아 둔 소리를 버리거나 다시 요청하지 않는다.
        texts = ["가.", "나.", "다."]
        h = Harness(texts, seconds=lambda i, r: 2.0,
                    hooks=[(at_block(0, 4), lambda h: h.session.command("setRate", 1.5))])
        h.run()
        self.assertEqual(sorted(h.synth.called()), [(0, 1.0), (1, 1.0), (2, 1.0)])   # 조각마다 한 번, 늘 1.0
        total = sum(len(b) for b in h.stream.written())
        orig = 3 * 2 * SR
        fast = 5 * BLOCK + (orig - 5 * BLOCK) / 1.5          # 바꾸기 전 블록은 원본 그대로, 나머지는 1.5배 빠르게
        drain = int(SR * tts_engine.DRAIN_SECONDS)
        self.assertLess(total, orig * 0.8)                     # 원본 그대로였다면 orig — 즉시 빨라졌다
        self.assertAlmostEqual(total - drain, fast, delta=0.15 * SR)   # WSOLA 끝 패딩·손실(조각당 수십 ms) 여유
        self.assertEqual(h.states()[-2]["rate"], 1.5)

    def test_rate_is_clamped_to_cloud_range(self):
        self.assertEqual(tts_engine.clamp_rate(10), tts_engine.RATE_MAX)
        self.assertEqual(tts_engine.clamp_rate(0.01), tts_engine.RATE_MIN)
        self.assertEqual(tts_engine.clamp_rate("x"), 1.0)
        self.assertEqual(tts_engine.clamp_rate(float("nan")), 1.0)
        self.assertEqual(tts_engine.clamp_rate(1.23), 1.23)
        s = TtsSession("", [], lambda t, r: None, lambda: None, rate=9)
        self.assertEqual(s.rate, 5.0)

    def test_rate_choices_by_step(self):
        # 2026-10-28 Paseo 상태바 플러그인 기준(rateOptions): 1배부터 위로만 — 0.1 → 1.0~2.0, 0.25 → 1.0~5.0
        c1 = tts_engine.rate_choices(0.1)
        self.assertEqual((c1[0], c1[-1], len(c1)), (1.0, 2.0, 11))
        self.assertIn(1.3, c1)
        c2 = tts_engine.rate_choices(0.25)
        self.assertEqual((c2[0], c2[-1], len(c2)), (1.0, 5.0, 17))
        self.assertIn(1.75, c2)
        # 지금 속도가 1배보다 느리면 그 값 하나만 맨 앞에(맞춘 값)
        self.assertEqual(tts_engine.rate_choices(0.1, 0.7)[:2], [0.7, 1.0])
        self.assertEqual(tts_engine.rate_choices(0.25, 0.6)[:2], [0.5, 1.0])
        self.assertEqual(tts_engine.rate_choices(0.1, 1.3), c1)
        self.assertEqual(tts_engine.rate_choices("이상한 값"), c1)      # 모르는 간격 → 처음 간격 0.1
        self.assertEqual(tts_engine.normalize_rate_step("0.25"), 0.25)
        self.assertEqual(tts_engine.normalize_rate_step(0.5), tts_engine.DEFAULT_RATE_STEP)

    def test_snap_rate_nearest_and_faster_on_tie(self):
        # 기준 normalizeRate: 0.5~최댓값으로 자르고 1배에서 간격 몇 칸인지 Math.round(가운데면 올림)
        snap = tts_engine.snap_rate
        self.assertEqual(snap(1.37, 0.1), 1.4)
        self.assertEqual(snap(1.3, 0.25), 1.25)
        self.assertEqual(snap(0.33, 0.1), 0.5)     # 맨 아래는 0.5배
        self.assertEqual(snap(4.0, 0.25), 4.0)
        self.assertEqual(snap(9, 0.25), 5.0)
        self.assertEqual(snap(2.4, 0.1), 2.0)
        self.assertEqual(snap(1.25, 0.1), 1.3)     # 1.2 와 1.3 의 가운데 → 빠른 쪽
        self.assertEqual(snap(1.75, 0.1), 1.8)     # 0.75/0.1 = 7.5 → 올림(node 로 기준 normalizeRate 와 같음을 확인)
        self.assertEqual(snap(1.125, 0.25), 1.25)  # 1.0 과 1.25 의 가운데 → 빠른 쪽
        self.assertEqual(snap(0.7, 0.25), 0.75)
        self.assertEqual(snap(1.0, 0.1), 1.0)
        self.assertEqual(snap("x", 0.25), 1.0)
        self.assertEqual(snap(float("nan"), 0.1), 1.0)

    def test_step_rate(self):
        self.assertEqual(tts_engine.step_rate(1.0, 0.1, -1), 0.9)
        self.assertEqual(tts_engine.step_rate(0.5, 0.1, -1), 0.5)     # 끝에서는 그대로
        self.assertEqual(tts_engine.step_rate(2.0, 0.1, +1), 2.0)
        self.assertEqual(tts_engine.step_rate(4.75, 0.25, +1), 5.0)
        self.assertEqual(tts_engine.step_rate(1.3, 0.25, +1), 1.5)    # 1.3 → 맞춘 1.25 에서 한 칸

    def test_format_rate(self):
        # 기준 speedLabel: 1배는 "1.0x", 나머지는 숫자 그대로
        self.assertEqual(tts_engine.format_rate(1.3, 0.1), "1.3x")
        self.assertEqual(tts_engine.format_rate(1.25, 0.25), "1.25x")
        self.assertEqual(tts_engine.format_rate(1.0, 0.25), "1.0x")
        self.assertEqual(tts_engine.format_rate(2.0), "2x")
        self.assertEqual(tts_engine.format_rate(0.5), "0.5x")

    def test_volume_and_mute_gain(self):
        def audio_of(idx, rate, sec):
            return np.full(int(sec * SR), 10000, dtype=np.int16)

        def nth(n):
            return lambda b, h: len(h.stream.written()) == n

        def unmute_and_louder(h):
            h.session.command("unmute")
            h.session.command("setVolume", 5)   # 1.0 으로 잘린다
        h = Harness(["가."], seconds=lambda i, r: 2.0, audio_of=audio_of, volume=0.5,
                    hooks=[(nth(6), lambda h: h.session.command("mute")),
                           (nth(10), unmute_and_louder)])
        h.run()
        blocks = h.stream.written()
        seg_blocks = blocks[:20]
        self.assertEqual(sum(len(b) for b in seg_blocks), 2 * SR)   # 음소거해도 시간은 흐른다(건너뛰지 않음)
        firsts = [int(b[0]) for b in seg_blocks]
        self.assertEqual(firsts[:6], [5000] * 6)      # 볼륨 0.5
        self.assertEqual(firsts[6:10], [0] * 4)       # 음소거 — 다음 블록부터 바로
        self.assertEqual(firsts[10:], [10000] * 10)   # 음소거 해제 + 볼륨 1.0
        muted_states = [s for s in h.states() if s["muted"]]
        self.assertTrue(muted_states and all(s["can_mute"] for s in h.states()))
        self.assertEqual(h.session.volume, 1.0)
        self.assertEqual(tts_engine.clamp_volume(-1), 0.0)


class TestTiming(EngineTestBase):
    def _texts(self):
        return ["가" * 10, "나" * 20, "다" * 30]

    def test_total_is_none_until_first_audio_then_estimated(self):
        gate = threading.Event()
        # 1글자에 0.1초(속도 1.0 기준) → 1초·2초·3초, 합 6초
        h = Harness(self._texts(), seconds=lambda i, r: [10, 20, 30][i] * 0.1 / r, gates={0: gate})
        h.session.start()
        self.assertTrue(wait_until(lambda: len(h.states()) >= 1))
        first = h.states()[0]
        self.assertIsNone(first["total"])            # 첫 조각 길이를 알기 전: "계산 중"
        self.assertEqual(first["elapsed"], 0.0)
        gate.set()
        self.assertTrue(h.session.join(10))
        playing = [s for s in h.states() if s["state"] == "PLAYING" and s["total"] is not None]
        self.assertTrue(playing)
        for s in playing:
            self.assertAlmostEqual(s["total"], 6.0, places=6)
        elapsed = [s["elapsed"] for s in playing]
        self.assertEqual(elapsed, sorted(elapsed))
        # 조각 1 이 시작될 때 지난 시간은 조각 0 길이(1초)
        cur = None
        for kind, data in h.all_events():
            if kind == "segment":
                cur = data
            elif kind == "state" and cur == 1:
                self.assertGreaterEqual(data["elapsed"], 1.0 - 1e-9)
                break

    def test_estimate_follows_rate_change(self):
        # 합성은 늘 1.0(1·2·3초). 속도를 2.0 으로 바꾸면 이미 받은 조각까지 들리는 시간이 곧바로 절반 → 전체 3초
        h = Harness(self._texts(), seconds=lambda i, r: [10, 20, 30][i] * 0.1,
                    hooks=[(at_block(0, 2), lambda h: h.session.set_rate(2.0))])
        h.run()
        after = [s for s in h.states() if s["rate"] == 2.0 and s["state"] == "PLAYING"]
        self.assertTrue(after)
        for s in after:
            self.assertAlmostEqual(s["total"], 3.0, places=6)

    def test_loading_shown_only_after_two_seconds(self):
        gate = threading.Event()
        h = Harness(["가.", "나."], seconds=lambda i, r: 0.5, gates={0: gate})
        h.session.start()
        self.assertTrue(wait_until(lambda: len(h.states()) >= 1))
        self.assertEqual(h.states()[0]["state"], "PLAYING")
        h.clock.advance(1.5)
        time.sleep(0.05)
        self.assertNotIn("LOADING", [s["state"] for s in h.states()])
        h.clock.advance(0.6)   # 2.1초 기다림
        self.assertTrue(wait_until(lambda: any(s["state"] == "LOADING" for s in h.states())))
        loading = [s for s in h.states() if s["state"] == "LOADING"][0]
        self.assertFalse(loading["can_prev"] or loading["can_next"])   # 확장: PLAYING·PAUSED 때만 이동 가능
        gate.set()
        self.assertTrue(h.session.join(10))
        names = [s["state"] for s in h.states()]
        self.assertEqual(names[names.index("LOADING") + 1], "PLAYING")


class TestGoogleSynthesize(unittest.TestCase):
    """make_google_synthesize — 가짜 texttospeech 모듈과 가짜 클라이언트로(실제 호출 없음)."""

    @staticmethod
    def fake_tts(markup_field=True):
        fields = {"text": 1, "ssml": 1}
        if markup_field:
            fields["markup"] = 1

        class SynthesisInput:
            meta = types.SimpleNamespace(fields=fields)

            def __init__(self, text=None, markup=None):
                self.text = text
                self.markup = markup

        class VoiceSelectionParams:
            def __init__(self, language_code, name):
                self.language_code = language_code
                self.name = name

        class AudioConfig:
            def __init__(self, audio_encoding, sample_rate_hertz, speaking_rate):
                self.audio_encoding = audio_encoding
                self.sample_rate_hertz = sample_rate_hertz
                self.speaking_rate = speaking_rate

        return types.SimpleNamespace(SynthesisInput=SynthesisInput, VoiceSelectionParams=VoiceSelectionParams,
                                     AudioConfig=AudioConfig,
                                     AudioEncoding=types.SimpleNamespace(LINEAR16="LINEAR16"))

    class ApiError(Exception):
        """google.api_core 예외 흉내 — code 가 HTTP 상태."""

        def __init__(self, code):
            super().__init__(f"{code} error")
            self.code = code

    class FakeClient:
        def __init__(self, reject_markup=False, content=None, reject_code=400):
            self.reject_markup = reject_markup
            self.reject_code = reject_code
            self.requests = []
            self.content = content if content is not None else b"H" * 44 + np.array([1, 2, 3], np.int16).tobytes()

        def synthesize_speech(self, input, voice, audio_config):
            self.requests.append((input, voice, audio_config))
            if input.markup is not None and self.reject_markup:
                raise TestGoogleSynthesize.ApiError(self.reject_code)
            return types.SimpleNamespace(audio_content=self.content)

    def test_korean_chirp_uses_markup_first(self):
        client = self.FakeClient()
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Callirrhoe")
        audio = synth("사과, 배.", 1.2)
        self.assertEqual(audio.tolist(), [1, 2, 3])
        self.assertEqual(len(client.requests), 1)
        inp, voice, cfg = client.requests[0]
        self.assertEqual(inp.markup, readaloud_text.pauses_markup("사과, 배.", "ko-KR", "Chirp3-HD"))
        self.assertIn("[pause short]", inp.markup)
        self.assertIsNone(inp.text)
        self.assertEqual((voice.language_code, voice.name), ("ko-KR", "ko-KR-Chirp3-HD-Callirrhoe"))
        self.assertEqual((cfg.audio_encoding, cfg.sample_rate_hertz, cfg.speaking_rate), ("LINEAR16", 24000, 1.2))

    def test_rejected_markup_falls_back_to_text(self):
        client = self.FakeClient(reject_markup=True)
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Callirrhoe")
        self.assertEqual(synth("사과, 배.", 1.0).tolist(), [1, 2, 3])
        self.assertEqual([r[0].markup is not None for r in client.requests], [True, False])
        self.assertEqual(client.requests[1][0].text, "사과, 배.")

    def test_markup_other_errors_fail_at_once(self):
        # 기준 tts.ts: markup 은 400 일 때만 평문으로 다시 — 인증(401·403)·한도(429)·시간 초과(504)는 바로 실패
        for code in (401, 403, 429, 504):
            client = self.FakeClient(reject_markup=True, reject_code=code)
            synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Zephyr")
            with self.assertRaises(TestGoogleSynthesize.ApiError):
                synth("사과, 배.", 1.0)
            self.assertEqual(len(client.requests), 1)

    def test_long_text_split_into_requests_and_joined(self):
        # 2000바이트(UTF-8)를 넘는 글은 문장 경계에서 나눠 차례로 요청하고 소리를 이어 붙인다
        client = self.FakeClient()
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Zephyr")
        sentence = "가" * 300 + "."          # 901바이트
        audio = synth(" ".join([sentence] * 5), 1.0)
        self.assertEqual(len(client.requests), 3)   # 2 + 2 + 1 문장
        self.assertEqual(audio.tolist(), [1, 2, 3] * 3)
        for inp, _voice, _cfg in client.requests:
            self.assertLessEqual(len((inp.markup or inp.text).encode("utf-8")), 2000)

    def test_text_only_when_markup_not_applicable(self):
        for voice_name, text, field in [("ko-KR-Wavenet-A", "사과, 배.", True),          # Chirp3-HD 아님
                                        ("ko-KR-Chirp3-HD-Callirrhoe", "사과 배.", True),  # 쉼표·화살표 없음
                                        ("ko-KR-Chirp3-HD-Callirrhoe", "사과, 배.", False)]:  # 라이브러리에 markup 없음
            client = self.FakeClient()
            synth = tts_engine.make_google_synthesize(client, self.fake_tts(field), voice_name)
            synth(text, 1.0)
            self.assertEqual(len(client.requests), 1)
            self.assertIsNone(client.requests[0][0].markup)
            self.assertEqual(client.requests[0][0].text, text)

    def test_rate_clamped_and_header_stripped(self):
        client = self.FakeClient()
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Wavenet-A")
        synth("가.", 9.0)
        self.assertEqual(client.requests[0][2].speaking_rate, tts_engine.RATE_MAX)
        empty = tts_engine.make_google_synthesize(self.FakeClient(content=b"H" * 44), self.fake_tts(), "ko-KR-Wavenet-A")
        self.assertIsNone(empty("가.", 1.0))

    # ── 사용량 세기(on_sent, 2026-11-01 — Paseo countUsage 와 같게: 성공한 요청에 실제로 보낸 글) ──
    def test_on_sent_gets_markup_when_markup_succeeds(self):
        client, sent = self.FakeClient(), []
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Zephyr", on_sent=sent.append)
        synth("사과, 배.", 1.0)
        self.assertEqual(sent, [client.requests[0][0].markup])
        self.assertIn("[pause short]", sent[0])   # 쉼 표지까지 센다

    def test_on_sent_skips_rejected_markup_and_failures(self):
        client, sent = self.FakeClient(reject_markup=True), []
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Zephyr", on_sent=sent.append)
        synth("사과, 배.", 1.0)
        self.assertEqual(sent, ["사과, 배."])        # 400 으로 거절된 markup 은 안 세고 평문만
        client, sent = self.FakeClient(reject_markup=True, reject_code=429), []
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Chirp3-HD-Zephyr", on_sent=sent.append)
        with self.assertRaises(TestGoogleSynthesize.ApiError):
            synth("사과, 배.", 1.0)
        self.assertEqual(sent, [])                   # 실패한 요청은 안 센다

    def test_on_sent_per_request_and_errors_swallowed(self):
        client, sent = self.FakeClient(), []
        synth = tts_engine.make_google_synthesize(client, self.fake_tts(), "ko-KR-Wavenet-A", on_sent=sent.append)
        sentence = "가" * 300 + "."
        synth(" ".join([sentence] * 5), 1.0)
        self.assertEqual(sent, [r[0].text for r in client.requests])   # 나눠 보낸 요청마다 한 번씩
        self.assertEqual(len(sent), 3)

        def broken(_text):
            raise RuntimeError("disk full")
        synth = tts_engine.make_google_synthesize(self.FakeClient(), self.fake_tts(), "ko-KR-Wavenet-A", on_sent=broken)
        self.assertEqual(synth("가.", 1.0).tolist(), [1, 2, 3])          # 세기 실패는 읽기에 영향 없음

    def test_voice_helpers(self):
        self.assertEqual(tts_engine.voice_lang_of("ko-KR-Chirp3-HD-Callirrhoe"), "ko-KR")
        self.assertEqual(tts_engine.voice_type_of("ko-KR-Chirp3-HD-Callirrhoe"), "Chirp3-HD")
        self.assertEqual(tts_engine.voice_lang_of("en-US-Neural2-F"), "en-US")
        self.assertEqual(tts_engine.voice_type_of("ko-KR-Wavenet-A"), "Wavenet")
        self.assertEqual(tts_engine.voice_lang_of(""), "ko-KR")
        self.assertIsNone(tts_engine.voice_type_of("이상한이름"))
        self.assertTrue(tts_engine.is_silent_segment("  .  "))
        self.assertTrue(tts_engine.is_silent_segment("\n\n"))
        self.assertFalse(tts_engine.is_silent_segment(".."))
        self.assertEqual(tts_engine.count_spoken_chars(" 가 나\n다 "), 3)


class TestRobustness(EngineTestBase):
    """2026-09-28 깨 보기에서 찾은 결함의 재발 방지 (수정 전 엔진에서는 모두 실패했다)."""

    def test_session_end_is_not_delayed_by_synthesis_in_flight(self):
        # 합성 요청이 네트워크에 걸린 채(gate) 정지 → 옛 코드는 합성 스레드를 1초 기다린 뒤에야 session_end 를 보내
        # 하단 바가 1초 동안 "재생 중" 으로 남았고, 새 읽기도 1초 늦게 시작했다
        gate = threading.Event()
        reached = threading.Event()
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 5.0, gates={1: gate},
                    hooks=[(at_block(0, 3), lambda h: reached.set())])
        h.session.start()
        self.assertTrue(reached.wait(5))
        opened = []
        new_clock = FakeClock()
        new_stream = FakeStream(new_clock)
        new = TtsSession("원문2", [{"text": "라.", "src_start": 0, "src_end": 2}],
                         FakeSynth(["라."], seconds=lambda i, r: 0.2),
                         lambda: (opened.append(time.monotonic()), new_stream)[1], None,
                         clock=new_clock, poll=POLL, previous=h.session)
        t0 = time.monotonic()
        h.session.stop()
        new.start()
        try:
            self.assertTrue(wait_until(lambda: "session_end" in h.kinds() and opened, 3))
            self.assertLess(opened[0] - t0, 0.5, "새 읽기가 옛 합성 스레드를 기다렸다")
            self.assertEqual(h.states()[-1]["state"], "STOPPED")
            self.assertTrue(h.session.is_alive())   # 합성 스레드는 아직 네트워크에 걸려 있다(좀비 아님 — 곧 끝남)
        finally:
            gate.set()
        self.assertTrue(new.join(5))
        self.assertTrue(h.session.join(5))

    def test_producer_crash_ends_session_instead_of_waiting_forever(self):
        class BoomList(list):
            """합성 스레드가 조각 1 을 볼 때만 터진다(합성 스레드 안의 예상 못 한 버그 흉내)."""
            def __getitem__(self, i):
                if i == 1 and threading.current_thread().name == "tts-producer":
                    raise IndexError("합성 스레드 버그 흉내")
                return list.__getitem__(self, i)
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 0.5)
        h.session._blank = BoomList(h.session._blank)
        h.session.start()
        ok = h.session.join(3)
        if not ok:
            h.session.stop()
            h.session.join(3)
        self.assertTrue(ok, "합성 스레드가 죽었는데 재생 스레드가 영원히 기다린다")
        self.assertEqual(runs_of(h.stream.written()), [(0, 0, 5)])
        self.assertEqual(h.kinds()[-1], "session_end")

    def test_stop_does_not_block_while_stream_is_draining(self):
        # 정상 종료의 stream.stop()(남은 버퍼를 다 들려줄 때까지 막힘) 도중에 stop() → Tk 메인이 막히면 안 된다
        class SlowStop(FakeStream):
            def __init__(self, clock):
                super().__init__(clock)
                self.in_stop = threading.Event()

            def stop(self):
                self.in_stop.set()
                time.sleep(0.4)
                super().stop()
        clock = FakeClock()
        stream = SlowStop(clock)
        s = TtsSession("원문", [{"text": "가.", "src_start": 0, "src_end": 2}],
                       FakeSynth(["가."], seconds=lambda i, r: 0.2), lambda: stream, None, clock=clock, poll=POLL)
        s.start()
        self.assertTrue(stream.in_stop.wait(5))
        t0 = time.monotonic()
        s.stop()
        self.assertLess(time.monotonic() - t0, 0.1)
        self.assertTrue(s.join(5))
        self.assertTrue(stream.closed)

    def test_stop_right_after_stream_registration_still_aborts(self):
        # stop() 이 락을 못 잡고 그냥 돌아가도(스트림 등록 중) 재생 스레드가 멈춤 신호를 보고 abort 해야 한다
        clock = FakeClock()
        stream = FakeStream(clock)
        holder = {}

        def open_stream():
            holder["s"].stop()          # 스트림을 돌려주기 직전에 정지 — 등록 전후 경계
            return stream
        s = TtsSession("원문", [{"text": "가.", "src_start": 0, "src_end": 2}],
                       FakeSynth(["가."], seconds=lambda i, r: 5.0), open_stream, None, clock=clock, poll=POLL)
        holder["s"] = s
        s.start()
        self.assertTrue(s.join(3))
        self.assertTrue(stream.aborted and stream.closed)
        self.assertEqual(stream.written(), [])

    def test_thread_start_failure_sends_session_end_and_leaves_no_thread(self):
        h = Harness(["가."], seconds=lambda i, r: 0.2)
        orig = threading.Thread.start

        def bad_start(thread):
            if thread.name == "tts-player":
                raise RuntimeError("can't start new thread (흉내)")
            return orig(thread)
        threading.Thread.start = bad_start
        try:
            with self.assertRaises(RuntimeError):
                h.session.start()
        finally:
            threading.Thread.start = orig
        self.assertEqual(h.kinds()[-1], "session_end")
        self.assertEqual(h.states()[-1]["state"], "STOPPED")
        self.assertTrue(h.session.join(3))            # 시작 못 한 재생 스레드를 join 해도 오류가 나지 않는다
        self.assertTrue(h.session.join_playback(0))   # 다음 읽기가 기다리지 않는다

    def test_no_segments_ends_at_once(self):
        h = Harness([])
        h.session.start()
        self.assertTrue(h.session.join(3))
        self.assertEqual(h.kinds()[0], "session_start")
        self.assertEqual(h.kinds()[-1], "session_end")
        self.assertEqual(h.stream.written(), [])

    def test_all_synthesis_failed_ends_quietly(self):
        h = Harness(["가.", "나.", "다."], fail={0, 1, 2})
        h.run()
        self.assertEqual(h.stream.written(), [])      # 드레인 무음도 흘리지 않는다
        self.assertTrue(h.stream.stopped and not h.stream.aborted)
        self.assertEqual(h.kinds()[-1], "session_end")

    def test_pause_then_stop(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(0, 3), lambda h: h.session.pause())])
        h.session.start()
        self.assertTrue(wait_until(lambda: any(s["state"] == "PAUSED" for s in h.states())))
        h.session.stop()
        self.assertTrue(h.session.join(2))
        self.assertTrue(h.stream.aborted)
        self.assertEqual(h.states()[-1]["state"], "STOPPED")

    def test_move_while_paused_stays_paused_until_resume(self):
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 1.0,
                    hooks=[(at_block(0, 3), lambda h: h.session.pause())])
        h.session.start()
        self.assertTrue(wait_until(lambda: any(s["state"] == "PAUSED" for s in h.states())))
        h.session.forward()
        h.clock.advance(1.0)   # 750ms 대기가 지남(일시정지 중엔 쓰기가 없어 가짜 시계가 안 흐르므로 직접 민다)
        self.assertTrue(wait_until(lambda: h.session._audio_idx == 1))
        n = len(h.stream.written())
        time.sleep(0.05)
        self.assertEqual(len(h.stream.written()), n, "일시정지 중인데 이동한 조각을 재생했다")
        self.assertEqual(h.states()[-1]["state"], "PAUSED")
        h.session.resume()
        self.assertTrue(h.session.join(5))
        self.assertEqual(runs_of(h.stream.written())[1:], [(1, 0, 10), (2, 0, 10)])

    def test_rapid_moves_then_stop(self):
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 3.0,
                    hooks=[(at_block(0, 3), lambda h: (h.session.forward(), h.session.forward(), h.session.stop()))])
        h.session.start()
        self.assertTrue(h.session.join(2))
        self.assertTrue(h.stream.aborted)
        self.assertEqual([r[0] for r in runs_of(h.stream.written())], [0])

    def test_rate_change_then_move(self):
        # 속도를 바꾸자마자 다음으로 이동: 다시 요청하지 않고(합성은 1.0), 이동한 조각부터 새 속도로 이어 읽는다
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 3.0,
                    hooks=[(lambda b, h: len(h.stream.written()) == 3,
                            lambda h: (h.session.set_rate(2.0), h.session.forward()))])
        h.run()
        self.assertEqual(sorted(h.synth.called()), [(0, 1.0), (1, 1.0), (2, 1.0)])
        self.assertEqual([d for k, d in h.all_events() if k == "segment"], [0, 1, 2])
        total = sum(len(b) for b in h.stream.written())
        self.assertLess(total, 7 * SR)                         # 원본 그대로였다면 9초 — 조각 1·2 는 절반 길이

    def test_volume_change_while_muted_stays_silent(self):
        def audio_of(idx, rate, sec):
            return np.full(int(sec * SR), 10000, dtype=np.int16)
        h = Harness(["가."], seconds=lambda i, r: 1.0, audio_of=audio_of,
                    hooks=[(lambda b, h: len(h.stream.written()) == 2,
                            lambda h: (h.session.set_muted(True), h.session.set_volume(0.3))),
                           (lambda b, h: len(h.stream.written()) == 5, lambda h: h.session.set_muted(False))])
        h.run()
        firsts = [int(b[0]) for b in h.stream.written()[:10]]
        self.assertEqual(firsts, [10000, 10000, 0, 0, 0, 3000, 3000, 3000, 3000, 3000])


def rate_audio(idx, rate, sec):
    """소리 값에 조각 번호와 속도를 새긴다: (idx+1)*1000 + 속도*100 → 어떤 속도 소리가 울렸는지 가려낸다."""
    return np.full(int(sec * SR), (idx + 1) * 1000 + int(round(rate * 100)), dtype=np.int16)


class TestSynthCache(EngineTestBase):
    """합성 소리 재사용 (tts_engine 모듈 설명 "합성 소리 재사용", 확장 js/tts-engines.js:385-407).

    가짜 합성의 호출 기록(h.synth.called())으로 "API 요청을 몇 번 보냈는지" 를 센다.
    옛 엔진은 이동·속도 변경 때마다 들고 있던 소리를 전부 버리고 다시 요청했다(2차 UI 검증: 고유 조각 6개에 15번).
    """

    @staticmethod
    def calls(h):
        return [i for i, _ in h.synth.called()]

    @staticmethod
    def track_cache(h):
        """블록을 쓸 때마다 캐시 칸 수를 기록한다(끝까지 SYNTH_CACHE_SIZE 를 넘지 않는지 보려고)."""
        sizes = []
        h.hooks.append([lambda b, h: sizes.append(len(h.session._cache)) or False, lambda h: None, False])
        return sizes

    def test_forward_then_rewind_needs_no_new_request(self):
        # 조각 0 을 1.1초 들은 때 다음 → (0.75초 뒤) 조각 1 → 0.6초 들은 때 이전 → (0.75초 뒤) 조각 0 처음부터.
        # 옛 엔진: 이동마다 소리를 버려 조각 0·1·2 를 다시 요청했다. 이제는 조각마다 딱 한 번.
        texts = [f"조각{i}." for i in range(5)]
        h = Harness(texts, seconds=lambda i, r: 5.0,
                    hooks=[(at_block(0, 10), lambda h: h.session.forward()),
                           (at_block(1, 5), lambda h: h.session.rewind())])
        sizes = self.track_cache(h)
        runs = h.run()
        self.assertEqual([r[:2] for r in runs[:2]], [(0, 0), (1, 0)])
        self.assertEqual(runs[2:], [(0, 0, 50), (1, 0, 50), (2, 0, 50), (3, 0, 50), (4, 0, 50)])
        self.assertEqual(sorted(self.calls(h)), [0, 1, 2, 3, 4])
        self.assertEqual(h.session._ready, {})       # 요청만 하고 안 쓰인 채 남은 소리가 없다
        self.assertLessEqual(max(sizes), tts_engine.SYNTH_CACHE_SIZE)

    def test_restart_current_segment_needs_no_new_request(self):
        # 3초가 넘은 때 이전 = 지금 조각을 처음부터. 옛 엔진은 지금 조각을 다시 요청해 그동안 무음이었다
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 5.0,
                    hooks=[(at_block(1, 35), lambda h: h.session.rewind())])
        runs = h.run()
        self.assertEqual(runs, [(0, 0, 50), (1, 0, 36), (1, 0, 50), (2, 0, 50)])
        self.assertEqual(sorted(self.calls(h)), [0, 1, 2])
        self.assertEqual(h.session._ready, {})

    def test_rate_change_needs_no_new_request(self):
        # 1.0 → 1.5 → 1.0 으로 오가도 합성 요청은 조각마다 한 번(늘 1.0). 예전에는 속도가 합성 값이라 다시 요청했다.
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 2.0,
                    hooks=[(at_block(0, 4), lambda h: h.session.set_rate(1.5)),
                           (lambda b, h: len(h.stream.written()) == 12, lambda h: h.session.set_rate(1.0))])
        h.run()
        self.assertEqual(sorted(h.synth.called()), [(i, 1.0) for i in range(4)])
        self.assertEqual([d for k, d in h.all_events() if k == "segment"], [0, 1, 2, 3])

    def test_cache_holds_two_and_drops_the_oldest(self):
        # 조각 0 에서 다음 4번(→ 4): 들고 있던 0·1·2 가 캐시로 가는데 2칸이라 가장 오래된 0 이 밀려난다.
        # 조각 4 에서 이전 4번(→ 0): 1·2 는 캐시에서 꺼내고 0 만 다시 요청. 이때 4·5·6 이 캐시로 가며 4 가 밀려난다.
        texts = [f"조각{i}." for i in range(8)]

        def jump_forward(h):
            wait_until(lambda: len(h.synth.called()) >= 3, 3)
            for _ in range(4):
                h.session.forward()

        def jump_back(h):
            wait_until(lambda: len(h.synth.called()) >= 6, 3)
            for _ in range(4):
                h.session.rewind()
        h = Harness(texts, seconds=lambda i, r: 2.0,
                    hooks=[(at_block(0, 5), jump_forward), (at_block(4, 3), jump_back)])
        sizes = self.track_cache(h)
        runs = h.run()
        self.assertEqual([r[0] for r in runs], [0, 4, 0, 1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(self.calls(h), [0, 1, 2, 4, 5, 6, 0, 3, 4, 7])
        self.assertEqual(tts_engine.SYNTH_CACHE_SIZE, 2)       # 확장 tts-engines.js:407 .slice(0, 2)
        self.assertTrue(sizes and max(sizes) <= 2, sizes)
        self.assertEqual(h.session._ready, {})

    def test_late_result_after_move_goes_to_cache_and_is_not_requested_twice(self):
        # 조각 2 요청이 네트워크에 걸린 채 "다음"(→ 1). 이동 뒤 도착한 조각 2 결과는 옛 세대라 재생 자리에 넣지
        # 않고 캐시에만 둔다. 새 자리에서도 같은 글·같은 속도의 조각 2 가 필요하므로 캐시에서 꺼내 쓴다 → 요청 1번
        gate = threading.Event()
        logs = []

        def forward_while_in_flight(h):
            wait_until(lambda: (2, 1.0) in h.synth.called(), 3)   # 조각 2 요청이 나가 걸린 뒤에 누른다
            h.session.forward()
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 2.0, gates={2: gate}, log=logs.append,
                    hooks=[(at_block(0, 3), forward_while_in_flight)])
        h.session.start()
        # 이동 적용 뒤(조각 1 은 가짜 시간이라 순식간에 지나가고 조각 2 를 기다리며 멈춘다) 결과를 도착시킨다
        self.assertTrue(wait_until(lambda: h.session._cur >= 1))
        gate.set()
        self.assertTrue(h.session.join(10))
        runs = runs_of(h.stream.written())
        self.assertEqual(runs[1:], [(1, 0, 20), (2, 0, 20), (3, 0, 20)])
        self.assertEqual(sorted(self.calls(h)), [0, 1, 2, 3])
        self.assertTrue(any("캐시에만" in m for m in logs), logs)
        self.assertEqual(h.session._ready, {})

    def test_request_in_flight_during_rate_change_is_still_used(self):
        # 속도 변경은 세대 번호를 올리지 않는다(합성 값이 아니므로) — 받는 중이던 조각 1 소리도 그대로 쓴다(다시 요청 없음)
        gate = threading.Event()

        def faster_while_in_flight(h):
            wait_until(lambda: (1, 1.0) in h.synth.called(), 3)
            h.session.set_rate(2.0)
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 2.0, gates={1: gate},
                    hooks=[(lambda b, h: len(h.stream.written()) == 3, faster_while_in_flight)])
        h.session.start()
        self.assertTrue(wait_until(lambda: h.session.rate == 2.0))
        gate.set()
        self.assertTrue(h.session.join(10))
        self.assertEqual(h.synth.called(), [(0, 1.0), (1, 1.0), (2, 1.0)])
        self.assertEqual([d for k, d in h.all_events() if k == "segment"], [0, 1, 2])

    def test_stop_after_move_with_request_in_flight_leaves_no_thread(self):
        # 이동 직후 합성이 걸린 채 정지 → 늦게 온 결과는 캐시에도 안 넣고 끝난다. 스레드가 남지 않는다(좀비 함정)
        baseline = threading.active_count()
        gate = threading.Event()

        def forward_while_in_flight(h):
            wait_until(lambda: (2, 1.0) in h.synth.called(), 3)
            h.session.forward()
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 2.0, gates={2: gate},
                    hooks=[(at_block(0, 3), forward_while_in_flight)])
        h.session.start()
        self.assertTrue(wait_until(lambda: h.session._cur >= 1))
        h.session.stop()
        gate.set()
        self.assertTrue(h.session.join(2.0))
        self.assertTrue(wait_until(lambda: threading.active_count() == baseline, 2.0))
        self.assertTrue(h.session._stop_event.is_set())
        self.assertEqual(h.kinds().count("session_end"), 1)
        self.assertNotIn("다.", [e[0] for e in h.session._cache])

    def test_cache_rules_follow_extension(self):
        # 확장 tts-engines.js:403-407: 최근 것이 앞 · 2개까지 · 글 하나당 1개 · 먼저 보낸 요청은 새 것을 못 덮음 · 실패 제외.
        # 2026-09-28 부터 합성은 늘 속도 1.0(SYNTH_RATE) 이라 캐시에 속도 구분이 없다(속도 우선 규칙도 쓰이지 않음).
        s = TtsSession("", [{"text": "가."}, {"text": "나."}, {"text": "다."}], lambda t, r: None, lambda: None)
        a = np.ones(10, np.int16)
        b = np.ones(5, np.int16)
        R = tts_engine.SYNTH_RATE

        def keys():
            return [(t, sq) for t, _r, _a, sq in s._cache]
        with s._cond:
            s._cache_put_locked("가.", R, a, 1)
            s._cache_put_locked("가.", R, a, 2)
            self.assertEqual(keys(), [("가.", 2)])                    # 같은 글은 1개(나중 요청)
            s._cache_put_locked("나.", R, a, 3)
            s._cache_put_locked("다.", R, a, 4)
            self.assertEqual(keys(), [("다.", 4), ("나.", 3)])        # 2개까지 — 가장 오래된 "가." 밀려남
            s._cache_put_locked("나.", R, b, 1)
            self.assertEqual(keys(), [("다.", 4), ("나.", 3)])        # 먼저 보낸 요청(순번 1)은 새 것(3)을 못 덮음
            s._cache_put_locked("가.", R, None, 6)
            s._cache_put_locked("가.", R, np.zeros(0, np.int16), 7)
            self.assertEqual(keys(), [("다.", 4), ("나.", 3)])        # 실패·빈 소리는 넣지 않음
            self.assertTrue(s._take_cached_locked(2))                 # "다." → 꺼내 씀
            self.assertIs(s._ready[2][0], a)
            self.assertEqual(keys(), [("나.", 3)])                    # 꺼낸 것은 캐시에서 빠진다
            self.assertFalse(s._take_cached_locked(0))                # "가." 는 없다
        off = TtsSession("", [{"text": "가."}], lambda t, r: None, lambda: None, cache_size=0)
        with off._cond:
            off._cache_put_locked("가.", R, a, 1)
            self.assertEqual(off._cache, [])

    # (뺀 테스트) test_rate_back_then_move_keeps_current_rate_sound — 속도를 캐시 키로 비교하던 시절의 결함
    # ("1.0 → 1.5 → 1.0 뒤 이전" 에서 1.0 소리가 1.5 소리에 밀려 버려짐) 재발 방지였다. 2026-09-28 부터 합성은 늘 1.0 이라
    # 캐시에 속도 구분이 없어 그 결함이 생길 수 없다. 속도를 오가도 다시 요청하지 않는 것은 test_rate_change_needs_no_new_request.

    def test_new_reading_starts_with_empty_cache(self):
        # 정지 직후 같은 글·다른 글을 새로 읽어도 앞 읽기의 소리를 쓰지 않는다(캐시는 세션 안에만 — 음성이 바뀌었을
        # 수 있다. 확장도 읽기마다 새 options 라 앞 읽기 소리를 안 쓴다: document.js:276-285).
        texts = ["가.", "나.", "다."]
        first = Harness(texts, seconds=lambda i, r: 2.0,
                        hooks=[(at_block(0, 3), lambda h: h.session.forward())])
        first.run()
        self.assertTrue(first.session._cache)                       # 앞 읽기 캐시에 소리가 남아 있는 상태에서
        again = Harness(texts, seconds=lambda i, r: 2.0, previous=first.session)
        self.assertEqual(again.session._cache, [])
        again.run()
        self.assertEqual(again.synth.called(), [(0, 1.0), (1, 1.0), (2, 1.0)])   # 같은 글이어도 새로 요청

    def test_new_session_does_not_keep_previous_session_alive(self):
        # 새 세션이 앞 세션(previous=)을 계속 붙잡으면, 읽는 중에 새 글 읽기를 반복할 때 세션 사슬이 생겨
        # 멈춘 세션마다 남은 소리(_ready·_audio·캐시)가 메모리에 쌓였다(2026-09-28 반증 — tts_engine._play 주석)
        import gc
        import weakref
        old = Harness(["가.", "나."], seconds=lambda i, r: 2.0,
                      hooks=[(at_block(0, 3), lambda h: h.session.stop())])
        old.run()
        ref = weakref.ref(old.session)
        new = Harness(["다."], seconds=lambda i, r: 0.5, previous=old.session)
        new.run()
        del old
        gc.collect()
        self.assertIsNone(ref(), "끝난 새 세션이 앞 세션을 아직 붙잡고 있다")
        self.assertIsNone(new.session._previous)


def fatal_audio(bad, attempts=None):
    """audio_of: 조각 bad 의 요청이면 SegmentFailed(번역 실패 흉내). attempts 가 있으면 그 횟수만큼만 실패한다."""
    left = {"n": attempts}

    def audio_of(idx, rate, sec):
        if idx in bad and (left["n"] is None or left["n"] > 0):
            if left["n"] is not None:
                left["n"] -= 1
            raise tts_engine.SegmentFailed(f"번역 실패 {idx}")
        return block_audio(idx, sec)
    return audio_of


class TestSegmentFailed(EngineTestBase):
    """SegmentFailed(번역 실패) — 건너뛰지 않고 그 조각 차례에 멈춘다 (2026-09-29 사용자 결정)."""

    def test_stops_at_failed_segment_after_earlier_segments_play(self):
        h = Harness(["가.", "나.", "다.", "라."], seconds=lambda i, r: 0.3, audio_of=fatal_audio({2}))
        runs = h.run()
        # 앞 조각(0·1)은 끝까지 들리고, 실패한 조각 2 에서 멈춘다(3 은 들리지 않음)
        self.assertEqual(runs, [(0, 0, 3), (1, 0, 3)])
        events = h.all_events()
        kinds = [k for k, _ in events]
        self.assertEqual(kinds.count("segment_failed"), 1)
        failed = [d for k, d in events if k == "segment_failed"][0]
        self.assertEqual(failed, {"index": 2, "message": "번역 실패 2"})
        # 순서: segment_failed → (마지막) state STOPPED → session_end
        i = kinds.index("segment_failed")
        self.assertEqual(kinds[-1], "session_end")
        self.assertEqual(kinds[-2], "state")
        self.assertEqual(events[-2][1]["state"], "STOPPED")
        self.assertLess(i, len(kinds) - 2)
        # 정상 종료처럼 남은 버퍼를 들려주고 닫는다(abort 아님). 끝 드레인 무음은 "다 읽음" 때만이라 없다
        self.assertTrue(h.stream.stopped and h.stream.closed)
        self.assertFalse(h.stream.aborted)
        self.assertTrue(h.stream.written()[-1].any())

    def test_first_segment_failure_plays_nothing(self):
        h = Harness(["가.", "나."], seconds=lambda i, r: 0.3, audio_of=fatal_audio({0}))
        self.assertEqual(h.run(), [])
        self.assertEqual([d for k, d in h.all_events() if k == "segment_failed"],
                         [{"index": 0, "message": "번역 실패 0"}])
        self.assertEqual(h.kinds()[-1], "session_end")

    def test_move_forgets_failure_and_retries(self):
        # 조각 1 은 첫 요청만 실패한다. 조각 0 을 읽는 동안 실패가 기록된 뒤 "다음" → 이동하면 다시 요청해서 읽는다
        def forward_after_failure(h):
            assert wait_until(lambda: 1 in h.session._failed), "조각 1 실패가 기록되지 않았다"
            h.session.forward()
        h = Harness(["가.", "나.", "다."], seconds=lambda i, r: 2.0 if i == 0 else 0.3,
                    audio_of=fatal_audio({1}, attempts=1),
                    hooks=[(at_block(0, 2), forward_after_failure)])
        runs = h.run()
        self.assertEqual([r[0] for r in runs], [0, 1, 2])
        self.assertEqual(runs[1], (1, 0, 3))
        self.assertNotIn("segment_failed", h.kinds())
        self.assertEqual([i for i, _ in h.synth.called()].count(1), 2)


# ════════════════════════════════════════════════════════════════════
# whisperer.py 연결부 — import 하지 않는다(트레이·전역 키보드 훅이 뜬다).
# 소스에서 필요한 함수만 AST 로 뽑아 가짜 부품(가짜 합성·가짜 스트림·가짜 바/리더)과 함께 돌린다.
# ════════════════════════════════════════════════════════════════════

_GLUE_FUNCS = ["stop_current_playback", "_make_tts_event_handler", "speak_text", "stop_tts", "_safe_ui",
               "_ensure_reading_ui", "_on_bar_command", "_on_reader_geometry_changed", "_show_reader_window",
               "_hide_reading_ui", "_handle_tts_event", "toggle_reader_window",
               # 원문 위 형광펜 연결(2026-09-28) — speak_text·_handle_tts_event·_show_reader_window 가 부른다
               "_ensure_source_highlighter", "_source_highlight_active", "_source_highlight_blocks_reader",
               "_begin_source_highlight", "_on_source_highlight_result", "_end_source_highlight",
               # 번역문 막(2026-09-29) — _handle_tts_event 가 부른다
               "_caption_for",
               # 하단 바 속도 목록(2026-10-24) — _ensure_reading_ui 가 부른다
               "_rate_menu_items", "_refresh_bar_rate_choices", "_step_rate",
               # 문단 형광펜·읽기 단축키(2026-10-28 Paseo 기준) — _show_reader_window·_handle_tts_event·키 필터가 부른다
               "_paragraphs_of", "_para_index", "_read_key_action",
               # 따라 읽기 창(2026-10-28) — read_selected_text·키 필터가 부른다
               "_close_follow_dialog", "_follow_dialog_key", "_speak_or_ask_follow", "_show_follow_dialog"]
_GLUE_VARS = ["_tts_state_lock", "_FOLLOW_STOP_TEXT"]


class _HookedGlobals(dict):
    """전역 이름 읽기를 가로챌 수 있는 이름공간. exec 로 만든 함수는 이 dict 를 전역으로 쓰고,
    dict 하위 클래스면 CPython 이 LOAD_GLOBAL 때 __getitem__ 을 부른다 → 스레드가 "전역을 읽은 직후" 에 멈춰 세울 수 있다.
    가로채기 함수는 이름공간의 "__hook__" 키에 넣는다(dict.__setitem__ 으로)."""

    def __getitem__(self, key):
        value = dict.__getitem__(self, key)
        hook = dict.get(self, "__hook__")
        if hook is not None:
            hook(key, value)
        return value


def _load_glue(ui_log):
    import ast
    src_path = os.path.join(APP_DIR, "whisperer.py")
    with open(src_path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    variables = [n for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id in _GLUE_VARS for t in n.targets)]
    missing = [f for f in _GLUE_FUNCS if f not in funcs]
    assert not missing, f"whisperer.py 에서 함수를 못 찾음: {missing}"
    module = ast.Module(body=variables + [funcs[f] for f in _GLUE_FUNCS], type_ignores=[])
    code = compile(module, src_path, "exec")

    class Bar:
        height = 48

        def __init__(self, root, on_command, get_msg, **kw):
            ui_log.append(("bar.init",))
            self.init_kw = kw          # 앱이 넘긴 선택 인자(show_settings=False — 2026-10-24 설정 버튼 제거)
            self.rate_choices = None

        def set_rate_choices(self, items):
            self.rate_choices = list(items)   # 닫기 옆 속도 목록(2026-10-24)

        def show(self, work_area):
            ui_log.append(("bar.show",))

        def hide(self):
            ui_log.append(("bar.hide",))

        def update(self, st):
            ui_log.append(("bar.update", st["state"]))

    class Reader:
        def __init__(self, root, get_msg, on_geometry_changed=None):
            pass

        def start(self, source_text, segments):
            ui_log.append(("reader.start",))

        def show(self, work_area, bar_height, geometry=None):
            ui_log.append(("reader.show",))

        def highlight(self, idx):
            ui_log.append(("reader.highlight", idx))

        def end(self):
            ui_log.append(("reader.end",))

    streams = []

    def stream_factory(sample_rate=SR):
        def open_stream():
            s = FakeStream(FakeClock(), on_write=lambda b: time.sleep(0.005))   # 실제 장치처럼 천천히(블록당 5ms)
            streams.append(s)
            return s
        return open_stream

    synth_texts = []   # 합성에 실제로 들어간 글(번역 시험용)
    counted = []       # 사용량 세기로 넘어간 (목소리, 글, 키 이름표)
    billed = []        # 노을 과금 초로 넘어간 (초, 키 이름표)

    def make_synth(client, tts, voice_name, sample_rate=SR, log=None, on_sent=None):
        def synth(text, rate):
            synth_texts.append(text)
            if on_sent is not None:
                on_sent(text)                                       # 진짜처럼 성공한 요청마다 사용량 세기로
            return np.full(int(SR * 10.0), 1000, dtype=np.int16)   # 조각마다 10초 소리(100블록 ≈ 0.5초)
        return synth

    engine = types.SimpleNamespace(**{k: getattr(tts_engine, k) for k in dir(tts_engine) if not k.startswith("__")})
    engine.sounddevice_stream_factory = stream_factory
    engine.make_google_synthesize = make_synth
    engine.play_start_beep = lambda: None
    ns = _HookedGlobals({
        "__builtins__": __builtins__, "__name__": "whisperer_glue",
        "os": os, "sys": sys, "threading": threading, "time": time, "logging": types.SimpleNamespace(
            error=lambda *a, **k: None, warning=lambda *a, **k: None, info=lambda *a, **k: None),
        "readaloud_text": readaloud_text, "spoken_text": __import__("spoken_text"), "tts_engine": engine,
        "queue": __import__("queue"), "_reading_paragraphs": None, "_painted_para": None,
        "gui_queue": __import__("queue").Queue(), "log_to_console": lambda msg: None, "save_settings": lambda: None,
        "update_tray_menu": lambda: None, "root": object(), "get_msg": lambda k, *a: k,
        "BottomBar": Bar, "ReaderWindow": Reader, "bottom_bar": None, "reader_window": None,
        "google_tts": object(), "google_tts_client": object(), "tts_voice_name": "ko-KR-Chirp3-HD-Callirrhoe",
        "tts_speaking_rate": 1.0, "tts_volume": 1.0, "tts_rate_step": 0.1,
        "reader_window_enabled": True, "reader_window_geometry": None,
        "_reading_work_area": None, "_reading_segment_idx": None, "_get_english_words": lambda: None,
        "_current_work_area": lambda: (0, 0, 1920, 1040),
        "tts_playing": False, "tts_paused": False, "tts_stop_event": threading.Event(), "tts_session": None,
        "sd": types.SimpleNamespace(stop=lambda: None), "_streams": streams,
        # 원문 위 형광펜: 기본은 "모듈 없음"(None) — 예전 리더 창 흐름 그대로. 형광펜을 시험할 땐 테스트가 바꿔 넣는다
        "SourceHighlighter": None, "source_highlighter": None, "source_highlight_enabled": True,
        "_source_hl_session": None, "_source_hl_state": None, "_reading_ui_session": None,
        # 번역(2026-09-29): 기본은 끔 — 예전 흐름 그대로. 번역을 시험할 땐 테스트가 켜고 가짜 번역기를 넣는다
        "translation": translation, "translate_enabled": False, "active_translator": None,
        "translation_overlay_enabled": True, "_translation_lookup": None,
        "_notify_segment_failed": lambda data: ui_log.append(("notify_failed", data)),
        "_synth_texts": synth_texts,
        # 사용량 세기(2026-11-01): 진짜는 %APPDATA% 파일에 쓴다 — 시험에선 (목소리, 글)만 모은다
        "_counted": counted,
        "_count_tts_usage": lambda voice, sent, key_mark=None: counted.append((voice, sent, key_mark)),
        # 노을 과금 초(12-02 요청 186ff84b) — (초, 키 이름표)만 모은다
        "_billed": billed,
        "_count_noeul_seconds": lambda sec, key_mark=None: billed.append((sec, key_mark)),
        "google_tts_key_mark": {"id": "c0b1947007b8", "tail": "1234"},   # 키별 칸(2026-11-12) — 가짜 키의 이름표
        # 따라 읽기 창(2026-10-28): 기본은 "모듈 없음" — 예전 흐름 그대로. 시험할 땐 테스트가 가짜를 넣는다
        "FollowDialog": None, "_follow_dialog": None, "_follow_dialog_open": False, "_follow_ask_seq": 0,
    })
    exec(code, ns)
    return ns


def _pump(ns, until, timeout=5.0):
    """check_gui_queue 대신: gui_queue 의 엔진 알림을 이 스레드(= Tk 메인 역할)에서 처리한다."""
    import queue as _q
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            while True:
                msg = ns["gui_queue"].get_nowait()
                if isinstance(msg, tuple) and msg[0] == "tts_event":
                    ns["_handle_tts_event"](*msg[1:])
                elif msg == "toggle_reader_window":
                    ns["toggle_reader_window"]()
        except _q.Empty:
            pass
        if until():
            return True
        time.sleep(0.002)
    return until()


class TestWhispererGlue(EngineTestBase):
    def tearDown(self):
        ns = getattr(self, "ns", None)
        if ns is not None:
            dict.__setitem__(ns, "__hook__", None)
            s = dict.get(ns, "tts_session")
            if s is not None:
                s.stop()
        super().tearDown()

    KO_LINE = "첫째 줄입니다 그리고 이어지는 글이 조금 더 있습니다 README 를 봅니다"
    EN_LINE = "This line is written only in English and it is long enough to stand alone."

    def test_translation_off_sends_spoken_text_as_before(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        calls = []
        dict.__setitem__(ns, "active_translator", lambda xs: calls.append(xs) or xs)
        ns["speak_text"](self.KO_LINE + "\n\n" + self.EN_LINE)   # 두 문단(2026-10-28 문단 단위)
        self.assertTrue(_pump(ns, lambda: len(ns["_synth_texts"]) >= 2))
        self.assertEqual(calls, [])
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))

    def test_translation_on_translates_only_foreign_segment(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        calls = []

        def fake_translate(xs):
            calls.append(list(xs))
            return ["영어로만 쓴 줄입니다" for _ in xs]
        dict.__setitem__(ns, "translate_enabled", True)
        dict.__setitem__(ns, "active_translator", fake_translate)
        ns["speak_text"](self.KO_LINE + "\n\n" + self.EN_LINE)   # 두 문단(2026-10-28 문단 단위)
        self.assertTrue(_pump(ns, lambda: len(ns["_synth_texts"]) >= 2))
        self.assertEqual(calls, [[self.EN_LINE]])               # 한국어 조각은 번역하지 않는다
        self.assertIn("README", ns["_synth_texts"][0])          # 한국어 조각 속 영어 용어는 그대로
        self.assertIn("영어로만 쓴 줄입니다", ns["_synth_texts"][1])
        self.assertNotIn("English", ns["_synth_texts"][1])
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertFalse([u for u in ui if u[0] == "notify_failed"])

    def test_translated_segment_passes_caption_to_source_highlighter(self):
        # 원문 위 형광펜이 칠하는 중("on")일 때: 번역된 조각은 번역문을, 아닌 조각은 None 을 넘긴다
        ui = []
        ns = self.ns = _load_glue(ui)

        class FakeHL:
            active = True

            def __init__(self):
                self.calls = []

            def highlight(self, idx, caption=None):
                self.calls.append((idx, caption))
        dict.__setitem__(ns, "translate_enabled", True)
        dict.__setitem__(ns, "active_translator", lambda xs: ["영어로만 쓴 줄입니다" for _ in xs])
        ns["speak_text"](self.KO_LINE + "\n\n" + self.EN_LINE)   # 두 문단(2026-10-28 문단 단위)
        session = dict.__getitem__(ns, "tts_session")
        self.assertTrue(_pump(ns, lambda: len(ns["_synth_texts"]) >= 2))   # 두 조각 모두 번역·합성 끝
        self.assertIs(dict.__getitem__(ns, "_translation_lookup")[0], session)
        hl = FakeHL()
        dict.__setitem__(ns, "source_highlighter", hl)
        dict.__setitem__(ns, "_source_hl_session", session)
        dict.__setitem__(ns, "_source_hl_state", "on")
        ns["_handle_tts_event"](session, "segment", 0)
        ns["_handle_tts_event"](session, "segment", 1)
        self.assertEqual(hl.calls, [(0, None), (1, "영어로만 쓴 줄입니다")])
        dict.__setitem__(ns, "translation_overlay_enabled", False)       # 설정에서 끄면 노랑 형광펜만
        ns["_handle_tts_event"](session, "segment", 1)
        self.assertEqual(hl.calls[-1], (1, None))
        dict.__setitem__(ns, "source_highlighter", None)
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertIsNone(dict.__getitem__(ns, "_translation_lookup"))   # 읽기가 끝나면 번역 결과를 놓는다

    def test_first_segment_repainted_when_translation_arrives_after_highlight(self):
        # 2026-09-29 실사용 버그: 첫 조각은 "칠하기(segment 알림)" 가 번역보다 먼저라 노랑으로 남았다.
        # 번역을 붙잡아 두어 그 순서를 만들고, 번역이 도착하면 같은 조각을 번역문 막으로 다시 칠하는지 본다.
        ui = []
        ns = self.ns = _load_glue(ui)
        gate = threading.Event()

        class FakeHL:
            active = True

            def __init__(self):
                self.calls = []

            def highlight(self, idx, caption=None):
                self.calls.append((idx, caption))

        def slow_translate(xs):
            gate.wait(5)
            return ["영어로만 쓴 줄입니다" for _ in xs]
        dict.__setitem__(ns, "translate_enabled", True)
        dict.__setitem__(ns, "active_translator", slow_translate)
        ns["speak_text"](self.EN_LINE)                       # 조각 하나 = 첫 조각이 번역 대상
        session = dict.__getitem__(ns, "tts_session")
        hl = FakeHL()
        dict.__setitem__(ns, "source_highlighter", hl)
        dict.__setitem__(ns, "_source_hl_session", session)
        dict.__setitem__(ns, "_source_hl_state", "on")
        ns["_handle_tts_event"](session, "segment", 0)     # 번역 전 칠하기 → 번역문 없음(노랑)
        self.assertEqual(hl.calls[-1], (0, None))
        gate.set()                                          # 번역 도착
        self.assertTrue(_pump(ns, lambda: hl.calls[-1] == (0, "영어로만 쓴 줄입니다")),
                        f"번역이 도착하면 같은 조각을 번역문으로 다시 칠해야 한다: {hl.calls}")
        dict.__setitem__(ns, "source_highlighter", None)
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))

    def test_translation_failure_stops_and_notifies(self):
        ui = []
        ns = self.ns = _load_glue(ui)

        def broken(xs):
            raise translation.TranslationError("번역 요청 실패 (HTTP 403): 권한 없음")
        dict.__setitem__(ns, "translate_enabled", True)
        dict.__setitem__(ns, "active_translator", broken)
        ns["speak_text"](self.EN_LINE + "\n" + self.KO_LINE)   # 첫 조각이 번역 대상 → 바로 멈춤
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        failed = [u for u in ui if u[0] == "notify_failed"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0][1]["index"], 0)
        self.assertIn("HTTP 403", failed[0][1]["message"])
        self.assertFalse(dict.__getitem__(ns, "tts_playing"))
        self.assertIn(("bar.hide",), ui)

    def test_translation_without_translator_stops_and_notifies(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        dict.__setitem__(ns, "translate_enabled", True)       # active_translator 는 None(인증 전)
        ns["speak_text"](self.EN_LINE)
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        failed = [u for u in ui if u[0] == "notify_failed"]
        self.assertEqual(len(failed), 1)
        self.assertIn("번역기", failed[0][1]["message"])

    def test_old_session_end_cannot_clobber_new_reading(self):
        # 옛 읽기의 재생 스레드가 끝 알림에서 "내가 지금 세션인가" 를 확인한 바로 그 순간에 멈춰 세우고,
        # 그 사이 Tk 메인이 새 읽기를 시작한다. 락이 없으면 옛 스레드가 뒤늦게 tts_playing=False 로 덮어써
        # 새 읽기가 재생 중인데 "재생 안 함" 으로 보인다(플로팅 아이콘 파랑, 단축키가 중지 대신 아이콘 숨김).
        ui = []
        ns = self.ns = _load_glue(ui)
        ns["speak_text"]("첫 번째 글입니다.")
        old = dict.__getitem__(ns, "tts_session")
        self.assertTrue(_pump(ns, lambda: ns["_streams"] and ns["_streams"][0].written()))
        reached = threading.Event()
        proceed = threading.Event()

        def hook(key, value):
            if key != "tts_session" or value is not old or threading.current_thread().name != "tts-player":
                return
            frame = sys._getframe(2)
            if frame.f_code.co_name == "on_event" and frame.f_locals.get("kind") == "session_end":
                dict.__setitem__(ns, "__hook__", None)   # 한 번만
                reached.set()
                proceed.wait(0.5)   # 락이 있으면 Tk 메인이 락에서 기다리므로 여기서 시간 초과로 풀린다
        dict.__setitem__(ns, "__hook__", hook)
        ns["stop_tts"]()                      # 옛 읽기 정지 → 재생 스레드가 끝 알림을 보내다 hook 에서 멈춤
        self.assertTrue(reached.wait(3))
        ns["speak_text"]("두 번째 글입니다.")   # 그 사이 새 읽기(단축키로 새 선택을 읽은 경우)
        proceed.set()
        new = dict.__getitem__(ns, "tts_session")
        self.assertIsNot(new, old)
        self.assertTrue(old.join(3))
        self.assertTrue(new.is_alive())
        self.assertTrue(dict.__getitem__(ns, "tts_playing"), "옛 세션의 끝 알림이 새 읽기의 tts_playing 을 덮어썼다")
        # 옛 세션의 늦은 알림은 새 읽기의 하단 바를 숨기지 않는다
        _pump(ns, lambda: False, timeout=0.1)
        self.assertIs(dict.__getitem__(ns, "tts_session"), new)
        self.assertNotIn(("bar.hide",), ui)
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertFalse(dict.__getitem__(ns, "tts_playing"))
        self.assertIn(("bar.hide",), ui)
        self.assertTrue(new.join(3))

    def test_new_selection_while_reading_keeps_playing_state(self):
        # 가장 흔한 경우: 읽는 중에 새 글을 선택하고 단축키 → speak_text 가 안에서 옛 읽기를 멈추고 새 세션을 넣는다.
        # 옛 읽기의 끝 알림이 "확인" 을 마친 채 멈춰 있는 동안 speak_text 가 새 세션을 넣으면(대입에 락이 없으면)
        # 옛 알림이 뒤늦게 tts_playing=False 로 덮어쓴다. speak_text 쪽 락이 이것을 막는다.
        ui = []
        ns = self.ns = _load_glue(ui)
        ns["speak_text"]("첫 번째 글입니다.")
        old = dict.__getitem__(ns, "tts_session")
        self.assertTrue(_pump(ns, lambda: ns["_streams"] and ns["_streams"][0].written()))
        reached = threading.Event()
        proceed = threading.Event()

        def hook(key, value):
            if key != "tts_session" or value is not old or threading.current_thread().name != "tts-player":
                return
            frame = sys._getframe(2)
            if frame.f_code.co_name == "on_event" and frame.f_locals.get("kind") == "session_end":
                dict.__setitem__(ns, "__hook__", None)
                reached.set()
                proceed.wait(0.5)
        dict.__setitem__(ns, "__hook__", hook)
        # speak_text 는 옛 읽기를 멈춘(stop_current_playback) 뒤 모니터 작업 영역을 구하고 나서 새 세션을 넣는다.
        # 작업 영역 조회에서 "옛 끝 알림이 hook 에 걸릴 때까지" 기다리게 해 순서를 고정한다.
        dict.__setitem__(ns, "_current_work_area", lambda: (reached.wait(2), (0, 0, 1920, 1040))[1])
        ns["speak_text"]("두 번째 글입니다.")   # 옛 끝 알림이 hook 에서 멈춘 사이 새 세션을 넣으려 한다
        proceed.set()
        self.assertTrue(reached.is_set(), "옛 세션 끝 알림이 제때 오지 않았다")
        new = dict.__getitem__(ns, "tts_session")
        self.assertIsNot(new, old)
        self.assertTrue(old.join(3))
        self.assertTrue(new.is_alive())
        self.assertTrue(dict.__getitem__(ns, "tts_playing"), "옛 세션의 끝 알림이 새 읽기의 tts_playing 을 덮어썼다")
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertTrue(new.join(3))

    def test_normal_reading_drives_bar_and_reader(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        # 빈 줄로 나눈 두 문단 = 두 조각(2026-10-28 문단 단위 — 그 전엔 줄마다 나눴다)
        ns["speak_text"]("첫 번째 줄은 이렇게 조금 길게 써서 육십 바이트를 넘깁니다.\n\n"
                         "두 번째 줄도 마찬가지로 조금 길게 써서 합쳐지지 않게 합니다.")
        self.assertTrue(dict.__getitem__(ns, "tts_playing"))
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None, timeout=10))
        self.assertFalse(dict.__getitem__(ns, "tts_playing"))
        names = [c[0] for c in ui]
        self.assertLess(names.index("bar.show"), names.index("bar.update"))
        self.assertEqual(names[-2:], ["bar.hide", "reader.end"])
        self.assertEqual([c[1] for c in ui if c[0] == "reader.highlight"], [0, 1])

    def test_reading_counts_usage_with_its_voice_and_key(self):
        # 2026-11-01 사용량: 합성한 조각마다 이 읽기의 목소리로 센다(도중에 설정에서 목소리를 바꿔도 이 읽기는 그대로)
        # 2026-11-12 키별 칸: 키도 같다 — 읽기를 시작할 때의 클라이언트 키 이름표로 센다(도중에 인증 창에서 키를 바꿔도 그대로)
        ui = []
        ns = self.ns = _load_glue(ui)
        ns["speak_text"]("첫 번째 줄은 이렇게 조금 길게 써서 육십 바이트를 넘깁니다.\n\n"
                         "두 번째 줄도 마찬가지로 조금 길게 써서 합쳐지지 않게 합니다.")
        ns["tts_voice_name"] = "ko-KR-Wavenet-A"
        ns["google_tts_key_mark"] = {"id": "8b9d16888b45", "tail": "ABCD"}
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None, timeout=10))
        counted = dict.__getitem__(ns, "_counted")
        self.assertEqual(len(counted), 2)
        self.assertEqual({v for v, _, _ in counted}, {"ko-KR-Chirp3-HD-Callirrhoe"})
        self.assertEqual([s for _, s, _ in counted], dict.__getitem__(ns, "_synth_texts"))
        self.assertEqual([k for _, _, k in counted], [{"id": "c0b1947007b8", "tail": "1234"}] * 2)

    def test_thread_start_failure_does_not_leave_playing_state(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        orig = threading.Thread.start

        def bad_start(thread):
            if thread.name == "tts-player":
                raise RuntimeError("can't start new thread (흉내)")
            return orig(thread)
        threading.Thread.start = bad_start
        try:
            ns["speak_text"]("글입니다.")      # 예외를 밖으로 올리지 않는다(로그만)
        finally:
            threading.Thread.start = orig
        self.assertFalse(dict.__getitem__(ns, "tts_playing"))
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertIn(("bar.hide",), ui)

    def test_bar_close_during_hotkey_stop(self):
        # 단축키 중지(stop_tts)와 하단 바 닫기(X → "stop")가 겹쳐도 한 번만 끝나고 상태가 맞다
        ui = []
        ns = self.ns = _load_glue(ui)
        ns["speak_text"]("글입니다.\n둘째 줄.")
        self.assertTrue(_pump(ns, lambda: ("bar.show",) in ui))
        session = dict.__getitem__(ns, "tts_session")
        ns["stop_tts"]()
        ns["_on_bar_command"]("stop")
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertTrue(session.join(3))
        self.assertFalse(dict.__getitem__(ns, "tts_playing"))
        self.assertEqual(ui[-2:], [("bar.hide",), ("reader.end",)])

    def test_bar_rate_menu_sets_rate_and_saves(self):
        # 2026-10-24 사용자 결정: 하단 바에 설정(톱니) 버튼 없음, 닫기 옆 속도 목록에서 고른다. 볼륨은 늘 1.0
        ui = []
        saved = []
        ns = self.ns = _load_glue(ui)
        dict.__setitem__(ns, "save_settings", lambda: saved.append(dict.__getitem__(ns, "tts_speaking_rate")))
        ns["speak_text"]("글입니다.\n둘째 줄.")
        self.assertTrue(_pump(ns, lambda: ("bar.show",) in ui))
        bar = dict.__getitem__(ns, "bottom_bar")
        self.assertEqual(bar.init_kw, {"show_settings": False})
        # 2026-10-28 Paseo 기준 rateOptions: 1배부터 위로 — 간격 0.1 → 1.0x~2x 11개
        self.assertEqual((bar.rate_choices[0], bar.rate_choices[-1], len(bar.rate_choices)),
                         ((1.0, "1.0x"), (2.0, "2x"), 11))
        session = dict.__getitem__(ns, "tts_session")
        self.assertEqual(session.volume, 1.0)
        ns["_on_bar_command"]("setRate", 1.3)          # 목록에서 1.3x 를 골랐다 → 바로 반영·저장
        self.assertEqual(session.rate, 1.3)
        self.assertEqual(saved, [1.3])
        ns["_on_bar_command"]("setRate", 2.5)          # 범위 밖 값 → 지금 간격으로 맞춘다
        self.assertEqual(dict.__getitem__(ns, "tts_speaking_rate"), 2.0)
        ns["_on_bar_command"]("setRate", 0.7)          # 1배 아래(Ctrl+↓ 로 내려온 값) → 목록 맨 앞 한 칸이 그 값
        self.assertEqual(bar.rate_choices[:2], [(0.7, "0.7x"), (1.0, "1.0x")])
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertTrue(session.join(3))

    def test_rate_hotkey_steps_one_and_stops_at_ends(self):
        # 2026-10-28 Paseo 기준: 읽는 동안 Ctrl+↓ 한 단계 느리게 / Ctrl+↑ 한 단계 빠르게, 0.5배·최댓값에서 멈춤
        ui = []
        saved = []
        ns = self.ns = _load_glue(ui)
        dict.__setitem__(ns, "save_settings", lambda: saved.append(dict.__getitem__(ns, "tts_speaking_rate")))
        ns["_step_rate"](1)                            # 읽지 않을 때는 아무것도 안 한다
        self.assertEqual((dict.__getitem__(ns, "tts_speaking_rate"), saved), (1.0, []))
        ns["speak_text"]("글입니다.\n둘째 줄.")
        self.assertTrue(_pump(ns, lambda: ("bar.show",) in ui))
        session = dict.__getitem__(ns, "tts_session")
        ns["_step_rate"](1)
        self.assertEqual((session.rate, dict.__getitem__(ns, "tts_speaking_rate")), (1.1, 1.1))
        ns["_step_rate"](-1)
        ns["_step_rate"](-1)
        self.assertEqual(session.rate, 0.9)
        for _ in range(5):
            ns["_step_rate"](-1)                       # 0.5 에서 멈춘다
        self.assertEqual(dict.__getitem__(ns, "tts_speaking_rate"), 0.5)
        self.assertEqual(saved, [1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5])   # 끝에서 더 누른 것은 저장도 안 한다
        dict.__setitem__(ns, "tts_rate_step", 0.25)
        dict.__setitem__(ns, "tts_speaking_rate", 5.0)
        ns["_step_rate"](1)                            # 5.0 에서 멈춘다
        self.assertEqual(dict.__getitem__(ns, "tts_speaking_rate"), 5.0)
        ns["_step_rate"](-1)
        self.assertEqual(session.rate, 4.75)
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertTrue(session.join(3))

    def test_read_keys_follow_paseo(self):
        # 2026-10-28 Paseo 기준 읽기 키: 멈춘 동안은 Ctrl+Space(다시 시작)만, 읽지 않을 때는 아무것도 안 한다
        ui = []
        ns = self.ns = _load_glue(ui)
        ns["_read_key_action"]("toggle")               # 읽지 않을 때 — 새 읽기를 시작하지 않는다
        self.assertIsNone(dict.__getitem__(ns, "tts_session"))
        ns["speak_text"]("첫 문단입니다.\n\n둘째 문단입니다.")
        self.assertTrue(_pump(ns, lambda: ("bar.show",) in ui))
        session = dict.__getitem__(ns, "tts_session")
        ns["_read_key_action"]("toggle")               # 멈춤
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_paused")))
        ns["_read_key_action"]("faster")               # 멈춘 동안 — 속도 키는 동작하지 않는다
        self.assertEqual(session.rate, 1.0)
        ns["_read_key_action"]("toggle")               # 다시 시작
        self.assertTrue(_pump(ns, lambda: not dict.__getitem__(ns, "tts_paused")))
        ns["_read_key_action"]("faster")
        self.assertEqual(session.rate, 1.1)
        ns["_read_key_action"]("slower")
        self.assertEqual(session.rate, 1.0)
        ns["stop_tts"]()
        self.assertTrue(_pump(ns, lambda: dict.__getitem__(ns, "tts_session") is None))
        self.assertTrue(session.join(3))

    def test_paragraph_index_maps_pieces_to_paragraphs(self):
        # 형광펜·리더 창은 문단을 칠한다 — 2000바이트로 나뉜 조각들은 같은 문단 번호, 원문 위치는 문단 것
        ns = self.ns = _load_glue([])
        # 같은 글자가 4번 넘게 이어지면 3개로 줄이는 규칙이 있어(spoken_text) 반복 없는 900바이트 문장을 쓴다
        long_para = " ".join(["가나다라" * 75 + "."] * 3)
        text = "첫 문단.\n\n" + long_para + "\n\n끝."
        segs = readaloud_text.split_paragraphs_for_reading(text, "ko-KR", "Chirp3-HD")
        session = types.SimpleNamespace(segments=segs)
        paras, para_of = ns["_paragraphs_of"](session)
        self.assertEqual(len(paras), 3)
        self.assertEqual(para_of, [0, 1, 1, 2])
        self.assertEqual(text[paras[1]["src_start"]:paras[1]["src_end"]], long_para)
        self.assertEqual(ns["_para_index"](session, 2), 1)
        self.assertIsNone(ns["_para_index"](session, 9))
        # 문단 번호가 없는 옛 조각은 조각 하나 = 문단 하나
        old = types.SimpleNamespace(segments=[{"text": "가.", "src_start": 0, "src_end": 2}, {"text": "나.", "src_start": 3, "src_end": 5}])
        self.assertEqual(ns["_paragraphs_of"](old)[1], [0, 1])


class TestFollowGlue(EngineTestBase):
    """따라 읽기 창 연결(2026-10-28): 한 문단 안이면 묻고, 고른 답에 따라 그 범위로 읽는다."""

    def tearDown(self):
        ns = getattr(self, "ns", None)
        if ns is not None:
            s = dict.get(ns, "tts_session")
            if s is not None:
                s.stop()
        super().tearDown()

    RESULT = {"id": 7, "inside": True, "web": True, "framework": "Chrome", "para": "고른 문단입니다.",
              "all": "고른 문단입니다.\n\n그 아래 문단입니다.", "complete": True, "pieces": 1}

    def setup_ns(self):
        ui = []
        ns = self.ns = _load_glue(ui)
        test = self

        class FakeHL:
            active = False

            def __init__(self):
                self.asks = []
                self.begins = []

            def query_follow_text(self, on_done):
                self.asks.append(on_done)

            def begin(self, source_text, segments, on_result, area=None):
                self.begins.append((source_text, area))

            def highlight(self, idx, caption=None):
                pass

            def end(self):
                pass

        class FakeDialog:
            made = []

            def __init__(self, root, message, ok_text, only_text, on_choice):
                self.texts = (message, ok_text, only_text)
                self.on_choice = on_choice
                self.is_open = False
                self.closed = False
                FakeDialog.made.append(self)

            def show(self, work_area=None):
                self.is_open = True

            def press_key(self, key):
                self.is_open = False
                self.on_choice({"enter": "follow", "esc": "cancel"}[key])

            def close(self):
                self.is_open = False
                self.closed = True

        self.hl = FakeHL()
        self.Dialog = FakeDialog
        dict.__setitem__(ns, "source_highlighter", self.hl)
        dict.__setitem__(ns, "FollowDialog", FakeDialog)
        return ns

    def session(self):
        return dict.__getitem__(self.ns, "tts_session")

    def test_one_paragraph_asks_and_enter_reads_to_the_end(self):
        ns = self.setup_ns()
        ns["_speak_or_ask_follow"]("고른 문단")
        self.assertEqual(len(self.hl.asks), 1, "한 문단이면 먼저 묻는다")
        self.assertIsNone(self.session(), "답을 고르기 전엔 읽지 않는다")
        self.hl.asks[0](dict(self.RESULT))
        self.assertTrue(dict.__getitem__(ns, "_follow_dialog_open"), "훅이 Enter·Esc 를 삼키게")
        self.assertEqual(self.Dialog.made[-1].texts, ("follow_prompt", "follow_ok", "follow_only"))
        ns["_follow_dialog_key"]("enter")
        self.assertFalse(dict.__getitem__(ns, "_follow_dialog_open"))
        self.assertEqual(self.session().source_text, self.RESULT["all"])
        self.assertEqual(self.hl.begins[-1], (self.RESULT["all"], (7, "all")), "형광펜도 따라 읽기 범위로")

    def test_two_paragraphs_read_without_asking(self):
        ns = self.setup_ns()
        ns["_speak_or_ask_follow"]("첫 문단\n\n둘째 문단")
        self.assertEqual(self.hl.asks, [])
        self.assertEqual(self.session().source_text, "첫 문단\n\n둘째 문단")
        self.assertEqual(self.hl.begins[-1], ("첫 문단\n\n둘째 문단", None))

    def test_not_inside_one_paragraph_reads_selection(self):
        ns = self.setup_ns()
        ns["_speak_or_ask_follow"]("고른 글")
        self.hl.asks[0](dict(self.RESULT, inside=False))
        self.assertEqual(self.Dialog.made, [])
        self.assertEqual(self.session().source_text, "고른 글")

    def test_esc_reads_nothing(self):
        ns = self.setup_ns()
        ns["_speak_or_ask_follow"]("고른 문단")
        self.hl.asks[0](dict(self.RESULT))
        ns["_follow_dialog_key"]("esc")
        self.assertIsNone(self.session())
        self.assertFalse(dict.__getitem__(ns, "_follow_dialog_open"))

    def test_late_answer_of_older_ask_is_dropped(self):
        ns = self.setup_ns()
        ns["_speak_or_ask_follow"]("처음 고른 글")
        ns["_speak_or_ask_follow"]("다시 고른 글")
        self.hl.asks[0](dict(self.RESULT))        # 옛 질의의 늦은 답
        self.assertEqual(self.Dialog.made, [])
        self.assertIsNone(self.session())
        self.hl.asks[1](None)                     # 모름 → 고른 글을 그대로
        self.assertEqual(self.session().source_text, "다시 고른 글")


class TestEnglishWordsData(unittest.TestCase):
    """확장의 js/english-words.js 복사본이 앱에 들어 있고, 저작권 고지가 남아 있고, exe 에도 들어가는가."""

    def test_word_list_file(self):
        path = os.path.join(APP_DIR, "data", "english-words.js")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as f:
            head = f.read(3000)
        self.assertIn("Copyright 2000-2018 by Kevin Atkinson", head)
        words = readaloud_text.load_english_words(path)
        self.assertGreater(len(words), 80000)
        self.assertIn("read", words)
        with open(os.path.join(APP_DIR, "BluemingReadAloud.spec"), encoding="utf-8") as f:
            self.assertIn("english-words.js", f.read())


if __name__ == "__main__":
    unittest.main()

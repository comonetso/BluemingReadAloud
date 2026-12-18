# -*- coding: utf-8 -*-
"""tts_usage 테스트 — 결제 달·세기·확장 기록·Paseo 파일·합계·받는 창구(실제 127.0.0.1 임의 포트).

기록 파일은 임시 폴더에만 쓴다(%APPDATA% 의 진짜 파일은 건드리지 않는다). Google 호출 없음.
"""

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tts_usage  # noqa: E402
from messages import messages  # noqa: E402

UTC = timezone.utc


def utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class TestBillingMonth(unittest.TestCase):
    # 기대값 = Paseo billingMonth 와 같은 계산(node Intl en-CA, America/Los_Angeles)으로 2026-11-01 에 뽑은 값
    INTL_CASES = [
        ["2026-11-01T06:59:59Z", "2026-10"], ["2026-11-01T07:00:00Z", "2026-11"],
        ["2026-12-01T07:59:59Z", "2026-11"], ["2026-12-01T08:00:00Z", "2026-12"],
        ["2027-01-01T07:59:59Z", "2026-12"], ["2027-01-01T08:00:00Z", "2027-01"],
        ["2027-03-01T07:59:59Z", "2027-02"], ["2027-03-01T08:00:00Z", "2027-03"],
        ["2027-04-01T06:59:59Z", "2027-03"], ["2027-04-01T07:00:00Z", "2027-04"],
        ["2026-03-08T09:59:59Z", "2026-03"], ["2026-03-08T10:00:00Z", "2026-03"],
        ["2024-11-01T06:59:59Z", "2024-10"], ["2024-11-01T07:00:00Z", "2024-11"],
        ["2025-11-01T06:59:59Z", "2025-10"], ["2025-11-01T07:00:00Z", "2025-11"],
        ["2026-10-01T06:59:59Z", "2026-09"], ["2026-10-01T07:00:00Z", "2026-10"],
        ["2028-03-01T07:59:59Z", "2028-02"], ["2028-03-01T08:00:00Z", "2028-03"],
        ["2031-11-01T06:59:59Z", "2031-10"], ["2031-11-01T07:00:00Z", "2031-11"],
    ]

    def test_matches_intl(self):
        for when, month in self.INTL_CASES:
            self.assertEqual(tts_usage.billing_month(utc(when)), month, when)

    def test_naive_and_other_zones(self):
        self.assertEqual(tts_usage.billing_month(datetime(2026, 11, 1, 7, 0)), "2026-11")   # 시간대 없음 = UTC
        kst = timezone(__import__("datetime").timedelta(hours=9))
        self.assertEqual(tts_usage.billing_month(datetime(2026, 11, 1, 15, 59, tzinfo=kst)), "2026-10")
        self.assertEqual(tts_usage.billing_month(datetime(2026, 11, 1, 16, 0, tzinfo=kst)), "2026-11")

    def test_month_start(self):
        self.assertEqual(tts_usage.month_start_utc("2026-11"), utc("2026-11-01T07:00:00Z"))   # 그날 02:00 까지 서머타임
        self.assertEqual(tts_usage.month_start_utc("2026-12"), utc("2026-12-01T08:00:00Z"))
        self.assertEqual(tts_usage.month_start_utc("2027-03"), utc("2027-03-01T08:00:00Z"))
        self.assertEqual(tts_usage.month_start_utc("2027-04"), utc("2027-04-01T07:00:00Z"))
        for bad in ("2026-13", "2026-1", "x", None):
            self.assertIsNone(tts_usage.month_start_utc(bad))
        self.assertEqual(tts_usage.next_month("2026-12"), "2027-01")
        self.assertEqual(tts_usage.next_month("2026-11"), "2026-12")


class TestVoiceLabel(unittest.TestCase):
    def texts(self, lang):
        return messages["voice_price"][lang], messages["voice_usage"][lang]

    def test_kind_and_short_name(self):
        self.assertEqual(tts_usage.usage_kind("ko-KR-Chirp3-HD-Zephyr"), "chirp3hd")
        self.assertEqual(tts_usage.usage_kind("ko-KR-Wavenet-A"), "wavenet")
        self.assertEqual(tts_usage.usage_kind("ko-KR-Neural2-A"), "neural2")
        self.assertEqual(tts_usage.usage_kind("ko-KR-Standard-B"), "standard")
        self.assertEqual(tts_usage.usage_kind("이상한이름"), "unknown")
        self.assertEqual(tts_usage.short_voice_name("ko-KR-Chirp3-HD-Zephyr"), "Zephyr")
        self.assertEqual(tts_usage.short_voice_name("ko-KR-Wavenet-A"), "Wavenet-A")
        self.assertEqual(tts_usage.short_voice_name("ko-KR-Neural2-A"), "Neural2-A")

    def test_label_like_paseo(self):
        # Paseo: "Zephyr · Chirp 3 HD · 100만 자 30달러 (이번 달 Paseo 12,345자)" — 괄호 안 이름만 이 앱
        price, usage = self.texts("ko")
        self.assertEqual(tts_usage.voice_label("ko-KR-Chirp3-HD-Zephyr", 12345, price, usage),
                         "Zephyr · Chirp 3 HD · 100만 자 30달러 (이번 달 PC 앱 12,345자)")
        self.assertEqual(tts_usage.voice_label("ko-KR-Wavenet-A", 0, price, usage),
                         "Wavenet-A · WaveNet · 100만 자 4달러 (이번 달 PC 앱 0자)")
        self.assertEqual(tts_usage.voice_label("ko-KR-Wavenet-B", None, price, usage),
                         "Wavenet-B · WaveNet · 100만 자 4달러")
        self.assertEqual(tts_usage.voice_label("ko-KR-Neural2-A", 5, price, usage),
                         "Neural2-A · Neural2 (이번 달 PC 앱 5자)")       # 값을 모르는 종류는 값 칸 없음
        price, usage = self.texts("en")
        self.assertEqual(tts_usage.voice_label("ko-KR-Chirp3-HD-Kore", 1234567, price, usage),
                         "Kore · Chirp 3 HD · $30 per 1M chars (this month, PC app 1,234,567 chars)")

    def test_group_digits(self):
        self.assertEqual(tts_usage.group_digits(0), "0")
        self.assertEqual(tts_usage.group_digits(999), "999")
        self.assertEqual(tts_usage.group_digits(1000), "1,000")
        self.assertEqual(tts_usage.group_digits(12345.6), "12,346")


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, "sub", name)


class TestUsageCounter(TempDirCase):
    NOV = utc("2026-11-02T00:00:00Z")

    def read(self, name="tts-usage.json"):
        with open(self.path(name), encoding="utf-8") as f:
            return json.load(f)

    def test_counts_code_points_like_paseo(self):
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        self.assertTrue(c.count("chirp3hd", "가나 다\n😀", now=self.NOV))   # 공백·줄바꿈 포함, 이모지 1자 = 6
        self.assertTrue(c.count("chirp3hd", "abc", now=self.NOV))
        self.assertTrue(c.count("wavenet", "가", now=self.NOV))
        self.assertEqual(self.read(), {"v": 1, "months": {"2026-11": {"chirp3hd": 9, "wavenet": 1}}})
        self.assertEqual(c.month_counts("2026-11"), {"chirp3hd": 9, "wavenet": 1})
        self.assertEqual(c.month_counts("2026-10"), {})
        self.assertFalse(os.path.exists(self.path("tts-usage.json") + ".tmp"))

    def test_month_boundary_and_keep_13(self):
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        c.count("chirp3hd", "가", now=utc("2026-11-01T06:59:59Z"))
        c.count("chirp3hd", "나", now=utc("2026-11-01T07:00:00Z"))
        self.assertEqual(self.read()["months"], {"2026-10": {"chirp3hd": 1}, "2026-11": {"chirp3hd": 1}})
        for i in range(14):   # 2027-01 … 2028-02
            year, mon = 2027 + i // 12, i % 12 + 1
            c.count("wavenet", "x", now=datetime(year, mon, 15, tzinfo=UTC))
        months = sorted(self.read()["months"])
        self.assertEqual(len(months), 13)
        self.assertEqual(months[0], "2027-02")

    def test_broken_file_starts_over_and_empty_text_noop(self):
        os.makedirs(os.path.dirname(self.path("tts-usage.json")))
        with open(self.path("tts-usage.json"), "w", encoding="utf-8") as f:
            f.write("{깨짐")
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        self.assertTrue(c.count("chirp3hd", "", now=self.NOV))
        self.assertTrue(c.count("chirp3hd", "가나", now=self.NOV))
        self.assertEqual(self.read(), {"v": 1, "months": {"2026-11": {"chirp3hd": 2}}})

    def test_threads_do_not_lose_counts(self):
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        threads = [threading.Thread(target=lambda: [c.count("chirp3hd", "가나다", now=self.NOV) for _ in range(10)])
                   for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(c.month_counts("2026-11"), {"chirp3hd": 150})

    def test_write_failure_returns_false(self):
        logs = []
        blocker = os.path.join(self.dir, "file")
        with open(blocker, "w") as f:
            f.write("x")
        c = tts_usage.UsageCounter(os.path.join(blocker, "tts-usage.json"), log=logs.append)   # 파일 아래 폴더 = 못 씀
        self.assertFalse(c.count("chirp3hd", "가", now=self.NOV))
        self.assertTrue(logs and logs[0].startswith("[사용량]"))


class TestKeyMark(unittest.TestCase):
    # 기대값 = Paseo usageKeyMark 와 같은 계산(node crypto sha256 → hex 앞 12, trim 뒤 끝 4)으로 2026-11-12 에 뽑은 값. 가짜 키
    CASES = [("  AIzaFakeKeyForTest-1234  ", "c0b1947007b8", "1234"),
             ("AIzaOtherFakeKeyABCD", "8b9d16888b45", "ABCD"),
             ("가짜키한글끝", "fe6ff7fce466", "키한글끝")]

    def test_same_as_paseo(self):
        for key, kid, tail in self.CASES:
            self.assertEqual(tts_usage.key_mark(key), {"id": kid, "tail": tail}, key)

    def test_empty_or_not_text(self):
        for key in (None, "", "   ", 123):
            self.assertIsNone(tts_usage.key_mark(key))


class TestUsageCounterKeys(TempDirCase):
    """키별 칸(2026-11-12 Claude State Bar 요청 bf23afd1) — Paseo countUsage·adoptKeys 와 같게."""
    NOV = utc("2026-11-02T00:00:00Z")
    A = tts_usage.key_mark("  AIzaFakeKeyForTest-1234  ")
    B = tts_usage.key_mark("AIzaOtherFakeKeyABCD")

    def counter(self):
        return tts_usage.UsageCounter(self.path("tts-usage.json"))

    def read(self):
        with open(self.path("tts-usage.json"), encoding="utf-8") as f:
            return json.load(f)

    def write(self, data):
        os.makedirs(os.path.dirname(self.path("tts-usage.json")), exist_ok=True)
        with open(self.path("tts-usage.json"), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def test_counts_per_key_and_months_unchanged(self):
        c = self.counter()
        c.count("chirp3hd", "가나다", now=self.NOV, key=self.A)
        c.count("wavenet", "라", now=self.NOV, key=self.A)
        c.count("chirp3hd", "ab", now=self.NOV, key=self.B)
        self.assertEqual(self.read(), {
            "v": 1, "months": {"2026-11": {"chirp3hd": 5, "wavenet": 1}},
            "keys": {"c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": 3, "wavenet": 1}}},
                     "8b9d16888b45": {"tail": "ABCD", "months": {"2026-11": {"chirp3hd": 2}}}}})
        self.assertEqual(c.month_counts("2026-11"), {"chirp3hd": 5, "wavenet": 1})   # 키를 안 주면 종류별 합

    def test_month_counts_per_key(self):
        # 알약·사용량 창의 이 앱 몫 = 지금 키 칸만(2026-11-13 리규형님 버튼 "이 앱이 쓰는 키 몫만")
        c = self.counter()
        c.count("chirp3hd", "가나다", now=self.NOV, key=self.A)
        c.count("chirp3hd", "ab", now=self.NOV, key=self.B)
        self.assertEqual(c.month_counts("2026-11", key=self.A, now=self.NOV), {"chirp3hd": 3})
        self.assertEqual(c.month_counts("2026-11", key=self.B, now=self.NOV), {"chirp3hd": 2})
        self.assertEqual(c.month_counts("2026-10", key=self.A, now=self.NOV), {})
        other = tts_usage.key_mark("가짜키한글끝")
        self.assertEqual(c.month_counts("2026-11", key=other, now=self.NOV), {})       # 이번 달 안 쓴 키

    def test_month_counts_per_key_old_file(self):
        # 키 칸 없는 옛 기록 — 키 칸을 만들 때처럼 이번 달 몫만 지금 키 몫으로 본다. 파일은 그대로
        old = {"v": 1, "months": {"2026-10": {"chirp3hd": 7}, "2026-11": {"chirp3hd": 100}}}
        self.write(old)
        c = self.counter()
        self.assertEqual(c.month_counts("2026-11", key=self.A, now=self.NOV), {"chirp3hd": 100})
        self.assertEqual(c.month_counts("2026-10", key=self.A, now=self.NOV), {})       # 지난달은 옮기지 않는다
        self.assertEqual(self.read(), old)

    def test_old_file_moves_only_this_month_once(self):
        self.write({"v": 1, "months": {"2026-10": {"chirp3hd": 7}, "2026-11": {"chirp3hd": 100, "wavenet": 3}}})
        c = self.counter()
        c.count("chirp3hd", "가", now=self.NOV, key=self.A)
        c.count("chirp3hd", "나나", now=self.NOV, key=self.B)        # 키 칸이 이미 있다 — 다시 옮기지 않는다
        data = self.read()
        self.assertEqual(data["months"], {"2026-10": {"chirp3hd": 7}, "2026-11": {"chirp3hd": 103, "wavenet": 3}})
        self.assertEqual(data["keys"], {
            "c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": 101, "wavenet": 3}}},   # 지난달은 안 옮김
            "8b9d16888b45": {"tail": "ABCD", "months": {"2026-11": {"chirp3hd": 2}}}})

    def test_count_without_key_keeps_key_cells(self):
        c = self.counter()
        c.count("chirp3hd", "가", now=self.NOV)
        self.assertNotIn("keys", self.read())                        # 키를 모르면 옛 모양 그대로
        c.count("chirp3hd", "가", now=self.NOV, key=self.A)
        c.count("chirp3hd", "가", now=self.NOV)
        data = self.read()
        self.assertEqual(data["months"]["2026-11"], {"chirp3hd": 3})
        self.assertEqual(data["keys"]["c0b1947007b8"]["months"]["2026-11"], {"chirp3hd": 2})   # 옮긴 1 + 센 1

    def test_key_cells_keep_their_own_13_months(self):
        # Paseo countUsage 의 pruneMonths(e.months) 와 같게 — 키 칸마다 자기 달 중 최근 13개(전체 달력 기준이 아니다)
        c = self.counter()
        c.count("wavenet", "x", now=datetime(2026, 1, 15, tzinfo=UTC), key=self.B)
        for i in range(14):   # 2027-01 … 2028-02
            c.count("wavenet", "x", now=datetime(2027 + i // 12, i % 12 + 1, 15, tzinfo=UTC), key=self.A)
        data = self.read()
        self.assertEqual(min(data["months"]), "2027-02")             # 종류별 합은 13달
        self.assertEqual(len(data["keys"]["c0b1947007b8"]["months"]), 13)
        self.assertEqual(min(data["keys"]["c0b1947007b8"]["months"]), "2027-02")
        self.assertEqual(data["keys"]["8b9d16888b45"]["months"], {"2026-01": {"wavenet": 1}})

    def test_adopt_keys_when_app_makes_its_client(self):
        c = self.counter()
        self.assertFalse(c.adopt_keys(self.A, now=self.NOV))          # 기록이 없으면 만들지 않는다
        self.assertFalse(os.path.exists(self.path("tts-usage.json")))
        self.write({"v": 1, "months": {"2026-10": {"chirp3hd": 7}, "2026-11": {"chirp3hd": 100}}})
        self.assertFalse(c.adopt_keys(None, now=self.NOV))           # 키를 모르면 안 한다
        self.assertTrue(c.adopt_keys(self.A, now=self.NOV))
        self.assertEqual(self.read()["keys"], {"c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": 100}}}})
        self.assertFalse(c.adopt_keys(self.B, now=self.NOV))         # 키 칸이 이미 있다 — 키를 바꿔도 다시 옮기지 않는다
        self.write("{깨짐")
        self.assertFalse(c.adopt_keys(self.A, now=self.NOV))          # 깨진 기록은 건드리지 않는다
        with open(self.path("tts-usage.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "{깨짐")

    def test_broken_key_cells_are_rebuilt_from_this_month(self):
        self.write({"v": 1, "months": {"2026-11": {"chirp3hd": 50}}, "keys": "x"})
        self.counter().count("chirp3hd", "가", now=self.NOV, key=self.A)
        self.assertEqual(self.read()["keys"], {"c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": 51}}}})


class TestExtensionReports(TempDirCase):
    NOV = utc("2026-11-02T00:00:00Z")

    def reports(self):
        return tts_usage.ExtensionReports(self.path("tts-usage-extension.json"))

    def payload(self, source="abcdefgh", label="Aside", months=None):
        return {"v": 1, "source": source, "label": label,
                "months": months if months is not None else {"2026-11": {"chirp3hd": 10, "wavenet": 2}}}

    def test_accept_replaces_not_adds(self):
        r = self.reports()
        self.assertEqual(r.accept(self.payload(), now=self.NOV), (True, "abcdefgh"))
        self.assertEqual(r.accept(self.payload(months={"2026-11": {"chirp3hd": 15}}), now=self.NOV), (True, "abcdefgh"))
        rows = r.month_by_source("2026-11")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["counts"], {"chirp3hd": 15})       # 누적값을 받으므로 바꿔 넣는다
        self.assertEqual(rows[0]["label"], "Aside")
        self.assertEqual(rows[0]["updatedAt"], "2026-11-02T00:00:00Z")

    def test_sources_summed_separately_and_sorted(self):
        r = self.reports()
        r.accept(self.payload("zzzzzzzz", "Whale"), now=self.NOV)
        r.accept(self.payload("abcdefgh", "Aside"), now=self.NOV)
        r.accept(self.payload("11111111", "", {"2026-10": {"chirp3hd": 3}}), now=self.NOV)
        self.assertEqual([x["label"] for x in r.month_by_source("2026-11")], ["Aside", "Whale"])
        self.assertEqual([x["source"] for x in r.month_by_source("2026-10")], ["11111111"])

    def test_rejects_bad_payloads(self):
        r = self.reports()
        bad = [
            None, [], {"v": 2, "source": "abcdefgh", "months": {}},
            self.payload(source="short"), self.payload(source="has space!"), self.payload(source=123),
            self.payload(months={"2026-11": {"chirp3hd": -1}}),
            self.payload(months={"2026-11": {"chirp3hd": True}}),
            self.payload(months={"2026-11": {"chirp3hd": "10"}}),
            self.payload(months={"2026-11": {"chirp3hd": 10 ** 11}}),
            self.payload(months={"2026-11": {"Chirp3HD": 1}}),
            self.payload(months={"26-11": {"chirp3hd": 1}}),
            self.payload(months={"2026-11": [1]}),
            self.payload(months="x"),
        ]
        for p in bad:
            ok, _why = r.accept(p, now=self.NOV)
            self.assertFalse(ok, p)
        self.assertEqual(r.month_by_source("2026-11"), [])

    def test_label_cleaned_and_sources_capped(self):
        r = self.reports()
        r.accept(self.payload(label="A\x00side\n" + "x" * 50), now=self.NOV)
        self.assertEqual(r.month_by_source("2026-11")[0]["label"], "Aside" + "x" * 27)
        for i in range(tts_usage.EXTENSION_MAX_SOURCES + 3):
            r.accept(self.payload(source=f"src{i:05d}"), now=datetime(2026, 11, 3, 0, 0, i, tzinfo=UTC))
        rows = r.month_by_source("2026-11")
        self.assertEqual(len(rows), tts_usage.EXTENSION_MAX_SOURCES)
        self.assertNotIn("abcdefgh", [x["source"] for x in rows])    # 가장 오래 소식 없는 것부터 버림

    def test_keeps_only_13_months(self):
        r = self.reports()
        months = {f"{2025 + i // 12}-{i % 12 + 1:02d}": {"chirp3hd": i} for i in range(15)}
        r.accept(self.payload(months=months), now=self.NOV)
        with open(self.path("tts-usage-extension.json"), encoding="utf-8") as f:
            saved = json.load(f)["sources"]["abcdefgh"]["months"]
        self.assertEqual(len(saved), 13)
        self.assertNotIn("2025-01", saved)

    def saved_sources(self):
        with open(self.path("tts-usage-extension.json"), encoding="utf-8") as f:
            return json.load(f)["sources"]

    KEYS = {"c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": 10, "wavenet": 2}}}}

    def test_keeps_keys_from_extension(self):
        # 2026-11-12 Claude State Bar 요청 bf23afd1 — 확장이 keys 를 보내면 sources[source].keys 에 그대로
        r = self.reports()
        p = self.payload()
        p["keys"] = self.KEYS
        self.assertEqual(r.accept(p, now=self.NOV), (True, "abcdefgh"))
        r.accept(self.payload("zzzzzzzz", "Whale"), now=self.NOV)    # 다른 설치를 받아도 앞 설치의 keys 는 남는다
        sources = self.saved_sources()
        self.assertEqual(sources["abcdefgh"]["keys"], self.KEYS)
        self.assertNotIn("keys", sources["zzzzzzzz"])                # 안 보낸 설치는 칸이 없다(Paseo 는 PC 키로 본다)
        p2 = self.payload()
        p2["keys"] = None                                           # null = 안 보낸 것
        self.assertEqual(r.accept(p2, now=self.NOV), (True, "abcdefgh"))
        self.assertNotIn("keys", self.saved_sources()["abcdefgh"])   # 받을 때마다 통째로 바꾼다
        self.assertEqual(r.month_by_source("2026-11")[0]["counts"], {"chirp3hd": 10, "wavenet": 2})

    def test_rejects_bad_keys_whole(self):
        r = self.reports()
        bad = [
            "x", [],
            {"C0B1947007B8": {"tail": "1234", "months": {}}},                     # 대문자
            {"c0b1947007b": {"tail": "1234", "months": {}}},                      # 11글자
            {"c0b1947007b8": {"tail": "12345", "months": {}}},                    # 끝 4글자보다 김
            {"c0b1947007b8": {"tail": 1234, "months": {}}},
            {"c0b1947007b8": {"tail": "1234", "months": {"2026-11": {"chirp3hd": -1}}}},
            {"c0b1947007b8": {"tail": "1234", "months": "x"}},
            {"c0b1947007b8": []},
        ]
        for keys in bad:
            p = self.payload()
            p["keys"] = keys
            self.assertEqual(r.accept(p, now=self.NOV), (False, "keys"), keys)
        self.assertEqual(r.month_by_source("2026-11"), [])


class TestPaseoUsage(TempDirCase):
    def write(self, data):
        os.makedirs(os.path.dirname(self.path("tts-usage-all.json")), exist_ok=True)
        with open(self.path("tts-usage-all.json"), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def read(self, month="2026-11"):
        return tts_usage.read_paseo_usage(month, self.path("tts-usage-all.json"))

    def test_states(self):
        self.assertEqual(self.read(), {"state": "missing"})
        self.write("{깨짐")
        self.assertEqual(self.read()["state"], "broken")
        self.write({"v": 1, "month": "2026-11", "total": {"chirp3hd": "x"}})
        self.assertEqual(self.read()["state"], "broken")
        self.write({"v": 1, "updatedAt": "2026-10-31T23:55:00.000Z", "month": "2026-10", "total": {"chirp3hd": 5}})
        self.assertEqual(self.read(), {"state": "other_month", "month": "2026-10", "updatedAt": "2026-10-31T23:55:00.000Z"})

    def test_ok_shape_from_paseo(self):
        # Paseo tts.ts exportUsageAll 이 쓰는 모양 그대로(openai 칸·stale 포함)
        self.write({"v": 1, "updatedAt": "2026-11-01T07:30:00.000Z", "month": "2026-11",
                    "sources": {"PC": {"chirp3hd": 100, "wavenet": 0, "openai": 7},
                                "DBServer-Gabia": {"chirp3hd": 20, "wavenet": 3, "openai": 0}},
                    "total": {"chirp3hd": 120, "wavenet": 3, "openai": 7}, "stale": ["Calladmin-Gabia"]})
        got = self.read()
        self.assertEqual(got["state"], "ok")
        self.assertEqual(got["total"], {"chirp3hd": 120, "wavenet": 3, "openai": 7})
        self.assertEqual(sorted(got["sources"]), ["DBServer-Gabia", "PC"])
        self.assertEqual(got["stale"], ["Calladmin-Gabia"])
        self.assertEqual(got["updatedAt"], "2026-11-01T07:30:00.000Z")
        self.assertNotIn("keys", got)                                  # 키별 칸이 없는 판

    # 2026-11-12 Paseo 가 키별로 센 뒤의 모양(2026-11-13 실제 파일과 같은 칸·숫자, 키 표식과 장비 이름은 가짜)
    KEYED = {"v": 1, "updatedAt": "2026-11-12T17:50:09.587Z", "month": "2026-11",
             "sources": {"PC": {"chirp3hd": 407_994}, "Calladmin-Gabia": {"chirp3hd": 500_538}},
             "total": {"chirp3hd": 976_557}, "stale": [],
             "extra": {"PC 읽기 앱": {"chirp3hd": 15_263}, "크롬 확장": {"chirp3hd": 10_559}},
             "grand": {"chirp3hd": 1_002_379},
             "keys": {"c0b1947007b8": {"tail": "1234", "counts": {"chirp3hd": 917_476}, "paseo": {"chirp3hd": 902_213},
                                       "sources": {"PC": {"chirp3hd": 401_675}, "Calladmin-Gabia": {"chirp3hd": 500_538},
                                                   "PC 읽기 앱": {"chirp3hd": 15_263}}},
                      "8b9d16888b45": {"tail": "ABCD", "counts": {"chirp3hd": 142_968}, "paseo": {"chirp3hd": 132_409},
                                       "sources": {"PC": {"chirp3hd": 6_319}, "DBServer-Gabia 대표님": {"chirp3hd": 126_090},
                                                   "크롬 확장": {"chirp3hd": 10_559}}}},
             "keySources": {}}

    def test_keys_from_paseo(self):
        # 키별 기준(2026-11-13 리규형님 버튼) — Paseo 몫·확장 몫(Paseo 가 나눈 대로)·장비별을 키마다
        self.write(self.KEYED)
        keys = self.read()["keys"]
        self.assertEqual(keys["c0b1947007b8"], {
            "tail": "1234", "paseo": {"chirp3hd": 902_213}, "extension": {},
            "hosts": {"PC": {"chirp3hd": 401_675}, "Calladmin-Gabia": {"chirp3hd": 500_538}}})   # 이 앱 몫은 장비가 아니다
        self.assertEqual(keys["8b9d16888b45"]["extension"], {"chirp3hd": 10_559})
        self.assertEqual(sorted(keys["8b9d16888b45"]["hosts"]), ["DBServer-Gabia 대표님", "PC"])

    def test_keys_wrong_shape_left_out(self):
        # 키 칸 하나라도 틀리면 키별 칸 전체를 안 쓴다(키 구분 없는 숫자로 메우지 않음 — 합계는 그대로 ok)
        bad = json.loads(json.dumps(self.KEYED))
        bad["keys"]["8b9d16888b45"]["paseo"] = {"chirp3hd": "x"}
        self.write(bad)
        got = self.read()
        self.assertEqual(got["state"], "ok")
        self.assertNotIn("keys", got)
        bad = json.loads(json.dumps(self.KEYED))
        bad["keys"]["NOT-A-KEY-ID"] = bad["keys"].pop("8b9d16888b45")
        self.write(bad)
        self.assertNotIn("keys", self.read())


class TestSummarize(unittest.TestCase):
    def test_sums_three_places(self):
        paseo = {"state": "ok", "total": {"chirp3hd": 900_000, "wavenet": 10, "openai": 50, "openaiSec": 754}}
        ext = [{"counts": {"chirp3hd": 50_000}}, {"counts": {"chirp3hd": 100_000, "wavenet": 5}}]
        s = tts_usage.summarize({"chirp3hd": 60_000, "wavenet": 1}, paseo, ext, "2026-11")
        chirp, wave, oa = s["kinds"]
        # 12-02 오후(요청 186ff84b): 노을은 과금 초 줄(openaiSec)로 — 옛 글자 칸 openai 는 숨긴다. Google 무료분 계산엔 섞이지 않는다
        self.assertEqual([k["kind"] for k in s["kinds"]], ["chirp3hd", "wavenet", "openaiSec"])
        self.assertEqual((chirp["paseo"], chirp["app"], chirp["extension"], chirp["total"]), (900_000, 60_000, 150_000, 1_110_000))
        self.assertEqual((chirp["free"], chirp["left"], chirp["over"]), (1_000_000, 0, 110_000))
        self.assertAlmostEqual(chirp["cost"], 3.3)      # 11만 자 × 30달러 / 100만
        self.assertEqual((wave["total"], wave["left"], wave["over"], wave["cost"]), (16, 3_999_984, 0, 0))
        # 이름표 = Paseo USAGE_KIND_NAME "gpt-live-1.2"(12-04 요청 ebc1abe9 부터 Paseo 이름표 — 그 전엔 "OpenAI", 12-19 1.1 → 1.2 요청 aec9e44d)
        self.assertEqual((oa["name"], oa["paseo"], oa["total"], oa["free"], oa["left"], oa["over"]),
                         ("gpt-live-1.2", 754, 754, None, None, None))
        self.assertAlmostEqual(oa["cost"], 754 / 60 * 0.05)    # 분당 0.05달러

    def test_openai_key_basis_always_shows_openai(self):
        # 12-02 OpenAI 목소리를 고르면 OpenAI 키 칸 기준 — 늘 OpenAI 과금 초 줄(오후 요청 186ff84b), Google 종류는 값이 있을
        # 때만, 옛 글자 칸 openai 는 숨김. 알약 = "gpt-live-1.2 12분 34초 · 약 $0.63"(Paseo usagePillText 글 그대로 — OpenAI 키가
        # 없어 크레딧을 못 셀 때. 12-04 이름표를 Paseo 와 같게, 요청 ebc1abe9)
        paseo = {"state": "ok", "total": {}, "keys": {"d815a191c4d0": {
            "tail": "abcd", "paseo": {"chirp3hd": 0, "wavenet": 0, "openai": 817, "openaiSec": 600},
            "extension": {"openai": 20, "openaiSec": 33.5}, "hosts": {"PC": {"openaiSec": 125}}}}}
        s = tts_usage.summarize({"openai": 4432, "openaiSec": 120.5}, paseo, [], "2026-12", key_id="d815a191c4d0",
                                shown=tts_usage.OPENAI_SHOWN_KINDS)
        self.assertEqual([k["kind"] for k in s["kinds"]], ["openaiSec"])
        row = tts_usage.pill_row(s, "openaiSec")
        self.assertEqual((row["paseo"], row["app"], row["extension"], row["total"]), (600, 120.5, 33.5, 754))
        texts = {"under": "{} {} / {}자", "over": "{} {}자 · {}자 넘음 · 약 {}달러", "plain": "{} {}자",
                 "no_paseo": " · Paseo 빠짐", "time": "{} {} · 약 {}"}
        self.assertEqual(tts_usage.pill_text(row, s["paseo_known"], texts), ("gpt-live-1.2 12분 34초 · 약 $0.63", False))
        self.assertEqual(tts_usage.pill_text(row, False, dict(texts, time="{} {} · about {}"), language="en"),
                         ("gpt-live-1.2 12m 34s · about $0.63 · Paseo 빠짐", False))
        # 이번 달 아무도 안 썼어도 OpenAI 줄은 0 으로 보인다
        empty = tts_usage.summarize({}, {"state": "missing"}, [], "2026-12", key_id="d815a191c4d0",
                                    shown=tts_usage.OPENAI_SHOWN_KINDS)
        self.assertEqual([(k["kind"], k["total"]) for k in empty["kinds"]], [("openaiSec", 0)])
        self.assertEqual(tts_usage.pill_text(tts_usage.pill_row(empty, "openaiSec"), True, texts),
                         ("gpt-live-1.2 0초 · 약 $0.00", False))

    def test_paseo_unknown_left_out(self):
        s = tts_usage.summarize({"chirp3hd": 5}, {"state": "missing"}, [], "2026-11")
        chirp = s["kinds"][0]
        self.assertIsNone(chirp["paseo"])
        self.assertEqual((chirp["total"], chirp["left"]), (5, 999_995))

    def test_other_kinds_only_when_used(self):
        s = tts_usage.summarize({"neural2": 3, "standard": 0}, {"state": "missing"}, [], "2026-11")
        self.assertEqual([k["kind"] for k in s["kinds"]], ["chirp3hd", "wavenet", "neural2"])
        n2 = s["kinds"][2]
        self.assertEqual((n2["free"], n2["left"], n2["over"], n2["cost"]), (None, None, None, None))

    # 키 기준(2026-11-13 리규형님 버튼 "이 앱이 쓰는 키 몫만") — read_paseo_usage 가 돌려주는 keys 모양
    PASEO_KEYED = {"state": "ok", "total": {"chirp3hd": 976_557}, "sources": {}, "stale": [], "updatedAt": "",
                   "keys": {"aaaaaaaaaaaa": {"tail": "1234", "paseo": {"chirp3hd": 902_213}, "extension": {}, "hosts": {}},
                            "bbbbbbbbbbbb": {"tail": "ABCD", "paseo": {"chirp3hd": 132_409},
                                             "extension": {"chirp3hd": 10_559}, "hosts": {}}}}
    EXT_ALL = [{"counts": {"chirp3hd": 10_559}}]   # 확장 설치별 값(키 구분 없음) — 키 기준에서는 쓰지 않는다

    def test_key_basis(self):
        s = tts_usage.summarize({"chirp3hd": 15_263}, self.PASEO_KEYED, self.EXT_ALL, "2026-11", key_id="aaaaaaaaaaaa")
        chirp = s["kinds"][0]
        self.assertEqual((s["key_id"], s["paseo_known"]), ("aaaaaaaaaaaa", True))
        self.assertEqual((chirp["paseo"], chirp["app"], chirp["extension"], chirp["total"]), (902_213, 15_263, 0, 917_476))
        self.assertEqual((chirp["left"], chirp["over"]), (82_524, 0))
        s = tts_usage.summarize({}, self.PASEO_KEYED, self.EXT_ALL, "2026-11", key_id="bbbbbbbbbbbb")
        chirp = s["kinds"][0]
        self.assertEqual((chirp["paseo"], chirp["app"], chirp["extension"], chirp["total"]), (132_409, 0, 10_559, 142_968))

    def test_key_basis_key_not_in_paseo(self):
        # 키별 칸은 있는데 이 키가 없다 = 이번 달 Paseo·확장이 이 키를 안 씀 → 0(모름이 아님)
        s = tts_usage.summarize({"chirp3hd": 7}, self.PASEO_KEYED, self.EXT_ALL, "2026-11", key_id="cccccccccccc")
        chirp = s["kinds"][0]
        self.assertTrue(s["paseo_known"])
        self.assertEqual((chirp["paseo"], chirp["extension"], chirp["total"]), (0, 0, 7))

    def test_key_basis_without_paseo_keys(self):
        # Paseo 파일에 키별 칸이 없거나(옛 판·틀린 모양) 파일이 없으면 Paseo·확장 몫 모름 — 키 구분 없는 total 로 메우지 않는다
        no_keys = {k: v for k, v in self.PASEO_KEYED.items() if k != "keys"}
        for paseo in (no_keys, {"state": "missing"}, {"state": "other_month", "month": "2026-10", "updatedAt": ""}):
            s = tts_usage.summarize({"chirp3hd": 15_263}, paseo, self.EXT_ALL, "2026-11", key_id="aaaaaaaaaaaa")
            chirp = s["kinds"][0]
            self.assertFalse(s["paseo_known"])
            self.assertEqual((chirp["paseo"], chirp["extension"], chirp["total"]), (None, None, 15_263))

    def test_no_key_keeps_old_sum(self):
        # 이 앱에 키가 없으면 예전처럼 키 구분 없는 합계
        s = tts_usage.summarize({"chirp3hd": 15_263}, self.PASEO_KEYED, self.EXT_ALL, "2026-11")
        self.assertEqual((s["key_id"], s["paseo_known"]), (None, True))
        self.assertEqual(s["kinds"][0]["total"], 976_557 + 15_263 + 10_559)


class TestBilledSeconds(TempDirCase):
    """노을 과금 초(12-02 Claude State Bar 사전 승인 요청 186ff84b) — 칸 이름 openaiSec, 시간·금액 글은 Paseo 와 같게."""
    DEC = utc("2026-12-02T05:00:00Z")
    KEY = tts_usage.key_mark("sk-fake-openai-key-9999")

    def test_duration_and_cost_match_paseo(self):
        # 기대값 = Paseo shared/presentation/speech.ts liveDurationText·liveCostText 를 node 로 계산한 값(12-02)
        cost = {0: "$0.00", 6: "$0.01", 15: "$0.01", 18: "$0.01", 30: "$0.03", 754: "$0.63", 1206: "$1.01", 3725.4: "$3.10"}
        for sec, want in cost.items():
            self.assertEqual(tts_usage.live_cost_text(sec), want, sec)
        dur = {0: ("0초", "0s"), 12.5: ("13초", "13s"), 13.4: ("13초", "13s"), 59.5: ("1분 0초", "1m 0s"),
               754: ("12분 34초", "12m 34s"), 3600: ("1시간 0분", "1h 0m"), 3725.4: ("1시간 2분", "1h 2m")}
        for sec, (ko, en) in dur.items():
            self.assertEqual(tts_usage.live_duration_text(sec), ko, sec)
            self.assertEqual(tts_usage.live_duration_text(sec, "en"), en, sec)

    def test_counter_adds_seconds_keeps_fraction_and_skips_zero(self):
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        self.assertTrue(c.count("openaiSec", 1.5, now=self.DEC, key=self.KEY))
        self.assertTrue(c.count("openaiSec", 2.25, now=self.DEC, key=self.KEY))
        for zero in (0, -3, 0.0, float("nan"), True):
            c.count("openaiSec", zero, now=self.DEC, key=self.KEY)     # 0·음수·숫자 아님은 적지 않는다
        c.count("openai", "글자 세기와 섞이지 않는다", now=self.DEC, key=self.KEY)
        self.assertEqual(c.month_counts("2026-12")["openaiSec"], 3.75)
        self.assertEqual(c.month_counts("2026-12", key=self.KEY)["openaiSec"], 3.75)
        self.assertEqual(c.month_counts("2026-12", key=self.KEY)["openai"], 14)
        # 다시 읽어도 기록이 깨지지 않는다(소문자만 받던 때는 openaiSec 칸 하나로 기록 전체를 버렸다)
        c.count("chirp3hd", "가나다", now=self.DEC, key=self.KEY)
        self.assertEqual(c.month_counts("2026-12", key=self.KEY), {"openaiSec": 3.75, "openai": 14, "chirp3hd": 3})

    def test_kind_names_allow_only_openaisec_beyond_lowercase(self):
        self.assertEqual(tts_usage._clean_counts({"openaiSec": 12.345, "chirp3hd": 3}), {"openaiSec": 12.345, "chirp3hd": 3})
        for bad in ("OpenaiSec", "Chirp3HD", "openaisecX!"):
            self.assertIsNone(tts_usage._clean_counts({bad: 1}), bad)

    def test_paseo_file_with_seconds_still_readable(self):
        # Paseo 가 keys[id] 의 counts·paseo·sources 에 openaiSec 칸을 넣어도 키별 칸을 계속 읽는다("Paseo 빠짐"이 되지 않게)
        data = {"v": 1, "month": "2026-12", "updatedAt": "2026-12-02T05:00:00Z",
                "total": {"chirp3hd": 1, "wavenet": 0, "openai": 9, "openaiSec": 40.5},
                "keys": {"d815a191c4d0": {"tail": "abcd",
                                           "counts": {"chirp3hd": 0, "wavenet": 0, "openai": 9, "openaiSec": 90.5},
                                           "paseo": {"chirp3hd": 0, "wavenet": 0, "openai": 9, "openaiSec": 40.5},
                                           "sources": {"PC": {"openaiSec": 40.5}, "PC 읽기 앱": {"openaiSec": 30},
                                                       "크롬 확장": {"openaiSec": 20}}}}}
        os.makedirs(os.path.dirname(self.path("tts-usage-all.json")), exist_ok=True)
        with open(self.path("tts-usage-all.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        got = tts_usage.read_paseo_usage("2026-12", path=self.path("tts-usage-all.json"))
        self.assertEqual(got["state"], "ok")
        self.assertIn("keys", got)
        entry = got["keys"]["d815a191c4d0"]
        self.assertEqual((entry["paseo"]["openaiSec"], entry["extension"]["openaiSec"], entry["hosts"]),
                         (40.5, 20, {"PC": {"openaiSec": 40.5}}))

    def test_relay_seconds_go_to_extension_file_as_own_source(self):
        # 확장 대신 연 세션의 초 → 확장 기록 파일의 이 앱 칸(Paseo 가 그 파일 출처 전부를 "크롬 확장" 몫으로 모은다)
        r = tts_usage.ExtensionReports(self.path("tts-usage-extension.json"))
        self.assertTrue(r.add_relay_seconds(12.5, self.KEY, now=self.DEC))
        self.assertTrue(r.add_relay_seconds(7.5, self.KEY, now=self.DEC))
        for bad in (0, -1, True, "3", None):
            self.assertFalse(r.add_relay_seconds(bad, self.KEY, now=self.DEC))
        # 확장 보고는 그대로 받고, 이 앱 칸은 지우지 않는다. 확장이 이 앱 칸 이름으로 보내면 거절
        ok, _ = r.accept({"v": 1, "source": "abcdefgh", "label": "Aside", "months": {"2026-12": {"chirp3hd": 5}}}, now=self.DEC)
        self.assertTrue(ok)
        ok, why = r.accept({"v": 1, "source": tts_usage.RELAY_SOURCE, "months": {"2026-12": {"chirp3hd": 1}}}, now=self.DEC)
        self.assertEqual((ok, why), (False, "source"))
        with open(self.path("tts-usage-extension.json"), encoding="utf-8") as f:
            saved = json.load(f)["sources"][tts_usage.RELAY_SOURCE]
        self.assertEqual(saved["months"], {"2026-12": {"openaiSec": 20}})
        # 12-03 요청 fc27a821 — 크레딧 주기 칸에도(12-02 14:00 한국 = 주기 2026-11-17 — 12-04 경계 17일 17시, 요청 3129c989)
        self.assertEqual(saved["keys"], {self.KEY["id"]: {"tail": self.KEY["tail"], "months": {"2026-12": {"openaiSec": 20}},
                                                          "cycles": {"2026-11-17": {"openaiSec": 20}}}})
        self.assertEqual(saved["label"], tts_usage.RELAY_LABEL)
        rows = {row["source"]: row["counts"] for row in r.month_by_source("2026-12")}
        self.assertEqual(rows, {"abcdefgh": {"chirp3hd": 5}, tts_usage.RELAY_SOURCE: {"openaiSec": 20}})


class TestPillText(unittest.TestCase):
    def texts(self, lang="ko"):
        return {k: messages["pill_" + k][lang] for k in ("under", "over", "plain", "no_paseo")}

    def test_under_over_plain(self):
        paseo = {"state": "ok", "total": {"chirp3hd": 18_000}}
        s = tts_usage.summarize({"chirp3hd": 944}, paseo, [], "2026-11")
        row = tts_usage.pill_row(s, "chirp3hd")
        self.assertEqual(tts_usage.pill_text(row, True, self.texts()), ("Chirp 3 HD 18,944 / 1,000,000자", False))
        s = tts_usage.summarize({"chirp3hd": 1_110_000}, {"state": "missing"}, [], "2026-11")
        self.assertEqual(tts_usage.pill_text(tts_usage.pill_row(s, "chirp3hd"), False, self.texts()),
                         ("Chirp 3 HD 1,110,000자 · 110,000자 넘음 · 약 3.30달러 · Paseo 빠짐", True))
        self.assertEqual(tts_usage.pill_text(tts_usage.pill_row(s, "wavenet"), True, self.texts("en")),
                         ("WaveNet 0 / 4,000,000 chars", False))
        # 무료분을 모르는 종류(목록 밖 저장값 Neural2)는 글자만
        row = tts_usage.pill_row(tts_usage.summarize({}, {"state": "missing"}, [], "2026-11"), "neural2")
        self.assertEqual(tts_usage.pill_text(row, True, self.texts()), ("neural2 0자", False))

    def test_key_basis_pill(self):
        # 2026-11-13 리규형님 스크린샷: 키 두 개 합계 "1,002,379자 · 2,379자 넘음" → 이 앱 키 몫만
        paseo = TestSummarize.PASEO_KEYED
        s = tts_usage.summarize({"chirp3hd": 15_263}, paseo, TestSummarize.EXT_ALL, "2026-11", key_id="aaaaaaaaaaaa")
        self.assertEqual(tts_usage.pill_text(tts_usage.pill_row(s, "chirp3hd"), s["paseo_known"], self.texts()),
                         ("Chirp 3 HD 917,476 / 1,000,000자", False))
        no_keys = {k: v for k, v in paseo.items() if k != "keys"}
        s = tts_usage.summarize({"chirp3hd": 15_263}, no_keys, [], "2026-11", key_id="aaaaaaaaaaaa")
        self.assertEqual(tts_usage.pill_text(tts_usage.pill_row(s, "chirp3hd"), s["paseo_known"], self.texts()),
                         ("Chirp 3 HD 15,263 / 1,000,000자 · Paseo 빠짐", False))


class TestCreditCycle(TempDirCase):
    """OpenAI 크레딧 주기(12-03 Claude State Bar 사전 승인 요청 fc27a821 — Paseo speech.ts creditCycle·creditOf·creditPillText,
    tts.ts countUsage cycles·keyedCycleSec 와 같게)."""
    KID = "d815a191c4d0"                       # 출발점 key id(Paseo CREDIT_ANCHOR.keyId)
    NOW = utc("2026-12-03T04:28:00Z")          # 12-03 13:28 한국 — 출발점 주기 2026-11-17, 결제 달 2026-12
    NEXT = utc("2026-12-20T03:00:00Z")         # 12-20 12:00 한국 — 다음 주기 2026-12-17
    KEY = tts_usage.key_mark("sk-fake-openai-key-9999")

    def no_paseo(self):
        return messages["pill_no_paseo"]["ko"]

    def test_cycle_boundaries(self):
        # 경계는 한국 17일 17시 = UTC 17일 08:00 = 태평양 표준시 17일 0시(12-04 요청 3129c989 — 12-03 엔 한국 18일 0시).
        # 기대값은 Paseo shared/presentation/speech.ts 를 node 로 실제 불러 26,568 시각(2025~2027 매시간 + 달마다 새·옛 경계
        # ±1ms·±1초)에서 주기 이름·시작·초기화·화면 날짜 범위(creditRange)까지 맞춰 본 값(12-04, 다름 0)
        cases = [("2026-12-17T07:59:59Z", "2026-11-17", "2026-11-17T08:00:00Z", "2026-12-17T08:00:00Z"),
                 ("2026-12-17T08:00:00Z", "2026-12-17", "2026-12-17T08:00:00Z", "2027-01-17T08:00:00Z"),
                 ("2026-12-17T10:00:00Z", "2026-12-17", "2026-12-17T08:00:00Z", "2027-01-17T08:00:00Z"),  # 한국 17일 19시(옛 규칙이면 지난 주기)
                 ("2027-01-05T00:00:00Z", "2026-12-17", "2026-12-17T08:00:00Z", "2027-01-17T08:00:00Z"),
                 ("2026-01-17T07:59:59Z", "2025-12-17", "2025-12-17T08:00:00Z", "2026-01-17T08:00:00Z"),
                 ("2026-12-03T03:52:00Z", "2026-11-17", "2026-11-17T08:00:00Z", "2026-12-17T08:00:00Z")]
        for when, key, start, reset in cases:
            c = tts_usage.credit_cycle(utc(when))
            self.assertEqual((c["key"], c["start"], c["reset_at"]), (key, utc(start), utc(reset)), when)
        self.assertEqual((tts_usage.CREDIT_RESET_DAY, tts_usage.CREDIT_RESET_HOUR_KST), (17, 17))
        self.assertEqual(tts_usage.CREDIT_ANCHOR, {"cycle": "2026-11-17", "key_id": self.KID, "month": "2026-12",
                                                   "sec": 7342, "usd": 16.83})     # 출발값 그대로
        # 사용량 창 "OpenAI 크레딧 11월 17일 ~ 12월 17일" — 마지막 날 = 초기화 1ms 전의 한국 날짜(Paseo creditRange)
        first, last = tts_usage.credit_days(tts_usage.credit_of(self.KID, "2026-12", 7342, 0, now=self.NOW))
        self.assertEqual((first.isoformat(), last.isoformat()), ("2026-11-17", "2026-12-17"))
        # 초기화 줄 = Paseo resetLines "초기화 12월 17일 (목) 오후 5:00"(12-04 요청 ebc1abe9 — test_credit_lines_match_paseo_tooltip)
        self.assertEqual(messages["usage_credit_reset"]["ko"], "초기화 {} {}")

    def test_credit_of_anchor_and_after(self):
        c = tts_usage.credit_of(self.KID, "2026-12", 7342, 999, now=self.NOW)       # 출발점 순간 = 대시보드 값 그대로
        self.assertEqual((tts_usage.credit_text(c), c["base"], c["sec"], c["anchored"]), ("$16.83 / $100", 16.83, 0, True))
        c = tts_usage.credit_of(self.KID, "2026-12", 7342 + 1200, 0, now=self.NOW)  # 그 뒤 20분 = 1달러
        self.assertEqual((tts_usage.credit_text(c), c["sec"]), ("$17.83 / $100", 1200))
        self.assertEqual(tts_usage.credit_text(tts_usage.credit_of(self.KID, "2026-12", 5000, 0, now=self.NOW)),
                         "$16.83 / $100")                                             # 출발점보다 작아도 빼지 않는다
        self.assertEqual(tts_usage.credit_text(tts_usage.credit_of(self.KID, "2026-12", float("nan"), 0, now=self.NOW)),
                         "$16.83 / $100")
        # 다른 key · 다른 결제 달 · 다음 주기는 출발점이 아니다 — 주기 칸 초만
        for key_id, month, now in (("aaaaaaaaaaaa", "2026-12", self.NOW), (self.KID, "2027-01", self.NOW),
                                   (self.KID, "2026-12", self.NEXT)):
            c = tts_usage.credit_of(key_id, month, 9999, 600, now=now)
            self.assertEqual((tts_usage.credit_text(c), c["base"], c["anchored"]), ("$0.50 / $100", 0, False), (key_id, month))
        self.assertEqual(tts_usage.credit_of(self.KID, "2026-12", 0, 0, now=self.NEXT)["cycle"], "2026-12-17")

    def test_pill_text_and_red_over_limit(self):
        c = tts_usage.credit_of(self.KID, "2026-12", 7342, 0, now=self.NOW)
        self.assertEqual(tts_usage.credit_pill_text(c, True, self.no_paseo()), ("gpt-live-1.2 $16.83 / $100", False))
        self.assertEqual(tts_usage.credit_pill_text(c, False, self.no_paseo()),
                         ("gpt-live-1.2 $16.83 / $100 · Paseo 빠짐", False))
        under = tts_usage.credit_of(self.KID, "2026-12", 0, 119_940, now=self.NEXT)     # 99.95달러
        over = tts_usage.credit_of(self.KID, "2026-12", 0, 120_060, now=self.NEXT)      # 100.05달러 → 빨강
        self.assertEqual(tts_usage.credit_pill_text(under, True, self.no_paseo()), ("gpt-live-1.2 $99.95 / $100", False))
        self.assertEqual(tts_usage.credit_pill_text(over, True, self.no_paseo()), ("gpt-live-1.2 $100.05 / $100", True))

    @staticmethod
    def credit_texts(lang="ko"):
        keys = ("title", "title_over", "key", "cycle", "detail_anchor", "detail", "all", "self", "when", "reset",
                "left", "left_dh", "left_hm", "left_m")
        texts = {k: messages["usage_credit_" + k][lang] for k in keys}
        texts["no_paseo"] = messages["pill_no_paseo"][lang]
        return texts

    def test_credit_lines_match_paseo_tooltip(self):
        # 12-04 요청 ebc1abe9 — Paseo client/speechUsageButton.tsx presentation()(노을 크레딧)·creditRange()·resetLines() 글 그대로.
        # 알약 글은 이 앱 창에선 둘째 줄(Paseo 는 단추 글). 출처별 줄은 이 창 아래 표가 보여 줘서 뺀다
        c = tts_usage.credit_of(self.KID, "2026-12", 7342 + 1234, 0, now=self.NOW)
        lines = tts_usage.credit_lines(c, True, "abcd", None, self.credit_texts(), now=self.NOW)
        self.assertEqual(lines, [("읽기 사용량 — gpt-live-1.2", "title"),
                                 ("gpt-live-1.2 $17.86 / $100", None),
                                 ("키 끝 abcd", None),
                                 ("OpenAI 크레딧 11월 17일 ~ 12월 17일", None),
                                 ("대시보드 $16.83 + 노을 20분 34초", None),
                                 ("모든 기기 합계", None),
                                 ("", None),
                                 ("초기화 12월 17일 (목) 오후 5:00", None),
                                 ("14일 3시간 뒤 · 한국 17시", None)])     # 12-03 13:28 → 12-17 17:00
        # Paseo 몫을 모르면 알약에 " · Paseo 빠짐", 합계 줄은 "이 기기 몫만(…)"
        lines = tts_usage.credit_lines(c, False, "abcd", None, self.credit_texts(), now=self.NOW)
        self.assertEqual((lines[1], lines[5]), (("gpt-live-1.2 $17.86 / $100 · Paseo 빠짐", None),
                                                ("이 기기 몫만(합계가 아직 없거나 오래됨)", None)))
        # 합계 파일 시각 = 이 PC 시각 두 자리(Paseo toLocaleTimeString ko-KR hour·minute 2-digit)
        updated = "2026-12-03T04:43:21.500Z"
        local = tts_usage._parse_time(updated).astimezone()
        self.assertEqual(tts_usage.credit_lines(c, True, "abcd", updated, self.credit_texts(), now=self.NOW)[5][0],
                         f"모든 기기 합계 · {tts_usage._clock_text(local, 'ko', True)} 기준")
        # 100달러를 넘으면 첫 줄 "크레딧 넘음"·알약 빨강. 출발점이 아닌 주기는 "노을 …"만
        over = tts_usage.credit_of(self.KID, "2026-12", 0, 120_060, now=self.NEXT)
        lines = tts_usage.credit_lines(over, True, "abcd", None, self.credit_texts(), now=self.NEXT)
        self.assertEqual(lines[:2], [("읽기 사용량 — 크레딧 넘음", "title_danger"), ("gpt-live-1.2 $100.05 / $100", "danger")])
        self.assertEqual(lines[3:5], [("OpenAI 크레딧 12월 17일 ~ 1월 17일", None),
                                      ("노을 " + tts_usage.live_duration_text(120_060), None)])
        self.assertEqual(lines[7][0], "초기화 1월 17일 (일) 오후 5:00")
        en = tts_usage.credit_lines(c, True, "abcd", None, self.credit_texts("en"), now=self.NOW, language="en")
        self.assertEqual([t for t, _ in en], ["Reading usage — gpt-live-1.2", "gpt-live-1.2 $17.86 / $100", "Key ends abcd",
                                              "OpenAI credit Nov 17 – Dec 17", "Dashboard $16.83 + Noeul 20m 34s",
                                              "All devices", "", "Resets Thu, Dec 17 5:00 PM", "in 14d 3h · 17:00 Korea time"])

    def test_credit_left_rounding_and_clock_like_paseo(self):
        # 남은 시간 = Paseo Math.max(0, Math.round(분)) — 한가운데(0.5분)는 올림. 일이 있으면 "n일 n시간", 시간이 있으면 "n시간 n분"
        c = tts_usage.credit_of(self.KID, "2026-12", 7342, 0, now=self.NOW)
        reset = c["reset_at"]
        for before, want in ((timedelta(minutes=90), "1시간 30분 뒤"), (timedelta(minutes=59, seconds=36), "1시간 0분 뒤"),
                             (timedelta(seconds=30), "1분 뒤"), (timedelta(seconds=29), "0분 뒤"),
                             (timedelta(days=1, minutes=1), "1일 0시간 뒤"), (-timedelta(minutes=5), "0분 뒤")):
            line = tts_usage.credit_lines(c, True, None, None, self.credit_texts(), now=reset - before)[-1][0]
            self.assertEqual(line, want + " · 한국 17시", before)
        # 키 끝이 없으면 그 줄을 뺀다
        self.assertEqual(len(tts_usage.credit_lines(c, True, None, None, self.credit_texts(), now=self.NOW)), 8)
        # 시각 모양 — node toLocaleTimeString("ko-KR") 실측(12-04): 한 자리 "오후 5:00", 두 자리 "오후 05:30", 0시 "오전 12:00"
        for (h, m), one, two in (((17, 0), "오후 5:00", "오후 05:00"), ((0, 0), "오전 12:00", "오전 12:00"),
                                 ((12, 5), "오후 12:05", "오후 12:05"), ((9, 0), "오전 9:00", "오전 09:00"),
                                 ((17, 30), "오후 5:30", "오후 05:30")):
            at = datetime(2026, 12, 4, h, m)
            self.assertEqual((tts_usage._clock_text(at, "ko", False), tts_usage._clock_text(at, "ko", True)), (one, two))
        self.assertIsNone(tts_usage._parse_time("2026-12"))
        self.assertIsNone(tts_usage._parse_time(None))

    def paseo_file(self, **extra):
        # 12-03 13:43 실제 합계 파일의 OpenAI key 칸 숫자(counts 7,342 = paseo 7,245 + PC 읽기 앱 97 + 크롬 확장 0)
        data = {"v": 1, "month": "2026-12", "updatedAt": "2026-12-03T04:43:21Z",
                "total": {"chirp3hd": 0, "wavenet": 0, "openai": 0, "openaiSec": 7245},
                "keys": {self.KID: {"tail": "abcd",
                                    "counts": {"chirp3hd": 0, "wavenet": 0, "openai": 0, "openaiSec": 7342},
                                    "paseo": {"chirp3hd": 0, "wavenet": 0, "openai": 0, "openaiSec": 7245},
                                    "sources": {"PC": {"openaiSec": 370}, "Calladmin-Gabia": {"openaiSec": 6875},
                                                "PC 읽기 앱": {"openaiSec": 97}, "크롬 확장": {"openaiSec": 0}}}},
                "credit": {"cycle": "2026-11-17", "keys": {}},
                "creditSources": {"PC": {}, "PC 읽기 앱": {}, "크롬 확장": {}}}
        data.update(extra)
        os.makedirs(os.path.dirname(self.path("tts-usage-all.json")), exist_ok=True)
        with open(self.path("tts-usage-all.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return self.path("tts-usage-all.json")

    def credit(self, app_month_sec, paseo, app_cycle_sec=0, now=None):
        s = tts_usage.summarize({"openaiSec": app_month_sec}, paseo, [], "2026-12", key_id=self.KID,
                                shown=tts_usage.OPENAI_SHOWN_KINDS)
        return tts_usage.credit_for(self.KID, "2026-12", tts_usage.pill_row(s, "openaiSec"), paseo, app_cycle_sec,
                                    now=now or self.NOW)

    def test_anchor_cycle_uses_live_app_share_once(self):
        paseo = tts_usage.read_paseo_usage("2026-12", path=self.paseo_file())
        c, known = self.credit(97, paseo)                       # 이 앱 실시간 97초 = 합계 파일 사본 97초
        self.assertEqual((tts_usage.credit_text(c), known), ("$16.83 / $100", True))
        c, known = self.credit(157, paseo)                      # 이 앱이 1분 더 읽음 — 합계 파일은 아직 97초
        self.assertEqual((tts_usage.credit_text(c), c["sec"], known), ("$16.88 / $100", 60, True))   # 두 번 더하지 않음
        c, known = self.credit(157, {"state": "missing"})      # 합계 파일 없음 — 이 앱 몫만, Paseo 빠짐
        self.assertEqual((tts_usage.credit_text(c), known), ("$16.83 / $100", False))

    def test_next_cycle_uses_credit_keys_minus_app_copy(self):
        credit = {"cycle": "2026-12-17", "keys": {self.KID: 1300},
                  "sources": {"PC": {self.KID: 1200}, "PC 읽기 앱": {self.KID: 100}, "크롬 확장": {}}}
        paseo = {"state": "ok", "total": {}, "sources": {}, "stale": [], "updatedAt": "", "credit": credit}
        c, known = self.credit(0, paseo, app_cycle_sec=160, now=self.NEXT)    # 1300 − 100 + 이 앱 실시간 160
        self.assertEqual((c["sec"], tts_usage.credit_text(c), known), (1360, "$1.13 / $100", True))
        no_app = dict(credit, sources={"PC": {self.KID: 1300}})               # 합계에 이 앱 몫이 없으면 뺄 것도 없다
        c, _ = self.credit(0, dict(paseo, credit=no_app), app_cycle_sec=160, now=self.NEXT)
        self.assertEqual(c["sec"], 1460)
        old = dict(credit, cycle="2026-11-17")                                # Paseo 가 새 주기를 아직 안 씀
        for p in (dict(paseo, credit=old), {"state": "ok", "total": {}, "sources": {}, "stale": [], "updatedAt": ""}):
            c, known = self.credit(0, p, app_cycle_sec=160, now=self.NEXT)
            self.assertEqual((c["sec"], known), (160, False))

    def test_read_paseo_credit(self):
        credit = {"cycle": "2026-12-17", "keys": {self.KID: 12.5}}
        sources = {"PC": {self.KID: 10}, "PC 읽기 앱": {self.KID: 2.5}}
        got = tts_usage.read_paseo_usage("2026-12", path=self.paseo_file(credit=credit, creditSources=sources))
        self.assertEqual((got["state"], got["credit"]), ("ok", {"cycle": "2026-12-17", "keys": {self.KID: 12.5},
                                                                 "sources": sources}))
        self.assertIn("keys", got)                                            # 기존 칸은 그대로 읽는다
        got = tts_usage.read_paseo_usage("2027-01", path=self.paseo_file(credit=credit, creditSources=sources))
        self.assertEqual((got["state"], got["credit"]["cycle"]), ("other_month", "2026-12-17"))   # 결제 달과 따로
        for bad in ({"credit": {"cycle": "2026-12", "keys": {}}}, {"credit": {"cycle": "2026-12-17", "keys": {"x": 1}}},
                    {"credit": credit, "creditSources": {"PC": {self.KID: -1}}}, {"credit": None}):
            got = tts_usage.read_paseo_usage("2026-12", path=self.paseo_file(**bad))
            self.assertEqual(got["state"], "ok", bad)
            self.assertNotIn("credit", got, bad)

    def test_counter_adds_cycle_seconds(self):
        c = tts_usage.UsageCounter(self.path("tts-usage.json"))
        c.count("openaiSec", 3.5, now=self.NOW, key=self.KEY)
        c.count("openaiSec", 1.25, now=utc("2026-12-17T08:00:00Z"), key=self.KEY)   # 한국 17일 17시 — 새 주기(12-04)
        c.count("chirp3hd", "가나다", now=self.NOW, key=self.KEY)                   # 글자 종류는 주기 칸에 안 더한다
        c.count("openaiSec", 9, now=self.NOW)                                       # 키 없으면 months 만(Paseo 와 같게)
        with open(self.path("tts-usage.json"), encoding="utf-8") as f:
            saved = json.load(f)
        entry = saved["keys"][self.KEY["id"]]
        # Paseo keyedCycleSec 이 읽는 모양 keys[id].cycles[주기].openaiSec — months 는 그대로
        self.assertEqual(entry["cycles"], {"2026-11-17": {"openaiSec": 3.5}, "2026-12-17": {"openaiSec": 1.25}})
        self.assertEqual(entry["months"], {"2026-12": {"openaiSec": 4.75, "chirp3hd": 3}})
        self.assertEqual(saved["months"]["2026-12"]["openaiSec"], 13.75)
        self.assertEqual(c.cycle_seconds(self.KEY, now=self.NOW), 3.5)
        self.assertEqual(c.cycle_seconds(self.KEY, cycle="2026-12-17"), 1.25)
        self.assertEqual(c.cycle_seconds(tts_usage.key_mark("other-key")), 0)
        self.assertEqual(c.cycle_seconds(None), 0)
        for when in ("2027-01-18T00:00:00Z", "2027-02-18T00:00:00Z"):              # 최근 3 주기만(Paseo CREDIT_KEEP_CYCLES)
            c.count("openaiSec", 1, now=utc(when), key=self.KEY)
        with open(self.path("tts-usage.json"), encoding="utf-8") as f:
            cycles = json.load(f)["keys"][self.KEY["id"]]["cycles"]
        self.assertEqual(sorted(cycles), ["2026-12-17", "2027-01-17", "2027-02-17"])   # 한국 18일 9시 = 그달 17일 주기
        # 주기 칸 모양이 틀리면 키 칸 전체를 받지 않는다(months 와 같은 규칙)
        self.assertIsNone(tts_usage._clean_keys({self.KID: {"tail": "abcd", "months": {"2026-12": {"openaiSec": 1}},
                                                            "cycles": {"2026-12": {"openaiSec": 1}}}}))


class TestUsageReceiver(TempDirCase):
    def setUp(self):
        super().setUp()
        self.reports = tts_usage.ExtensionReports(self.path("tts-usage-extension.json"))
        self.got = []
        self.rejected = []
        self.receiver = tts_usage.UsageReceiver(self.reports, port=0,
                                                on_report=lambda s, l, m: self.got.append((s, l)),
                                                on_reject=self.rejected.append)
        self.assertTrue(self.receiver.start())
        self.base = f"http://127.0.0.1:{self.receiver.port}"

    def tearDown(self):
        self.receiver.stop()
        super().tearDown()

    def call(self, method, path, body=None, origin="chrome-extension://abcdefghijklmnop", raw=None):
        data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if origin:
            req.add_header("Origin", origin)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
        except (ConnectionError, urllib.error.URLError) as e:
            # 너무 큰 본문은 서버가 읽지 않고 413 으로 답한 뒤 닫는다 — 보내는 중이던 쪽에선 연결 끊김으로 보일 수 있다
            return "closed", str(e)

    def test_accepts_extension_post(self):
        body = {"v": 1, "source": "abcdefgh", "label": "Aside", "months": {tts_usage.billing_month(): {"chirp3hd": 42}}}
        self.assertEqual(self.call("POST", "/v1/tts-usage", body), (200, {"ok": True}))
        self.assertEqual(self.got, [("abcdefgh", "Aside")])
        self.assertEqual(self.reports.month_by_source()[0]["counts"], {"chirp3hd": 42})

    def test_rejects(self):
        body = {"v": 1, "source": "abcdefgh", "months": {"2026-11": {"chirp3hd": 1}}}
        self.assertEqual(self.call("POST", "/v1/tts-usage", body, origin=None)[0], 403)              # Origin 없음
        self.assertEqual(self.call("POST", "/v1/tts-usage", body, origin="https://evil.example")[0], 403)
        self.assertEqual(self.call("POST", "/v1/tts-usage", raw=b"{not json")[0], 400)
        self.assertEqual(self.call("POST", "/v1/tts-usage", {"v": 1, "source": "x", "months": {}})[0], 400)
        self.assertIn(self.call("POST", "/v1/tts-usage", raw=b" " * (tts_usage.RECEIVER_MAX_BYTES + 1))[0], (413, "closed"))
        self.assertEqual(self.call("POST", "/v1/other", body)[0], 404)
        self.assertEqual(self.got, [])
        self.assertEqual(self.reports.month_by_source("2026-11"), [])
        # 거절 까닭이 이름만으로 알려진다(콘솔 한 줄 — 크롬 확장 몫이 0 인 원인 찾기)
        # 차례는 보지 않는다 — 요청마다 다른 스레드라 부하가 크면 섞일 수 있다(전체 시험에서 한 번 갈림). 큰 본문(size)은
        # 연결이 끊긴 쪽으로 끝날 수 있어 꼭 있으라고는 하지 않는다
        for reason in ("origin_missing", "origin_other", "json", "source", "path"):
            self.assertIn(reason, self.rejected)
        self.assertTrue(set(self.rejected) <= {"origin_missing", "origin_other", "json", "source", "size", "path"})

    def test_health(self):
        self.assertEqual(self.call("GET", "/v1/health", origin=None), (200, {"ok": True}))
        self.assertEqual(self.call("GET", "/x", origin=None)[0], 404)

    def test_port_in_use_returns_false(self):
        other = tts_usage.UsageReceiver(self.reports, port=self.receiver.port, log=lambda m: None)
        self.assertFalse(other.start())
        self.assertFalse(other.running)


if __name__ == "__main__":
    unittest.main()

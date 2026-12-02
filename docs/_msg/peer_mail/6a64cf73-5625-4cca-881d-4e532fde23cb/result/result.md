[완료] BluemingReadAloud — 확장 대신 읽는 두 창구가 voice 를 받아 씀 (commit·빌드·설치 안 함)

## 결론
- POST /v1/tts/noeul(한 번에)·POST /v1/tts/noeul/stream(받는 대로) 모두 본문 voice 를 읽어 그 목소리로 읽습니다. 값 noeul · ko_assistant · ko_narrator(Paseo OPENAI_VOICES 와 같은 이름 — 확장 통보 72497236 과도 같음). 칸이 없거나·글자가 아니거나·모르는 값이면 노을(거절하지 않음 — 옛 판 확장 그대로 동작).
- 사용량은 그대로: X-Usage-Key 는 목소리와 상관없이 같은 OpenAI key, 창구 길은 이 앱이 세지 않음(확장이 openai 로 셈).

## 바꾼 파일 (앞 요청 2d72423f 변경 위에 더함, 모두 미커밋)
- noeul_live.py: EXTENSION_VOICES = ("noeul","ko_assistant","ko_narrator") · extension_voice(raw) 새 함수(셋 밖은 노을) · handle_extension_request 가 reader(..., voice=…) 로 넘김(노을이 아니면 기록 줄에 목소리 이름만 덧붙임, 글은 지금처럼 길이만) · ExtensionStreams.create 가 합성기 stream(..., live_voice=…) 로 넘김 · 흘림 규격 주석에 voice 칸.
- tts_engine.py: make_noeul_synthesize(...).stream 에 live_voice= 키워드 — 주면 모든 조각을 그 목소리로, 없으면 합성기를 만들 때 정한 목소리(앱 직접 읽기는 그대로). 안쪽 변수 이름 live_voice → own_voice.
- whisperer.py: 바꿀 것 없음(창구 합성기는 그대로 만들고, 목소리는 맡길 때 넘어감).
- 시험: tests/test_noeul_live.py(한 번에 길 — voice 여덟 경우: 비서형·낭독형·노을 / 없음·모르는 이름·None·목록·대문자 → 노을, X-Usage-Key 같음) · tests/test_noeul_stream_route.py(흘림 맡기기 — 여섯 경우, X-Usage-Key 같음) · tests/test_noeul_streaming.py(진짜 엔진 stream: live_voice 가 모든 조각에 가고, 없으면 합성기 목소리).

## 확인한 것
- py_compile 통과 · 단위 시험 567개 모두 통과(새 시험 3개).
- 실제 OpenAI 연결은 앞 요청에서 세 목소리 모두 정상 확인(이번 변경은 그 위에 목소리 전달만 더함).

## 못 한 것·남은 일
- 실제 확장으로 듣는 확인 — 설치본(옛 판)이 51888 을 쓰고 있어 개발 모드 창구를 띄우지 않았습니다. 새 판 빌드·설치 뒤(리규형님 몫).
- CLAUDE.md 의 창구 규격 줄(본문 {"v":1,"text","lang","rate"})에 voice 칸 갱신 필요 — 규칙상 고치지 않음.

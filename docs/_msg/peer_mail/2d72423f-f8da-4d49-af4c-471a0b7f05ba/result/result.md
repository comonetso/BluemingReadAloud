[완료] BluemingReadAloud — GPT-Live 1.1 노을·비서형·낭독형 + OpenAI 사용량 화면 (commit·빌드·설치 안 함)

## 결론
- 목소리: 모델 gpt-live-1 → gpt-live-1.1, 목록 노을·비서형·낭독형(이 순서, 기본값 노을). 만든 목소리는 session.start 에 voice {"id"} + 지시문 앞 "설명 원문 + 공백" (Paseo tts.ts 404~405줄과 같은 모양).
- 사용량: **세기는 원래 정상**이었고 **화면이 빠뜨렸습니다.** 노을로 읽은 글자는 OpenAI key 칸(d815a191c4d0)에 종류 openai 로 쌓이고 있었습니다(11월 이 앱 4,432자 — %APPDATA%\BluemingReadAloud\tts-usage.json). 그런데 알약·사용량 창이 ① 목소리와 상관없이 늘 Google key 칸을 읽고 ② openai 종류를 IGNORED_KINDS 로 빼서, 노을을 골라도 0자로 보였습니다. 이제 OpenAI 목소리를 고르면 OpenAI key 칸을 읽고 "OpenAI 5,269자" 처럼 보입니다(글자 값·무료분이 없어 글자 수만).

## key 지문 대조
- 이 앱 인증 창 OpenAI key(개발 모드·설치본 설정 둘 다) sha256 앞 12자 = d815a191c4d0 — Paseo 데몬 key 와 같음. key 값은 찍지 않음.

## 바꾼 파일
- noeul_live.py: LIVE_MODEL "gpt-live-1.1" · CUSTOM_VOICES(ko_assistant·ko_narrator — id·설명 요청 원문 그대로) · live_session(voice, lang) 새 함수로 session.start 칸을 만듦(만든 목소리면 {"id"}·설명+공백+낭독 정책, 노을은 문자열) · 머리 설명.
- tts_engine.py: OPENAI_VOICES(저장 이름 ko-KR-OpenAI-noeul / -ko_assistant / -ko_narrator) · is_openai_voice · openai_live_voice · make_noeul_synthesize(voice=) 가 두 길(한 번에·받는 대로) 모두 읽기 함수에 목소리를 넘김. 기본값 노을.
- tts_usage.py: IGNORED_KINDS 없앰 · KIND_NAME["openai"]="OpenAI" · OPENAI_SHOWN_KINDS · summarize(..., shown=) · OPENAI_VOICE_NAMES(노을·비서형·낭독형, 영어 Noeul·Assistant·Narrator) · voice_label 이 목소리별 이름.
- whisperer.py: KOREAN_VOICES 끝에 셋 · _voice_provider 가 OpenAI 목소리 셋을 openai 로 · 설정 창 미리 듣기·실제 읽기가 고른 목소리를 넘김 · _usage_summary 가 OpenAI 목소리면 OpenAI key 칸(+key_provider·key_tail) · 사용량 창 key 끝 네 자리·안내 문구를 그 key 로 · 확장/장비별 숫자 줄에도 OpenAI 표시.
- messages.py: usage_key_basis_openai · usage_note_openai (한/영).
- 시험: tests/test_noeul_live.py(모델 1.1 · 만든 목소리 세션 글자 대조) · tests/test_noeul_streaming.py(목록 셋 · 비서형 읽기/낭독형 미리 듣기에 목소리 전달·사용량 · 이름표) · tests/test_tts_usage.py(합계에 OpenAI 줄 · OpenAI key 기준 알약 글).

## 확인한 것
- py_compile 통과 · 단위 시험 564개 모두 통과.
- 실제 연결(개발 모드 key, 미리 듣기 문장 23자 한 번씩): 비서형 소리 3.7초 · 낭독형 2.9초 · 노을 3.4초 — 셋 다 정상, 다시 시도·"원문과 다르게 읽음" 기록 없음.
- 보고 창구(POST 127.0.0.1:51888/v1/tts-usage): 원래부터 openai 종류를 받음(_KIND_RE) — 받은 값의 openai 가 이제 사용량 창 확장 줄에도 보임.

## 하지 않은 것·남은 일
- commit·빌드·설치 안 함(리규형님 몫). 지금 실행 중인 설치본은 옛 판이라 새 판 설치 뒤에 반영됩니다.
- CLAUDE.md 는 고치지 않음 — "gpt-live-1"·"OpenAI 목소리는 노을 하나"·"pill … ignore that kind (IGNORED_KINDS)" 줄이 옛 내용이라 이 저장소 쪽에서 갱신 필요.
- 크롬 확장 대신 읽는 길(POST /v1/tts/noeul, /stream)은 모델만 1.1 로 같이 올라가고 목소리는 노을 고정 — 확장이 목소리를 보내지 않아서. 확장에 비서형·낭독형을 주려면 창구 본문에 voice 칸을 더하는 별도 요청이 필요합니다.
- 인증 창에서 공급자를 OpenAI→Google→OpenAI 로 오가면 노을로 돌아갑니다(Paseo 는 공급자별 마지막 목소리를 기억) — 설정 파일 key 를 늘려야 해서 이번엔 안 함.
- 이 앱의 12월 OpenAI 칸은 아직 0(12월에 이 앱이 노을로 읽은 적 없음). Paseo 파일 keys["d815a191c4d0"] 의 12월 openai 817자(PC 125 · Calladmin 692)는 새 판 알약·사용량 창의 Paseo 칸으로 들어옵니다.

완료 — PC 읽기 앱(BluemingReadAloud)의 노을 읽기·크레딧 주기를 Paseo 12-04 판과 같게 옮겼습니다. commit·빌드·설치는 하지 않았습니다(리규형님 몫).

## 바꾼 파일 (7개)
- noeul_live.py — 끝 판정을 liveRead 그대로(판정 순서 포함):
  · 조각마다 pos(ms, 48바이트 = 1ms)·chunk_at, held 는 조각 번호로
  · offset = 첫 실제 소리 조각 시작 위치 − 첫 받아쓴 조각 start_ms(어느 쪽이 먼저 와도 둘 다 생기는 순간)
  · read_all 이 맞으면 complete 만 — 실제 소리 조각이 올 때도 complete 아니면 read_all 확인
  · complete 뒤 문장부호만 조각 → cut_by(end_ms + offset + 300) · 받은 위치가 cut_at 에 이르면 닫음 · cut_at 이후 시작 조각은 안 받음
  · complete 뒤 글자 조각(덧붙인 말) → cut_by(start_ms + offset), 시간표 없으면 바로 끝(로그 문구 그대로)
  · 닫을 때 held 중 chunk_at < cut_at 은 모두 넘김, cut_at 없으면 held[:1] · 결과 slice(first−2, cut 있으면 max(last, …tail)+2, 없으면 last+3)
  · LIVE_END_QUIET_DONE_S(0.3초) 없앰 → 1.5초 안전망 하나 · LIVE_TAIL_MARGIN_MS = 300 추가
  · live_read_prompt 한국어에 「」(글자 그대로), 영어는 그대로
  · 낱말 조각 end_ms 는 쓰지 않음(문장부호 조각만)
- tts_usage.py — CREDIT_RESET_DAY 17 · CREDIT_RESET_HOUR_KST 17 · _CREDIT_SHIFT = (9−17)시간 · credit_cycle 을 creditCycle 식(당긴 시계)으로 · 주기 이름 "YYYY-MM-17" · CREDIT_ANCHOR.cycle "2026-11-17"(7,342초·$16.83 그대로) · credit_days 마지막 날 = 초기화 1ms 전의 한국 날짜(creditRange 식 → "11월 17일 ~ 12월 17일")
- messages.py — 사용량 창 초기화 문구 "초기화 12-17 17:00 (한국 시각 17일 오후 5시)" / 영어 "(the 17th, 5:00 PM Korea time)"
- whisperer.py — 사용량 창 주석 두 줄만
- tests/test_noeul_live.py — 지시문 「」 기대값 · 0.3초 끝 시험 → "시간표 없으면 1.5초 안전망" · 새 시험 3개(말 중간 0.5초 쉼 뒤 끝 소리까지 받기 = 문장부호 end+offset+300 에서 닫기·흘림(sink) 소리도 같게 · 덧붙인 말을 그 start 위치에서 자르기 · 시간표 숫자 판정)
- tests/test_noeul_streaming.py — 가짜 연결이 지시문에서 읽을 글을 뽑을 때 「」 벗기기
- tests/test_tts_usage.py — 크레딧 경계·주기 이름 기대값 12곳(UTC 17일 08:00, 옛·새 경계 사이 한국 17일 19시 경우 추가)

## 확인
- 단위 시험 587개 전부 통과
- 크레딧: Paseo speech.ts 를 node 로 실제 불러 26,568 시각(2025~2027 매시간 + 달마다 새·옛 경계 ±1ms·±1초)에서 주기 이름·시작·초기화·화면 날짜 범위 비교 → 다름 0, 상수·출발점 같음
- 실제 합성(live_tail.cjs 와 같은 네 문장 × 2, ko_narrator, 같은 판정 — 완성 PCM 과 흘림 sink 소리 둘 다): 8/8 정상 · 잘림 0 · 실패 0. 마지막 실제 소리 뒤 200~400ms, 첫 소리 3.4~5.2초. "끝까지 시간 − (첫 소리 + 소리 길이)" = 0.6~0.9초(닫기 대기뿐)라 1.5초 안전망이 아니라 문장부호 끝 위치에서 닫힘. 과금 합 48초 — 이 시험 몫은 사용량 파일에 적지 않았습니다(설치본이 같은 파일을 쓰는 중일 수 있어서). wav 는 %TEMP%\noeul_tail_readaloud_261204

## 크롬 확장 노을이 이 앱을 거치는가
- 코드상 예: 확장 두 길(POST /v1/tts/noeul → handle_extension_request, /v1/tts/noeul/stream → make_noeul_synthesize.stream)과 이 앱 직접 읽기·미리 듣기가 모두 같은 read_noeul → _read_once 를 거친다 — 이번 수정이 세 길에 다 들어감. 과금 초는 확장 기록 파일의 pc-app-noeul-relay 칸
- 그러나 이 PC 의 tts-usage-extension.json 에 pc-app-noeul-relay 칸이 아직 없다 = 12-02 판 설치 뒤로 확장 대신 읽기 과금이 한 번도 기록되지 않음. 확장이 지금 실제로 이 길을 쓰는지는 확장 쪽 확인이 필요합니다(이 저장소에서는 못 봄)
- 설치본은 아직 12-02 판이라 이 수정은 리규형님이 빌드·설치하신 뒤에 확장 노을에도 적용됩니다

## Paseo 와 다른 점(실제 동작 차이 없음)
- 시간표 값이 숫자가 아니면 이 앱은 "시간표 없음"(1.5초 안전망). Paseo Number() 는 null 을 0 으로 읽는다 — null 이 오면 trStart 0·end 0 으로 첫 소리 0.3초 뒤에 잘릴 수 있음. 12-04 실측 기록 받아쓴 조각 878개가 모두 숫자라 지금은 차이 없음(참고만)
- 로그 머리 "[노을]"(이 앱 관례), 본문 문구는 같음

## 남긴 것
- CLAUDE.md 의 noeul_live·크레딧 설명(0.3초 끝, 18일 0시)이 이제 옛 내용 — 요청 규칙대로 손대지 않았습니다
- commit·빌드·설치

[완료] BluemingReadAloud — 노을 사용량을 OpenAI 과금 초(openaiSec)로 (commit·빌드·설치 안 함)

## 결론
- 노을 세션마다(직접 읽기·미리 듣기·확장 창구 /v1/tts/noeul·/stream 모두, 실패·재시도 연결 포함) session.usage.updated·session.closed 의 active_seconds(없으면 seconds)를 덮어 담고, session.close 뒤 최대 3초 안에 오는 session.closed 의 최종값을 연결마다 한 번 셉니다(오지 않으면 마지막으로 받은 값, 0 은 안 적음). 닫기 대기는 따로 도는 스레드라 읽기를 늦추지 않습니다.
- 노을 글자 세기(openai 칸)는 멈췄고 지난 값은 그대로 둡니다. 화면에서도 옛 글자 칸은 숨깁니다.
- 실측(개발 모드 key, 23자 한 번): 읽기 5.7초 만에 돌아옴 · 소리 3.6초 · 0.7초 뒤 session.closed 에서 과금 4.0초를 받음.

## 어디에 쓰나
- 이 앱 직접 읽기·미리 듣기 → %APPDATA%\BluemingReadAloud\tts-usage.json 의 months[month].openaiSec · keys[OpenAI key id].months[month].openaiSec (Paseo "PC 읽기 앱" 몫).
- 확장 창구 → tts-usage-extension.json 에 이 앱 전용 출처 "pc-app-noeul-relay"(label "PC 앱 노을 대신 읽기")를 두고 같은 모양(months·keys)으로 더함. Paseo readReadAloudUsage·readReadAloudKeyed 가 그 파일 출처 전부를 "크롬 확장"으로 합치므로 그 몫으로 보입니다. 확장이 그 출처 이름으로 보내면 거절(덮어쓰기 방지).

## 꼭 알아 두실 것
- 이 앱은 종류 이름을 소문자만 받아서, openaiSec 칸이 하나라도 있으면 그 기록 전체를 깨진 것으로 봤습니다 → Paseo 합계 파일 keys 에 openaiSec 가 생기면 "Paseo 빠짐"이 됩니다. 이번에 "소문자 + openaiSec" 로 고쳤습니다(다른 대문자 이름은 지금처럼 거절 — 11-01 확장 규격 유지). 오늘 12:51 에 설치된 이 앱 판에는 이 고침이 없어, Paseo PC 데몬이 openaiSec 칸을 쓰기 시작하면 새 판을 설치할 때까지 알약에 "Paseo 빠짐"이 뜹니다(04:38Z 파일엔 아직 없음 — 그쪽 PC 데몬 반영 시점 참고).
- 소수 초는 그대로 둡니다(소수 셋째 자리까지).

## 화면
- 알약(OpenAI 목소리): "OpenAI 12분 34초 · 약 $0.63" (en "OpenAI 12m 34s · about $0.63"), 무료분·빨강 없음. 이름표 "OpenAI" 는 그대로.
- 사용량 창: 과금 초 줄은 Paseo·PC 앱·확장·합계 칸을 시간으로, 남은 칸 자리에 "약 $0.63". 확장 설치별·Paseo 장비별 줄도 시간. 아래 안내는 "OpenAI 가 알려 준 과금 초 · 금액은 어림값, OpenAI 결제 화면이 정본".
- 설정 창 OpenAI 목소리 칸: "(이번 달 PC 앱 12분 34초)".
- 시간·금액 글은 Paseo liveDurationText·liveCostText 와 같게(Math.round·toFixed 반올림) — node 결과 15경우와 대조해 같음.

## 바꾼 파일
- tts_usage.py: 종류 이름 규칙 · 소수 유지(_number) · count 가 숫자면 그 양 · openaiSec 이름/보이기/숨기기/시간 종류 · live_duration_text·live_cost·live_cost_text · voice_label(time_text) · summarize·pill_text·pill_row 과금 초 줄 · RELAY_SOURCE/LABEL/KIND · ExtensionReports.add_relay_seconds · accept 가 RELAY_SOURCE 거절.
- noeul_live.py: _take_usage · _close_session · _start_closer · read_noeul(on_billed·run_closer) · _read_once(읽는 중 usage, 끝에 닫기 대기) · handle_extension_request(on_billed(초, key)) · 머리 설명.
- tts_engine.py: make_noeul_synthesize(on_billed) — 두 길 모두 읽기 함수에 넘김(안 주면 옛 호출 그대로).
- whisperer.py: _count_noeul_seconds · _count_relay_seconds · 직접 읽기·미리 듣기·두 창구 연결 · 알약·사용량 창·목소리 칸 시간 글 · 주석.
- messages.py: voice_usage_time · usage_time_cost · pill_time · usage_note_openai(한/영).
- 시험: tests/test_tts_engine.py(초 세기 가짜) · tests/test_noeul_live.py(최종값 한 번·마지막 값·seconds 대신·0 안 적음·재시도 연결도·창구 (초, key)) · tests/test_noeul_streaming.py(앱 읽기·미리 듣기 초 세기, 연결마다 알림) · tests/test_tts_usage.py(시간·금액·초 세기·칸 이름·Paseo 파일 openaiSec 읽기·확장 몫 칸·알약).

## 확인
- py_compile 통과 · 단위 시험 577개 모두 통과(새 10개) · 실제 연결 1회(위).

## 못 한 것·남은 일
- commit·빌드·설치 안 함(리규형님 몫). 실측 1회의 과금 4초는 사용량 파일에 적지 않았습니다(화면 출력만).
- 확장 창구 실제 확인은 새 판 설치 뒤. CLAUDE.md 갱신 필요(규칙상 고치지 않음).

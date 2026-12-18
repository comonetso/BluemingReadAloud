끝났습니다 — 노을 라이브 모델을 gpt-live-1.2 로 올리고, 리규형님 버튼("지금 설치")을 받아 PC 설치본까지 새 판으로 바꿨습니다.

바꾼 파일 (commit 25fad4a, main 에 push 완료)
- noeul_live.py: LIVE_MODEL "gpt-live-1.1" → "gpt-live-1.2" (주석에 12-19 근거 기록)
- tts_usage.py: KIND_NAME 의 openai·openaiSec, CREDIT_PILL_NAME → "gpt-live-1.2" (Paseo shared/presentation/speech.ts USAGE_KIND_NAME 과 같게). 화면 = 알약 "gpt-live-1.2 $… / $100", 사용량 창 맨 위 "읽기 사용량 — gpt-live-1.2"
- messages.py·whisperer.py: 화면 글 예시 주석만 1.2 로
- tests/test_noeul_live.py·tests/test_tts_usage.py: 기대값 1.2 로

확인
- py_compile 통과 · 전체 단위 시험 607 통과
- 실제 합성(84자 한 문단, gpt-live-1.2): 노을 합성 13.9초·소리 11.9초·과금 12초 / 비서형 14.5초·12.1초·13초 / 낭독형 15.8초·12.5초·13초 — 셋 모두 첫 연결로 성공(재시도 0)
- 빌드: 실행 파일 12-19 05:59:25 · 설치 파일 05:59:37
- 설치(/SILENT, 관리자 확인 두 번): Program Files exe 가 dist 와 같은 크기·같은 시각, 새 판 06:01:45 실행, 51888 주인이 새 프로세스로 바뀜, GET /v1/health → ok, 설치본 콘솔 로그 오류 0
- 크롬 확장 노을 창구(POST /v1/tts/noeul·흘림 길)도 같은 LIVE_MODEL 을 쓰므로 설치본 기준으로 이미 1.2 입니다(확장 쪽에서 따로 할 일 없음)

못 한 것
- CLAUDE.md 139·153줄의 "gpt-live-1.1" 설명은 peer_mail 규칙상 고치지 않았습니다(이 저장소에서 리규형님과 따로 갱신할 일로 남김)
- 설치본으로 리규형님이 직접 들어 보신 확인은 아직 없습니다

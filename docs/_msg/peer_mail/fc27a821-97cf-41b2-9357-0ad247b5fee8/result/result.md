노을 금액을 OpenAI 크레딧 주기 기준으로 바꿨습니다. commit·빌드·설치는 하지 않았습니다(리규형님 몫). CLAUDE.md 도 손대지 않았습니다 — 그 파일의 사용량 설명은 나중에 맞춰야 합니다.

## 바꾼 파일 (4개)
1. tts_usage.py
   - credit_cycle·credit_of·credit_text·credit_pill_text: Paseo creditCycle·CREDIT_ANCHOR·creditOf·creditPillText 를 그대로 옮김(한도 100, 18일, 출발점 2026-11-18 / d815a191c4d0 / 2026-12 / 7342초 / 16.83, 이름표 "gpt-live-1.1", usd > 100 이면 빨강)
   - B: UsageCounter.count(이 앱 파일)와 ExtensionReports.add_relay_seconds(pc-app-noeul-relay)가 key 칸의 cycles["YYYY-MM-18"].openaiSec 에도 같이 더함. key 가 있을 때만, openaiSec 만, 최근 3 주기만(Paseo countUsage 와 같게). months 는 그대로
   - 예전엔 파일을 다시 읽을 때 모르는 칸을 버려 cycles 가 다음 저장 때 사라졌다 → _clean_keys 가 cycles 를 지키게 고침(모양이 틀리면 months 처럼 key 칸 전체를 받지 않음)
   - read_paseo_usage: 합계 파일 맨 위 credit·creditSources 를 읽음. 결제 달이 다른 파일(other_month)이어도 같이 돌려줌
   - credit_for: 이 앱 실시간 몫을 넣은 금액(아래)
   - UsageCounter.cycle_seconds: 이 앱 파일에서 그 key 의 이번 주기 초
2. whisperer.py
   - _usage_summary: OpenAI 목소리이고 OpenAI key 가 있으면 크레딧을 계산. key 가 없으면 예전 화면(Paseo 의 credit null 과 같게)
   - _usage_pill_text: 노을이면 "gpt-live-1.1 $16.83 / $100", Paseo 몫을 모르면 " · Paseo 빠짐"(다른 알약과 같은 원칙)
   - 사용량 창(설정 창 "읽기 사용량" 버튼·알약 클릭): OpenAI 목소리면 key 안내 줄 아래에 세 줄 — "OpenAI 크레딧 11월 18일 ~ 12월 17일 — $16.83 / $100" · "대시보드 $16.83 + 노을 n분 n초"(다음 주기부터 "노을 n분 n초") · "초기화 12-18 00:00 (한국 시각 18일 0시)". 표 노을 줄 끝 칸도 결제 달 어림값 대신 같은 크레딧 금액(넘으면 빨강). 표 자체(곳별 시간)는 결제 달 그대로
   - 설정 창 목소리 목록의 "(이번 달 PC 앱 12분 34초)"는 시간만 보이고 금액이 없어 그대로 둠. Google 종류는 바뀐 것 없음
3. messages.py: 사용량 창 크레딧 문구 4개(ko·en)
4. tests/test_tts_usage.py: TestCreditCycle 7개 추가 + 기존 대신 읽기 칸 시험 기대값에 cycles 추가

## A — 실시간 몫 처리 (기존 원칙 유지: 이 앱 몫은 자기 파일에서 실시간, 나머지는 Paseo 합계)
- 출발점 주기: monthSec 로 counts 를 쓰지 않고 summarize 합계 = keys[id].paseo + 이 앱 실시간 + keys[id].extension 을 씀. Paseo 의 counts = paseo + "PC 읽기 앱" + "크롬 확장" 이므로 counts 에서 이 앱 사본만 실시간 값으로 바꾼 것과 같고, 두 번 더해지지 않음(시험: 실시간 157초·사본 97초 → $16.88, $16.93 아님)
- 다음 주기부터: cycleSec = credit.keys[id] − creditSources["PC 읽기 앱"][id] + 이 앱 파일 cycles 실시간 초. credit.cycle 이 지금 주기가 아니거나 credit 칸이 없거나 틀리면 이 앱 몫만 + " · Paseo 빠짐"
- 크롬 확장 몫(대신 읽기 칸 포함)은 지금처럼 Paseo 합계에서 가져옴

## 근거
- 주기 계산: Paseo creditCycle 을 그대로 옮긴 JS 와 3,240개 시각(4년치 매달 경계 ±1ms·±1s 포함)을 맞춰 봄 — 어긋남 0
- 실제 파일(12-03 13:43 합계: paseo 7,245 + PC 읽기 앱 97 + 크롬 확장 0 = 7,342, 이 앱 파일 97초)로 계산 → 알약 "gpt-live-1.1 $16.83 / $100"
- py_compile 통과, 사용량 시험 58개·전체 시험 584개 통과

## 확인 못 한 것
- 개발 모드로 띄워 알약·사용량 창 화면을 눈으로 보지는 않음(이 대화엔 볼 사람이 없음)
- 실제 노을을 읽어 cycles 칸이 쓰이는 것은 시험 파일로만 확인함. 설치본은 옛 판이라 새 빌드를 설치하기 전까지 이 앱 파일에 cycles 가 생기지 않음 — Paseo 가 다음 주기(12-18~)부터 이 칸을 읽으니 그 전에 빌드·설치가 필요함

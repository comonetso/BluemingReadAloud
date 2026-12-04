완료 — 알약·사용량 창을 Paseo 글자 그대로 맞췄고, "예전 화면"·"업데이트 안 됨"의 원인은 둘 다 12-03·12-04 판을 아직 빌드·설치하지 않은 것입니다. commit·빌드·설치·앱 재시작은 하지 않았습니다.

## 리규형님 말씀(이 대화에서, 처리 중에)
"사용량칸은 이 형식 그대로 하면 돼" + Paseo 알약 사진 "gpt-live-1.1 $19.98 / $100" → 새 판 이 앱 알약을 지금 실제 파일로 계산하면 "gpt-live-1.1 $19.98 / $100"(숫자까지 같음). Paseo 단추의 소리 파형 아이콘은 이 앱 알약에 없음(글만 같게 함).

## 바꾼 파일
- tts_usage.py — KIND_NAME 의 openai·openaiSec 이름표 "OpenAI" → "gpt-live-1.1"(Paseo USAGE_KIND_NAME — OpenAI 키가 없을 때의 알약 "gpt-live-1.1 12분 34초 · 약 $0.63"와 사용량 창 표 종류 칸). credit_lines() 추가 = Paseo presentation()(노을 크레딧)·creditRange()·resetLines() 의 줄 순서·글. 시각 모양은 node toLocaleTimeString/DateString("ko-KR") 실측과 같게("오후 5:00"·두 자리 "오후 05:30"·0시 "오전 12:00"·"12월 17일 (목)"), 남은 시간은 Math.round 와 같은 반올림
- messages.py — usage_credit_* (title·title_over·key·cycle·detail_anchor·detail·all·self·when·reset·left·left_dh·left_hm·left_m): ko 는 Paseo 글자 그대로, en 은 이 앱 번역
- whisperer.py — 사용량 창 맨 위에 크레딧 줄(OpenAI 목소리 + OpenAI 키일 때). 지금 실제 값으로 그리면:
  읽기 사용량 — gpt-live-1.1 / gpt-live-1.1 $19.98 / $100 / 키 끝 xxxx / OpenAI 크레딧 11월 17일 ~ 12월 17일 / 대시보드 $16.83 + 노을 1시간 3분 / 모든 기기 합계 · 오후 05:37 기준 / (빈 줄) / 초기화 12월 17일 (목) 오후 5:00 / 12일 23시간 뒤 · 한국 17시
  그 아래 결제 달 표는 그대로(출처별 줄 대신). 남은 시간이 있어 1분마다 다시 그림. 예전 들여쓴 세 줄 삭제. 주석의 "Paseo 합계 파일 5분마다" → 1분(USAGE_EXPORT_MS)
- tests/test_tts_usage.py — 이름표 기대값, 크레딧 줄 시험 2개(글자 정확 비교·Paseo 몫 모를 때·100달러 넘을 때·남은 시간 반올림·시각 모양)
- (요청 3129c989 의 노을 끝 판정·크레딧 경계 변경도 같은 파일들에 미커밋으로 함께 있음) · 전체 시험 589개 통과

## 원인 — 예전 화면
본 것:
- 설치 폴더 exe 12-02 13:55, 제거 프로그램 기록 InstallDate 20261202, installer\Output 설치 파일 12-02 13:55, dist exe 12-02 13:55 — 그 뒤 빌드·설치 기록 없음
- 실행 중인 앱은 12-02 13:56 에 뜬 뒤 다시 시작 안 함
- "OpenAI 3시간 2분 · 약 $9.13"은 12-02 판(afd6dee)의 정상 모양 — 12-02 전 판이 아님. 12-03 크레딧 판(b940287)부터 빌드 안 됨
- 설치본 설정: OpenAI 키 있음 · 읽기 공급자 openai · 목소리 낭독형 → 새 판이면 바로 크레딧 알약
소스가 새 판이어도 예전 모양으로 가는 길: OpenAI 키가 없을 때만("gpt-live-1.1 n분 · 약 $" — 이번에 이름표도 Paseo 와 같게). Paseo 합계 파일에 credit 칸이 없어도 이번 주기(12-17 17시까지)는 key 칸 결제 달 초로 계산되어 영향 없음. 다음 주기에 credit 칸이 없거나 주기가 다르면 이 앱 몫만 + " · Paseo 빠짐"

## 원인 — 숫자가 안 늘어남
본 것: 합계 파일 17:30:19 갱신(1분 전), key 칸 counts 10,962초 = 3시간 2분 42초 = $9.13 — 화면 알약과 정확히 같음. 이 앱은 알약이 떠 있으면 5초마다 파일을 다시 읽고, Paseo 는 합계를 1분마다 쓰고 머리줄도 1분마다 다시 물어 지연은 같은 수준. 이 앱 몫은 노을 연결이 닫힐 때 바로 더함
추정: 12-02 판은 결제 달 값($9.13), Paseo 는 크레딧 값($19.98)을 보여 10달러 넘게 달라 "안 늘어남"으로 보였다. 코드상 지연 원인은 없어 고친 것은 주석뿐 — 새 판 설치로 해결

## 원인 — 새 판이 안 깔림
본 것: 앱 안에 자동 업데이트 장치가 없다(새 판 = PyInstaller → ISCC → 설치 파일 실행, 손 절차뿐). 12-02 뒤로 그 절차를 실행한 기록이 없다. 설치 파일 version 이 2.0.0 고정이라 이름·version 으로 판을 구분할 수 없다. 51888 은 설치본(74376)이 잡고 있어 개발 모드 앱과의 단일 실행 충돌은 없다. 설치 스크립트는 실행 중 앱을 닫고 끝에 다시 띄운다(12-02: 설치 13:56:25 → 새 앱 13:56:44 정상)
추정: installer\Output 의 설치 파일을 다시 실행해도 그 파일이 12-02 판이라 바뀌지 않는다
고친 파일: 없음(절차 미실행이 원인). 제안: version 을 빌드 날짜로 두면 판 구분이 쉬움 — 리규형님 결정

## 리규형님이 할 일 (작업 폴더 F:\workspace\EtcProject\ElectronProject\BluemingReadAloud, PowerShell)
1. python -m PyInstaller BluemingReadAloud.spec --noconfirm → dist\BluemingReadAloud.exe 시각이 지금인지
2. & "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\BluemingReadAloud.iss → installer\Output\BluemingReadAloud_Setup_2.0.0.exe 시각이 지금인지
3. 그 설치 파일 실행 → UAC 예 → 실행 중인 앱은 설치가 닫음 → 마지막 "실행" 체크 그대로 마침
4. 확인: C:\Program Files\BluemingReadAloud\BluemingReadAloud.exe 시각 = 1번 · 알약 "gpt-live-1.1 $19.98 / $100" 모양 · 알약 누르면 사용량 창 맨 위 "읽기 사용량 — gpt-live-1.1 … 초기화 12월 17일 (목) 오후 5:00"
- 🔴 12-17 오후 5시 전에(다음 주기부터 Paseo 가 이 앱 cycles 칸을 읽음)
- commit 도 리규형님 몫(두 요청 변경 미커밋)

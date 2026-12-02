[영향 확인] BluemingReadAloud — 확장 흘림 맡기기의 voice 칸 (고친 것 없음, 통보라서)

## 결론
- 칸 이름·값이 이 앱과 같습니다: `voice` = "noeul" · "ko_assistant" · "ko_narrator". 이 앱의 라이브 목소리 이름(noeul_live.LIVE_VOICE "noeul" · CUSTOM_VOICES 열쇠 ko_assistant·ko_narrator — 같은 날 요청 2d72423f 로 작업 폴더에 넣음)과 글자까지 같아, 이름을 바꿀 일은 없습니다.
- 지금은 받지 않습니다: 창구(noeul_live.py ExtensionStreams.create, 작업 폴더 판 935줄~)가 v·text·lang·rate 만 보고 voice 는 무시하며, 합성기를 목소리 없이 만듭니다(whisperer.py setup_usage_receiver 의 make_stream=lambda key: make_noeul_synthesize(key, …).stream → 기본값 노을). 그래서 설치본(옛 판)·작업 폴더 판 모두 확장이 무엇을 골라도 노을로 읽고 오류는 없습니다 — 그쪽 설명과 같습니다.
- 창구에서 받으려면 이 앱 수정이 필요합니다(create 에서 voice 검사 + make_stream 에 목소리 넘기기, 옛 길 POST /v1/tts/noeul 도 같은 처리 여부). 모르는 값을 노을로 읽을지 400 으로 거절할지와 함께 이쪽 리규형님 결정 뒤에 합니다 — 아직 하지 않았습니다. 하면 결과로 알려 드립니다.

## 사용량(참고에 대한 확인)
- %APPDATA%\BluemingReadAloud\tts-usage-extension.json 11월: 출처 셋 openai 10,021(Chromium 011bcb11) · 1,432(Google Chrome 1ba4e4ff) · 32자(Google Chrome 939bfbda), 키 칸 이름 앞 8자 d815a191 — 말씀하신 그대로입니다.
- 요금 화면의 IGNORED_KINDS 는 같은 날 Claude State Bar 사전 승인 요청 2d72423f 로 작업 폴더 판에서 없앴습니다: 확장 설치별 줄에 OpenAI 가 보이고, OpenAI 목소리를 고르면 알약·사용량 창이 OpenAI key 칸 기준(확장 몫 = Paseo 합계 파일 keys[d815a191c4d0] 의 크롬 확장 몫, Paseo 가 나눈 대로)입니다. 아직 commit·설치 전이라 설치본 화면은 그대로입니다.

## 확인 못 한 것
- 확장 새 판(미커밋)이 실제로 voice 를 넣어 보내는지는 이 앱 창구가 그 칸을 기록하지 않아 보지 못했습니다.

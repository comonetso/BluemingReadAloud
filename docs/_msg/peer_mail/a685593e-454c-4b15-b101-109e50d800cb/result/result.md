[영향 확인] BluemingReadAloud — Paseo 머리줄 알약이 읽기 공급자를 따라가는 변경 (고친 것 없음, 통보라서)

## 결론
- 이 앱에 고칠 영향은 없습니다. 이 앱은 바뀐 RPC(speech.usagedisplay)·speech.json 을 읽지 않고, Paseo 합계 파일 ~/.paseo/claude-state-bar/tts-usage-all.json 하나만 읽습니다(tts_usage.py:89 PASEO_USAGE_ALL_PATH). 그 파일 모양은 그대로입니다(v 1 · month · total · keys[id] = tail·counts·paseo·sources). 위쪽에 grand·keySources 칸이 새로 보이는데 이 앱은 모르는 칸을 무시합니다.
- 숫자도 맞습니다. 지금 파일(갱신 04:14:19Z) keys["d815a191c4d0"]: counts.openai 14,006 = paseo 10,893(PC 1,542 · AI_IVR 23 · AI_IVR 대표님 1,852 · Calladmin 7,476) + "PC 읽기 앱" 794 + "크롬 확장" 2,319. 이 앱은 OpenAI 목소리일 때 Paseo 몫(paseo) + 이 앱 파일 몫(이 앱 tts-usage.json 의 같은 key 12월 openai 794 — Paseo 의 "PC 읽기 앱" 794 와 같음) + 확장 몫(sources["크롬 확장"] — 이 앱 PASEO_EXT_LABEL 과 같은 이름, tts_usage.py:93)을 더해 14,006 으로 Paseo 알약과 같은 값을 냅니다.

## 다른 점 (맞출지는 리규형님 결정 — 이쪽에서 바꾸지 않음)
- 이름표: Paseo "gpt-live-1.1 14,006자" · 이 앱 "OpenAI 14,006자"(tts_usage.KIND_NAME["openai"]).
- Google 쪽: Paseo 는 WaveNet 목소리를 골라도 Chirp 3 HD 를 보이고, 이 앱은 11-01 부터 고른 목소리의 종류를 보입니다(WaveNet 이면 "WaveNet n / 4,000,000자").
- 판단 기준: Paseo 는 speech.json 의 tts(공급자), 이 앱은 고른 목소리(설정 창 목록이 공급자 것만이라 사실상 같음).
- 갱신 시점: 이 앱 몫은 이 앱 알약에 바로 더해지고, Paseo 알약에는 Paseo 데몬이 이 앱 파일을 다음에 읽을 때 들어가 잠깐 숫자가 다를 수 있습니다.

## 참고
- 이 앱의 OpenAI key 기준 알약은 오늘 12:51 판으로 설치됐습니다(요청 2d72423f·6a64cf73 변경 포함, 이쪽 리규형님 결정으로 commit 은 하지 않음).

# messages.py - 다국어 메시지 정의 파일

# 다국어 메시지
messages = {
    "ko": {
        "start": "=== BluemingReadAloud 시작 ===",
        "start_time": "시작 시간: {}",
        "os": "운영체제: {}",
        "tray_icon_created": "시스템 트레이에 아이콘이 생성되었습니다. 우클릭하여 메뉴를 확인하세요.",
        "key_detected": "키 입력 감지: {}",
        "ctrl_key_pressed": "Ctrl 키 눌림",
        "shift_key_pressed": "Shift 키 눌림",
        "alt_key_pressed": "Alt 키 눌림",
        "text": "텍스트: {}",
        "console_opened": "=== 콘솔 창이 열렸습니다 ===",
        "program_status": "프로그램 상태: 실행 중",
        "console_open_error": "콘솔 창 열기 오류: {}",
        "open_console": "콘솔 창 열기",
        "exit": "종료",
        "change_language": "언어 변경 (Change Language)",
        "language_changed": "언어가 변경되었습니다: {}",
        "whisper_console": "BluemingReadAloud 콘솔",
        "console_title": "=== BluemingReadAloud 콘솔 ===",
        "console_info": "이 창을 닫아도 프로그램은 계속 실행됩니다.",
        "log_start": "로그 출력을 시작합니다...",
        "key_monitoring": "키 입력 감지 및 읽기 상태를 모니터링합니다...",
        "tray_missing": "pystray 또는 PIL 라이브러리가 설치되지 않았습니다. 시스템 트레이 기능이 비활성화됩니다.",
        "program_title": "\n=== BluemingReadAloud ===",
        "press_to_exit": "Press CTRL+C to exit",
        "waiting_input": "Waiting for input...",
        "press_enter_exit": "\nPress Enter to exit...",
        "save": "저장",
        "cancel": "취소",
        "error": "오류",
        "warning": "경고",
        "language_menu": "언어 설정",
        "korean_language": "한국어",
        "english_language": "영어",
        "text_length": "텍스트 길이: {} 글자"
    },
    "en": {
        "start": "=== BluemingReadAloud Started ===",
        "start_time": "Start time: {}",
        "os": "Operating system: {}",
        "tray_icon_created": "System tray icon created. Right-click to see menu options.",
        "key_detected": "Key detected: {}",
        "ctrl_key_pressed": "Ctrl key pressed",
        "shift_key_pressed": "Shift key pressed",
        "alt_key_pressed": "Alt key pressed",
        "text": "Text: {}",
        "console_opened": "=== Console window opened ===",
        "program_status": "Program status: Running",
        "console_open_error": "Console open error: {}",
        "open_console": "Open Console",
        "exit": "Exit",
        "change_language": "Change Language (언어 변경)",
        "language_changed": "Language changed to: {}",
        "whisper_console": "BluemingReadAloud Console",
        "console_title": "=== BluemingReadAloud Console Window ===",
        "console_info": "You can monitor program logs and status in this window.",
        "log_start": "Starting log recording...",
        "key_monitoring": "Monitoring key inputs...",
        "tray_missing": "pystray or PIL library is not installed. System tray functionality will be disabled.",
        "program_title": "\n=== BluemingReadAloud ===",
        "press_to_exit": "Press CTRL+C to exit",
        "waiting_input": "Waiting for input...",
        "press_enter_exit": "\nPress Enter to exit...",
        "save": "Save",
        "cancel": "Cancel",
        "error": "Error",
        "warning": "Warning",
        "language_menu": "Language Settings",
        "korean_language": "Korean",
        "english_language": "English",
        "text_length": "Text length: {} characters"
    },
    # 메뉴 항목 (트레이는 2026-09-28 사용자 확정 다섯 개: TTS 설정…·리더 창 사용·브라우저에서 비활성화·
    #  텍스트 선택 시 읽기 버튼·종료. 옛 "README 파일 열기"(open_readme)·"언어 변경 (한/영)"(menu_language)·
    #  "현재: 한국어/English"(current_language_ko/en)·"Google Cloud 인증 설정"(google_credential_setting) 문구는
    #  그 항목을 트레이에서 빼면서 지웠다. 콘솔·인증·언어는 설정 창으로 옮겼다 — 아래 "설정 창 일반" 묶음)
    # 설정 창 "콘솔 창 열기" 버튼 (옛 트레이 항목과 같은 문구)
    "open_console": {
        "ko": "콘솔 창 열기",
        "en": "Open Console"
    },
    "change_language": {
        "ko": "언어 변경 (Change to English)",
        "en": "Change Language (한국어로 변경)"
    },
    "exit": {
        "ko": "종료",
        "en": "Exit"
    },
    # 단축키 설정 대화상자
    "hotkey_instruction": {
        "ko": "단축키를 설정하세요. 체크박스로 수정자 키를 선택하세요.",
        "en": "Set your hotkey. Select modifier keys with checkboxes."
    },
    "additional_key": {
        "ko": "추가 키(선택사항):",
        "en": "Additional key (optional):"
    },
    "current_hotkey": {
        "ko": "현재 단축키:",
        "en": "Current hotkey:"
    },
    "save": {
        "ko": "저장",
        "en": "Save"
    },
    "cancel": {
        "ko": "취소",
        "en": "Cancel"
    },
    "set_key": {
        "ko": "키 설정",
        "en": "Set Key"
    },
    "press_key": {
        "ko": "키를 누르세요...",
        "en": "Press a key..."
    },
    "clear_key": {
        "ko": "지우기",
        "en": "Clear"
    },
    "google_credential_updated": {
        "ko": "Google Cloud 인증 정보가 업데이트되었습니다.",
        "en": "Google Cloud credentials updated."
    },
    "set_tts_hotkey": {
        "ko": "읽어주기 단축키 설정",
        "en": "TTS Hotkey Settings"
    },
    "tts_hotkey_updated": {
        "ko": "읽어주기 단축키가 업데이트되었습니다.",
        "en": "TTS hotkey updated."
    },
    "set_tts_hotkey_title": {
        "ko": "읽어주기 단축키 설정",
        "en": "TTS Hotkey Configuration"
    },
    # 트레이 첫 항목 — 설정 창을 연다(창을 여는 항목이라 말줄임표 "…" — 사용자가 정한 문구 "TTS 설정…")
    "menu_tts_settings": {
        "ko": "TTS 설정…",
        "en": "TTS Settings…"
    },
    "menu_stop_tts": {
        "ko": "읽기 중지",
        "en": "Stop Reading"
    },
    # (옛 플로팅 아이콘 문구 menu_hide_controller·menu_show_controller·ctrl_menu_hide·controller_hidden_log·
    #  controller_shown_log·controller_created·controller_position_saved 는 2026-09-28 플로팅 아이콘 제거 때 지웠다)
    "settings_saved": {
        "ko": "설정이 저장되었습니다.",
        "en": "Settings saved."
    },
    "dialog_tts_title": {
        "ko": "TTS 설정",
        "en": "TTS Settings"
    },
    "label_voice_model": {
        "ko": "음성 모델:",
        "en": "Voice Model:"
    },
    "label_speaking_rate": {
        "ko": "재생 속도:",
        "en": "Speaking Rate:"
    },
    "label_rate_step": {
        "ko": "속도 간격",
        "en": "Speed step"
    },
    "btn_preview": {
        "ko": "미리듣기",
        "en": "Preview"
    },
    "group_hotkey": {
        "ko": "단축키 설정",
        "en": "Hotkey Settings"
    },
    "label_voice_female": {
        "ko": "여성",
        "en": "Female"
    },
    "label_voice_male": {
        "ko": "남성",
        "en": "Male"
    },
    "language_changed": {
        "ko": "언어가 변경되었습니다: {0}",
        "en": "Language changed: {0}"
    },
    # ── 설정 창 "일반" 묶음 (2026-09-28, 트레이에서 옮겨 옴 — whisperer.py show_tts_settings_dialog) ──
    "group_general": {
        "ko": "일반",
        "en": "General"
    },
    "label_language": {
        "ko": "언어:",
        "en": "Language:"
    },
    # 언어 이름은 그 언어 자신의 표기로 둔다(어느 화면 언어에서도 알아보게) — 그래서 ko/en 값이 같다
    "language_name_ko": {
        "ko": "한국어",
        "en": "한국어"
    },
    "language_name_en": {
        "ko": "English",
        "en": "English"
    },
    # "인증 설정" 버튼 — Google Cloud 서비스 계정 JSON 고르는 창(show_api_key_dialog)을 연다
    "btn_credentials": {
        "ko": "인증 설정",
        "en": "Credentials"
    },
    # ── 리더 창·하단 컨트롤 바 (2026-09-28) ──
    # 트레이 메뉴 체크 항목 (whisperer.py update_tray_menu). 켜 두면 "원문 위에 칠할 수 없을 때" 리더 창을 띄운다
    "menu_reader_window": {
        "ko": "리더 창 사용",
        "en": "Use Reader Window"
    },
    # 트레이 메뉴 체크 항목 — 켜면 Aside·웨일·크롬에서 빨간 점·단축키가 쉰다(그 브라우저는 크롬 확장이 읽는다)
    "menu_disable_in_browsers": {
        "ko": "브라우저에서 비활성화",
        "en": "Disable in Browsers"
    },
    # 리더 창 제목 (reader_window.py)
    "reader_window_title": {
        "ko": "리더 창",
        "en": "Reader Window"
    },
    # 하단 바 문구 (bottom_bar.py). 키 이름과 문구는 크롬 확장 read-aloud-hrg 의
    # _locales/ko·en/messages.json 의 pagebar_* 를 그대로 가져왔다
    "pagebar_calculating": {
        "ko": "계산 중",
        "en": "Calculating…"
    },
    "pagebar_about": {
        "ko": "약",
        "en": "about"
    },
    "pagebar_prev": {
        "ko": "이전 단락",
        "en": "Previous paragraph"
    },
    "pagebar_next": {
        "ko": "다음 단락",
        "en": "Next paragraph"
    },
    "pagebar_play": {
        "ko": "재생",
        "en": "Resume"
    },
    "pagebar_pause": {
        "ko": "일시정지",
        "en": "Pause"
    },
    "pagebar_loading": {
        "ko": "불러오는 중",
        "en": "Loading"
    },
    "pagebar_mute": {
        "ko": "음소거",
        "en": "Mute"
    },
    "pagebar_unmute": {
        "ko": "음소거 해제",
        "en": "Unmute"
    },
    "pagebar_stop": {
        "ko": "읽기 중지",
        "en": "Stop reading"
    },
    "pagebar_settings": {
        "ko": "음성 설정",
        "en": "Voice settings"
    },
    "pagebar_rate": {
        "ko": "속도",
        "en": "Speed"
    },
    "pagebar_volume": {
        "ko": "볼륨",
        "en": "Volume"
    },
    # ── 빨간 점(선택 버튼) (2026-09-28) ──
    # 글을 드래그·더블클릭으로 고르면 선택 끝 옆에 뜨는 빨간 점. 문구는 크롬 확장 read-aloud-hrg 의
    # _locales/ko·en/messages.json 에서 그대로 가져왔다(selection_button_title · options_selection_button)
    # 점에 마우스를 올렸을 때의 설명 (selection_button.py)
    "selection_button_title": {
        "ko": "선택한 글 읽기",
        "en": "Read the selected text"
    },
    # 트레이 메뉴 켬/끔 체크 항목 (whisperer.py update_tray_menu)
    "menu_selection_button": {
        "ko": "텍스트 선택 시 읽기 버튼",
        "en": "Read button on selected text"
    },
    # ── 주 언어가 아닌 문장 번역 (2026-09-29, translation.py) ──
    # 설정 창 "일반" 체크 (whisperer.py show_tts_settings_dialog)
    "label_translate_foreign": {
        "ko": "주 언어가 아닌 문장은 번역해서 읽기",
        "en": "Translate sentences not in the voice language before reading"
    },
    # 설정 창 "일반" 체크 — 번역된 조각은 원문 위 막에 번역문을 쓴다 (whisperer.py translation_overlay_enabled)
    "label_translate_overlay": {
        "ko": "번역문을 원문 위에 막으로 표시",
        "en": "Show the translation over the original text"
    },
    # 번역 실패로 읽기를 멈췄을 때의 경고 창 (whisperer.py _notify_segment_failed). {0} = 실패 이유
    "translate_failed_title": {
        "ko": "번역 실패",
        "en": "Translation failed"
    },
    "translate_failed_body": {
        "ko": "문장을 번역하지 못해 읽기를 멈췄습니다.\n\n{0}",
        "en": "Reading stopped because a sentence could not be translated.\n\n{0}"
    },
    # ── 인증 창 — API 키 세 개 (2026-09-29 두 개 · 2026-11-18 OpenAI 키 칸, 칸마다 한 줄 설명 — 리규형님 초안 승인) ──
    "auth_title": {
        "ko": "API 키 설정",
        "en": "API Keys"
    },
    # 맨 위 공급자 고르기(2026-11-18 리규형님 — Paseo 처럼 읽기·번역 공급자를 고르고, 고른 공급자의 칸·설명만 보인다)
    "auth_tts_provider": {
        "ko": "읽기 공급자",
        "en": "Reading provider"
    },
    "auth_translate_provider": {
        "ko": "번역 공급자",
        "en": "Translation provider"
    },
    "provider_google": {
        "ko": "Google",
        "en": "Google"
    },
    "provider_gemini": {
        "ko": "Google (Gemini)",
        "en": "Google (Gemini)"
    },
    "provider_openai": {
        "ko": "OpenAI",
        "en": "OpenAI"
    },
    "provider_claude": {
        "ko": "Claude",
        "en": "Claude"
    },
    # 맨 아래 "키 만드는 곳" — 보이는 칸의 줄만
    "auth_where_title": {
        "ko": "키 만드는 곳",
        "en": "Where to create keys"
    },
    "auth_where_google": {
        "ko": "· Google 키: https://console.cloud.google.com/apis/credentials",
        "en": "· Google key: https://console.cloud.google.com/apis/credentials"
    },
    "auth_where_google_two": {
        "ko": "· Google 두 키: https://console.cloud.google.com/apis/credentials (두 키는 서로 달라야 합니다)",
        "en": "· Both Google keys: https://console.cloud.google.com/apis/credentials (the two keys must differ)"
    },
    "auth_where_openai": {
        "ko": "· OpenAI 키: https://platform.openai.com/api-keys",
        "en": "· OpenAI key: https://platform.openai.com/api-keys"
    },
    "auth_where_anthropic": {
        "ko": "· Claude 키: https://console.anthropic.com/settings/keys",
        "en": "· Claude key: https://console.anthropic.com/settings/keys"
    },
    "auth_tts_key": {
        "ko": "Google TTS 키 (필수)",
        "en": "Google TTS key (required)"
    },
    "auth_tts_note": {
        "ko": "기본 목소리(Zephyr 등)로 읽을 때 씁니다 · Cloud Text-to-Speech API 를 허용한 키",
        "en": "Used to read with the default voices (Zephyr etc.) · a key allowed to use the Cloud Text-to-Speech API"
    },
    "auth_gemini_key": {
        "ko": "Gemini 키 (선택)",
        "en": "Gemini key (optional)"
    },
    "auth_gemini_note": {
        "ko": "한글이 없는 문장을 번역할 때 씁니다 · 비우면 그런 문장에서 읽기를 멈추고 알립니다",
        "en": "Used to translate sentences without Korean · if empty, reading stops at such a sentence with a notice"
    },
    "auth_openai_key": {
        "ko": "OpenAI 키 (선택)",
        "en": "OpenAI key (optional)"
    },
    "auth_openai_key_required": {
        "ko": "OpenAI 키 (필수)",
        "en": "OpenAI key (required)"
    },
    "auth_openai_note": {   # 읽기 공급자가 OpenAI
        "ko": "목소리 \"노을\"로 읽을 때 씁니다(크롬 확장의 노을 읽기 포함)",
        "en": "Used to read with the \"Noeul\" voice (including the Chrome extension's Noeul reading)"
    },
    "auth_openai_note_translate": {   # 번역 공급자만 OpenAI
        "ko": "한글이 없는 문장을 번역할 때 씁니다 · 비우면 그런 문장에서 읽기를 멈추고 알립니다",
        "en": "Used to translate sentences without Korean · if empty, reading stops at such a sentence with a notice"
    },
    "auth_openai_note_both": {   # 읽기·번역 모두 OpenAI
        "ko": "목소리 \"노을\"로 읽을 때와 한글이 없는 문장을 번역할 때 씁니다(크롬 확장의 노을 읽기 포함)",
        "en": "Used to read with the \"Noeul\" voice and to translate sentences without Korean (including the Chrome extension's Noeul reading)"
    },
    "auth_openai_key_failed": {
        "ko": "OpenAI 키 확인 실패: {0}",
        "en": "OpenAI key check failed: {0}"
    },
    "auth_need_openai_key": {
        "ko": "OpenAI 키를 넣어 주세요.",
        "en": "Enter the OpenAI key."
    },
    "auth_anthropic_key": {
        "ko": "Claude 키 (선택)",
        "en": "Claude key (optional)"
    },
    "auth_anthropic_note": {
        "ko": "한글이 없는 문장을 번역할 때 씁니다 · 비우면 그런 문장에서 읽기를 멈추고 알립니다",
        "en": "Used to translate sentences without Korean · if empty, reading stops at such a sentence with a notice"
    },
    "auth_anthropic_key_failed": {
        "ko": "Claude 키 확인 실패: {0}",
        "en": "Claude key check failed: {0}"
    },
    "auth_show_keys": {
        "ko": "키 보이기",
        "en": "Show keys"
    },
    "auth_need_tts_key": {
        "ko": "TTS 키를 넣어 주세요.",
        "en": "Enter the TTS key."
    },
    "auth_checking": {
        "ko": "키 확인 중…",
        "en": "Checking keys…"
    },
    "auth_tts_key_failed": {
        "ko": "TTS 키 확인 실패: {0}",
        "en": "TTS key check failed: {0}"
    },
    "auth_gemini_key_failed": {
        "ko": "Gemini 키 확인 실패: {0}",
        "en": "Gemini key check failed: {0}"
    },
    "auth_error": {
        "ko": "오류: {0}",
        "en": "Error: {0}"
    },
    "auth_saved": {
        "ko": "✓ API 키 설정이 완료되었습니다.",
        "en": "✓ API keys saved."
    },
    # 따라 읽기 창(2026-10-28 리규형님 — Paseo 상태바 플러그인 confirmBox 문구를 이 앱에 맞춤: "이 말" → "이 문단", 새로 오는 말 → 글 끝)
    "follow_prompt": {
        "ko": "따라 읽기 할까요?\n이 문단부터 글 끝까지 읽습니다.\n취소하면 이 문단만 읽습니다.",
        "en": "Follow along?\nReads from this paragraph to the end of the text.\nCancel reads only this paragraph."
    },
    "follow_ok": {
        "ko": "따라 읽기",
        "en": "Follow along"
    },
    "follow_only": {
        "ko": "이 말만 읽기",
        "en": "Read this only"
    },
    # ── 읽기 사용량 (2026-11-01 — tts_usage.py, whisperer.show_usage_dialog) ──
    # 설정 창 목소리 칸 "Zephyr · Chirp 3 HD · 100만 자 30달러 (이번 달 PC 앱 12,345자)" — Paseo 설정 문구
    # (client/settingsI18n.ts speechVoicePrice·speechVoiceUsage)와 같은 말, 괄호 안 이름만 이 앱
    "voice_price": {
        "ko": "100만 자 {}달러",
        "en": "${} per 1M chars"
    },
    "voice_usage": {
        "ko": "이번 달 PC 앱 {}자",
        "en": "this month, PC app {} chars"
    },
    # OpenAI 목소리 칸 — 과금 초를 시간으로(12-02 요청 186ff84b). {} = "12분 34초"
    "voice_usage_time": {
        "ko": "이번 달 PC 앱 {}",
        "en": "this month, PC app {}"
    },
    "btn_usage": {
        "ko": "읽기 사용량",
        "en": "Reading Usage"
    },
    # 트레이 오른쪽 메뉴 체크 항목 — 사용량 알약 켬/끔(2026-11-13 리규형님 지시·버튼 "읽기 사용량 표시", 왼쪽 클릭과 같은 일)
    "menu_usage_pill": {
        "ko": "읽기 사용량 표시",
        "en": "Show Reading Usage"
    },
    "usage_title": {
        "ko": "읽기 사용량",
        "en": "Reading Usage"
    },
    "usage_heading": {
        "ko": "이번 달 읽기 사용량 — Google 결제 달 {}",
        "en": "Reading usage this month — Google billing month {}"
    },
    "usage_period": {
        "ko": "{} ~ {}  (Google 결제 달은 미국 태평양 시간으로 나뉩니다)",
        "en": "{} – {}  (Google billing months follow US Pacific time)"
    },
    "usage_col_kind": {
        "ko": "종류",
        "en": "Type"
    },
    "usage_col_paseo": {
        "ko": "Paseo",
        "en": "Paseo"
    },
    "usage_col_app": {
        "ko": "PC 앱",
        "en": "PC app"
    },
    "usage_col_extension": {
        "ko": "크롬 확장",
        "en": "Chrome ext."
    },
    "usage_col_total": {
        "ko": "합계",
        "en": "Total"
    },
    "usage_col_free": {
        "ko": "월 무료분",
        "en": "Free / month"
    },
    "usage_col_left": {
        "ko": "남은 무료분",
        "en": "Free left"
    },
    "usage_left": {
        "ko": "{}자 남음",
        "en": "{} left"
    },
    # 사용량 창 과금 초 줄의 남은 칸 자리 — 어림 금액(12-02, 무료분 없음). {} = "$0.63"
    "usage_time_cost": {
        "ko": "약 {}",
        "en": "about {}"
    },
    "usage_over": {
        "ko": "{}자 넘음 · 약 {}달러",
        "en": "{} over · about ${}"
    },
    "usage_paseo_ok": {
        "ko": "Paseo — PC·서버 합계, 갱신 {}",
        "en": "Paseo — PC and servers, updated {}"
    },
    # 키 기준(2026-11-13 리규형님 버튼 "이 앱이 쓰는 키 몫만" · 키 끝 네 자리는 이 창에만)
    "usage_key_basis": {
        "ko": "이 PC 앱이 지금 쓰는 Google 키 …{} 로 읽은 몫만 셉니다 (다른 키 몫은 빠짐)",
        "en": "Counts only usage on Google key …{} — the key this PC app uses now (other keys left out)"
    },
    # OpenAI 목소리(노을·비서형·낭독형)를 고르면 OpenAI 키 칸 기준(2026-12-02 Claude State Bar 요청 2d72423f)
    "usage_key_basis_openai": {
        "ko": "지금 목소리가 OpenAI 라 이 PC 앱의 OpenAI 키 …{} 로 읽은 몫만 셉니다 (다른 키 몫은 빠짐)",
        "en": "The voice is OpenAI, so this counts only usage on this PC app's OpenAI key …{} (other keys left out)"
    },
    "usage_paseo_ok_key": {
        "ko": "Paseo — PC·서버 중 이 키 몫, 갱신 {}",
        "en": "Paseo — PC and servers on this key, updated {}"
    },
    "usage_paseo_no_keys": {
        "ko": "Paseo — 기록 파일에 키별 칸이 없습니다(갱신 {} — Paseo·크롬 확장 몫이 합계에서 빠짐).",
        "en": "Paseo — the usage file has no per-key counts (updated {} — Paseo and extension left out of the total)."
    },
    "usage_app_note_key": {
        "ko": "PC 앱 — 이 PC 의 BluemingReadAloud 중 이 키 몫(개발 모드·설치본 합계)",
        "en": "PC app — BluemingReadAloud on this PC, this key only (dev run and installed app together)"
    },
    "usage_ext_heading_key": {
        "ko": "크롬 확장 — 브라우저마다 받은 값(키 구분 없음 · 위 표의 확장 몫은 Paseo 가 키별로 나눈 값)",
        "en": "Chrome extension — received per browser (all keys · the table's extension share is Paseo's per-key split)"
    },
    "usage_paseo_stale": {
        "ko": "    못 읽은 서버(지난 값 그대로): {}",
        "en": "    Servers not reached (last values kept): {}"
    },
    "usage_paseo_missing": {
        "ko": "Paseo — 기록 파일이 없습니다. Paseo PC 데몬이 내보내면 보입니다(합계에서 빠짐).",
        "en": "Paseo — no usage file yet; it appears once the Paseo PC daemon exports it (left out of the total)."
    },
    "usage_paseo_broken": {
        "ko": "Paseo — 기록 파일을 읽지 못했습니다(합계에서 빠짐).",
        "en": "Paseo — could not read the usage file (left out of the total)."
    },
    "usage_paseo_other_month": {
        "ko": "Paseo — 아직 이번 달 기록이 없습니다(마지막 {}, 갱신 {} — 합계에서 빠짐).",
        "en": "Paseo — no record for this month yet (last {}, updated {} — left out of the total)."
    },
    "usage_app_note": {
        "ko": "PC 앱 — 이 PC 의 BluemingReadAloud(개발 모드·설치본 합계)",
        "en": "PC app — BluemingReadAloud on this PC (dev run and installed app together)"
    },
    "usage_ext_heading": {
        "ko": "크롬 확장 — 브라우저마다",
        "en": "Chrome extension — per browser"
    },
    "usage_ext_row": {
        "ko": "    {}: {} (받은 때 {})",
        "en": "    {}: {} (received {})"
    },
    "usage_ext_none": {
        "ko": "크롬 확장 — 이번 달 받은 기록이 없습니다.",
        "en": "Chrome extension — nothing received this month."
    },
    "usage_receiver_on": {
        "ko": "    받는 창구 {} 열림",
        "en": "    Receiver {} open"
    },
    "usage_receiver_off": {
        "ko": "    받는 창구를 열지 못했습니다 — 확장 몫을 받을 수 없습니다.",
        "en": "    The receiver could not open — extension usage cannot be received."
    },
    "usage_note": {
        "ko": "세 곳이 스스로 센 값입니다. 이 기능을 넣기 전에 쓴 양은 빠지고, 실제 청구는 Google Cloud 결제 화면이 정본입니다.",
        "en": "Counted by the three apps themselves. Usage before this feature is not included; the Google Cloud billing page is the authority."
    },
    # 12-02 오후(요청 186ff84b) — 글자 수 대신 OpenAI 가 세션마다 알려 주는 과금 초
    "usage_note_openai": {
        "ko": "OpenAI 가 세션마다 알려 준 과금 초를 세 곳이 각자 모은 값입니다(12-02 부터 — 그 전 글자 수는 넣지 않음). "
              "금액은 분당 0.05달러로 계산한 어림값이고, 실제 청구는 OpenAI 결제 화면이 정본입니다.",
        "en": "Billed seconds that OpenAI reports for each session, collected by the three apps (since Dec 2 — earlier character "
              "counts are not included). The amount is an estimate at $0.05 per minute; the OpenAI billing page is the authority."
    },
    # OpenAI 크레딧 줄 — OpenAI 목소리일 때 사용량 창 맨 위(tts_usage.credit_lines). 12-04 Claude State Bar 사전 승인 요청 ebc1abe9
    # (리규형님 "PC앱 사용량칸도 파세오와 동일하게"): ko 는 Paseo client/speechUsageButton.tsx presentation()·creditRange()·resetLines()
    # 의 글자 그대로 — Paseo 가 바꾸면 같이 바꾼다. en 은 이 앱 번역(Paseo 에 영어 없음). 12-03 판은 들여쓴 세 줄이었다.
    # {"gpt-live-1.1"}
    "usage_credit_title": {
        "ko": "읽기 사용량 — {}",
        "en": "Reading usage — {}"
    },
    "usage_credit_title_over": {
        "ko": "읽기 사용량 — 크레딧 넘음",
        "en": "Reading usage — credit exceeded"
    },
    # {키 끝 네 자리}
    "usage_credit_key": {
        "ko": "키 끝 {}",
        "en": "Key ends {}"
    },
    # {"11월 17일"} ~ {"12월 17일"}
    "usage_credit_cycle": {
        "ko": "OpenAI 크레딧 {} ~ {}",
        "en": "OpenAI credit {} – {}"
    },
    # 출발점 주기 — {대시보드 "$16.83"} + {출발점 뒤 노을 과금 시간}
    "usage_credit_detail_anchor": {
        "ko": "대시보드 {} + 노을 {}",
        "en": "Dashboard {} + Noeul {}"
    },
    "usage_credit_detail": {
        "ko": "노을 {}",
        "en": "Noeul {}"
    },
    # 뒤에 usage_credit_when 이 붙는다
    "usage_credit_all": {
        "ko": "모든 기기 합계",
        "en": "All devices"
    },
    "usage_credit_self": {
        "ko": "이 기기 몫만(합계가 아직 없거나 오래됨)",
        "en": "This device only (no total yet, or too old)"
    },
    # {Paseo 합계 파일 시각 "오후 05:30"}
    "usage_credit_when": {
        "ko": " · {} 기준",
        "en": " · as of {}"
    },
    # {한국 날짜 "12월 17일 (목)"} {한국 시각 "오후 5:00"} — 12-04 경계 한국 17일 오후 5시(요청 3129c989, 그 전엔 18일 0시)
    "usage_credit_reset": {
        "ko": "초기화 {} {}",
        "en": "Resets {} {}"
    },
    # {남은 시간} 뒤 · 한국 {17}시
    "usage_credit_left": {
        "ko": "{} 뒤 · 한국 {}시",
        "en": "in {} · {}:00 Korea time"
    },
    "usage_credit_left_dh": {
        "ko": "{}일 {}시간",
        "en": "{}d {}h"
    },
    "usage_credit_left_hm": {
        "ko": "{}시간 {}분",
        "en": "{}h {}m"
    },
    "usage_credit_left_m": {
        "ko": "{}분",
        "en": "{}m"
    },
    "usage_refresh": {
        "ko": "새로고침",
        "en": "Refresh"
    },
    "usage_close": {
        "ko": "닫기",
        "en": "Close"
    },
    # 사용량 알약(usage_pill.py, tts_usage.pill_text) — {종류} {이 앱 키의 세 곳 합계} / {월 무료분}. 넘으면 {합계}·{넘친 글자}·{달러}
    # (2026-11-13 부터 이 앱이 쓰는 키 몫만 — 키가 없으면 키 구분 없이)
    "pill_under": {
        "ko": "{} {} / {}자",
        "en": "{} {} / {} chars"
    },
    "pill_over": {
        "ko": "{} {}자 · {}자 넘음 · 약 {}달러",
        "en": "{} {} chars · {} over · about ${}"
    },
    "pill_plain": {
        "ko": "{} {}자",
        "en": "{} {} chars"
    },
    # 노을 과금 초 — "OpenAI 12분 34초 · 약 $0.63"(12-02 요청 186ff84b · Paseo usagePillText 와 같은 모양, 무료분·빨강 없음)
    "pill_time": {
        "ko": "{} {} · 약 {}",
        "en": "{} {} · about {}"
    },
    "pill_no_paseo": {
        "ko": " · Paseo 빠짐",
        "en": " · without Paseo"
    }
}

# 메시지 가져오기 함수
def get_message(key, *args, language="ko"):
    """
    주어진 키와 언어에 해당하는 메시지를 가져옵니다.
    필요한 경우 형식 지정자를 사용해 추가 인자를 적용합니다.
    """
    try:
        # 언어별 메시지 확인 (ko, en 키 아래에 있는 경우)
        if key in messages[language]:
            msg = messages[language][key]
            if args:
                return msg.format(*args)
            return msg
        # 메뉴 항목 같은 최상위 수준 메시지 확인
        elif key in messages:
            msg = messages[key][language]
            if args:
                return msg.format(*args)
            return msg
        else:
            # 언어별 메시지나 최상위 메시지에 없는 경우 영어 메시지 확인
            if key in messages["en"]:
                msg = messages["en"][key]
                if args:
                    return msg.format(*args)
                return msg
            return f"[Missing message: {key}]"
    except (KeyError, IndexError):
        return f"[Missing message: {key}]"
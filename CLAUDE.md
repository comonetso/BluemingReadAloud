# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

**BluemingReadAloud** — a Windows tray app that reads selected text aloud with Google Cloud Text-to-Speech
(or, since 2026-11-18, OpenAI's GPT-Live — voices noeul, and since 2026-12-02 also ko_assistant "비서형" / ko_narrator
"낭독형"; the reading provider is chosen in the auth dialog).
It started as "Yeogiaen STT Typer" (speech-to-text + TTS). Speech-to-text has been removed; the app is TTS-only.
The target behavior follows the Chrome extension `F:\workspace\EtcProject\ChromeExtentions\read-aloud-hrg`.

Governance rules (Korean) are in `AGENTS.md`. Past session logs are in `docs/session_logs/`.

## Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run in development mode (console output; PYTHONUTF8=1 avoids Korean encoding errors)
python -u whisperer.py

# Build the exe (the bare `pyinstaller` command is NOT on PATH on this PC)
python -m PyInstaller BluemingReadAloud.spec --noconfirm
# -> dist/BluemingReadAloud.exe (uac_admin=True: UAC prompt on launch)
```

- `*.spec` is git-ignored (`.gitignore`), so `BluemingReadAloud.spec` is a local file only.
  The old specs (`Yeogiaen_WhisperTyper.spec`, `Yeogiaen_STT_Typer*.spec`) are kept on disk until the user decides to remove them.
- Unit tests: `python -m unittest discover -s tests` (engine, text splitting, whisperer glue extracted by AST —
  the tests never import `whisperer.py`; `tests/test_whisperer_selection.py` extracts the mouse hook and the
  browser / Telegram checks the same way; `tests/test_tts_usage.py` covers the billing month, counting, the extension
  records, Paseo's file and a real receiver on a random port; `tests/test_noeul_live.py` / `tests/test_noeul_streaming.py`
  cover the noeul reader on a fake socket, the extension route, the play-as-it-arrives engine and the provider glue;
  `tests/test_noeul_stream_route.py` covers the extension streaming route (widening, slot order, jobs, a real receiver);
  `test_noeul_streaming.py` imports `test_noeul_live`, so pick noeul tests with `discover -s tests -p "test_noeul*.py"`,
  not by module name;
  `tests/test_translation.py` covers the three translators). Verification order used in this project:
  edit → `py_compile` → unit tests → dev run → user checks it for real → build (only after the user says it passed).
- Check build success by the output file timestamp too, not only the exit code
  (`cmd > log 2>&1; echo ...` returns the exit code of `echo`).

## Architecture Overview

### Core Files

- **whisperer.py** — the main app (the name is historical; renaming is a pending user decision).
  Tray, global hotkey, global mouse hook for the red dot, TTS glue, settings, dialogs.
- **selection_button.py** — the red dot shown next to a selection (port of the extension's `js/selection-button.js`):
  `SelectionGestureDetector` (pure drag / double-click logic) and `SelectionButton` (the dot window).
- **bottom_bar.py** / **reader_window.py** — bottom playback bar and reader window (highlighter fallback).
- **source_highlight.py** — highlighter painted directly over the original text in the foreground app
  (UI Automation on its own thread + a click-through overlay). Optional: if it fails to import, the app falls back
  to the reader window. Contract: `SourceHighlighter(root)`, `begin(source_text, segments, on_result)`,
  `highlight(idx, caption=None)` (caption = translated text → drawn as a caption box instead of yellow),
  `notify_scroll()`, `end()`, `destroy()`, `active`, and one-shot queries answered later on the Tk main thread:
  `query_selection_end(on_done)`, `query_page_scheme(on_done)` (`"https"`, `"chrome-extension"`, … or `None`),
  `query_telegram_selected(x, y, on_done, right_click=None)` (`True` / `"menu"` / `False`, `None` on failure;
  `right_click` = last right-click spot `(rx, ry)`, also checked),
  `query_follow_text(on_done)` (follow-read window, 2026-10-28 — see below; result dict or `None`).
  `begin(..., area=(id, "para"|"all"))` paints over the range that query kept instead of the current selection
  (`follow_lost` if another follow query replaced it).
- **follow_dialog.py** — the follow-read window (2026-10-28 user request, Paseo plugin `client/web.ts confirmBox` look):
  "따라 읽기 할까요?" with [이 말만 읽기] [따라 읽기]. Enter = follow (default), outside click = this paragraph only,
  Esc = read nothing (user decision), foreground change = read nothing (app choice), centered on the foreground monitor.
  Never takes focus (NOACTIVATE + `ShowWindow(SW_SHOWNOACTIVATE)`, like the red dot) — Enter/Esc come from the key hook.
- **tts_engine.py** / **readaloud_text.py** — playback engine and text splitting (tests in `tests/`).
- **spoken_text.py** — the text actually sent to the voice (tables → sentences, brackets, paths, symbols, Korean numbers).
  A line-by-line port of the Paseo status bar plugin's `server/presentation/spokenText.ts`
  (`F:\workspace\EtcProject\VsCodeExtentions\claudeContextBar\paseo-plugins\claude-state-bar`) — user decision 2026-10-28:
  Paseo plugin, this app and the Chrome extension must read the same text the same way, so follow that file when it changes.
  `tests/test_spoken_text.py` holds that repo's test expectations unchanged (95 + 10 cases; `test_case_count` checks the
  number against that repo's `check(` lines). **Line-end pause** (2026-10-28 user decision "all three pause at line ends",
  that file's `LINE_NEEDS_PERIOD`): the last step adds "." after a line that is followed by another line and does not end
  in a space or punctuation (`- 사과\n- 배` → `사과.\n배`). The last line of a paragraph gets none (playback stops there anyway).
  `spoken_unicode.py` is generated (`node tools/gen_spoken_unicode.cjs > spoken_unicode.py`) — Python `re` has no `\p{...}`.
  **Dictionary reading** (2026-10-28 user decision, a port of the Chrome extension's `js/spoken-text.js` 287–380
  `speakNames`…`capitalRuns` → `_speak_names`…`_capital_runs`): `make_spoken_text(text, lang, words)` with the word list
  turns upper-case words into words the voice can say (`README` → `read me`, `TODO` → `to do`, `IN_PROGRESS` →
  `in progress`); runs that cannot be split into words (`SSH`, `API`, `HTTP`) stay and are spelled. Korean / English voices
  only (`(ko|en)(?![a-z])`); without words the result is the Paseo plugin's. The list `data/english-words.js` is the same
  file as the extension's `js/english-words.js` ({word: SCOWL rank}, `readaloud_text.load_english_words`).
  `DICT_CASES` in the tests are the extension's own results (122 inputs × ko/en = 244 matched character by character via node).
  `PASEO_DICT_CASES` = the Paseo plugin's dictionary cases (it ported the same functions the same day).
- **tts_usage.py** — this month's reading usage and the billing bridge (2026-11-01 user instruction via the Claude State Bar
  conversation, peer_mail 188410e0): Paseo, this app and the Chrome extension share one Google billing account's free tier
  (Chirp 3 HD 1M chars/month, then $30 per 1M; WaveNet 4M free, $4 per 1M), so the user wants the three totals in one place
  to know when to switch Zephyr → WaveNet A. Counting = the Paseo rules (`server/presentation/tts.ts countUsage`): every
  successful request's sent `text` or `markup` length in code points (spaces, line breaks, pause tags included; a markup
  rejected with 400 is not counted, the plain retry is), preview included. Kind keys `chirp3hd` / `wavenet` (other voices:
  type name lower-case). **GPT-Live** (2026-12-02, Claude State Bar request peer_mail 186ff84b — billed by session time, so
  characters say nothing about cost): kind `openaiSec` = the billed seconds OpenAI reports per session
  (`session.usage.updated` / `session.closed` `usage.active_seconds`, else `seconds` — cumulative, the newest replaces; the
  `session.closed` value after `session.close`, else the last one; retried connections count too; 0 is not written; kept with
  up to 3 decimals). The old character kind `openai` (11-18 → 12-02) is no longer added to and is hidden on screen
  (`HIDDEN_KINDS`), old values kept. Kind names = lower-case letters/digits **or exactly `openaiSec`** (`_KIND_RE` — it used
  to be lower-case only, and one `openaiSec` cell made the whole record, this app's file or Paseo's `keys`, unreadable;
  other upper-case names are still refused, the extension rule of 11-01). Month = Google billing month in US Pacific time (`billing_month` — DST rule written out, Windows
  Python has no tzdata; tests hold node `Intl` results). File `%APPDATA%\BluemingReadAloud\tts-usage.json`
  `{"v":1,"months":{"2026-11":{"chirp3hd":N,"wavenet":N}}}`, 13 months, temp file + rename — shared by the dev run and the
  installed app (same key). **Per-key cells** (2026-11-12, Claude State Bar request peer_mail bf23afd1 — Paseo counts per
  Google key from that day): `"keys":{"<id>":{"tail":"<last 4>","months":{…}}}` next to `months` (kept as is). id = the key
  (trimmed) UTF-8 sha256, first 12 hex (`key_mark` = Paseo `usageKeyMark`); the key itself is never written. Each counted
  request adds the same number to the cell of the key whose client sent it (`google_tts_key_mark`, set with the client in
  `init_tts_client`; a reading / preview keeps the key it started with). A file without `keys` (old build) gets them on the
  first count or when the client is made (`UsageCounter.adopt_keys`), moving **this month only** to the current key —
  Paseo reads only `keys` when present (`keyedMonthCounts`), so not moving would drop this month's earlier share. Each key
  cell keeps its own latest 13 months (Paseo `pruneMonths`). An old installed build rewrites the file without `keys`; the
  next count by a new build moves this month again. **Key basis** (2026-11-13 user decision — the user moved Paseo to
  another Google key, and the pill, summing every key, showed 1,002,379 chars "over the free tier" while this app's key had
  917,476): the pill and the usage window count **only the key this app uses now** (`_usage_summary` →
  `summarize(..., key_id)`). This app's share = that key's cell (`UsageCounter.month_counts(key=…)`; a file without `keys`
  → this month's total, as `_adopt_keys` would move it, nothing written); Paseo's share = `keys[id].paseo` in Paseo's file;
  the extension share = `keys[id].sources["크롬 확장"]` there (Paseo's split — user decision "follow Paseo": the extension
  sends no key yet, so Paseo files it under the PC key; it shows up when Paseo's file is next written). Paseo's file
  without `keys` (or any key cell malformed) → Paseo and extension unknown, " · Paseo 빠짐" — never filled with the all-key
  `total`; key absent from `keys` → 0. No key in this app → the old all-key sum. Other keys are not shown; the key's last
  four characters appear only in the usage window (user decision). The labels `PASEO_APP_LABEL` / `PASEO_EXT_LABEL` are
  Paseo's (asked to confirm: peer_mail a0f0861c). Paseo's share = `~/.paseo/claude-state-bar/tts-usage-all.json` written by the Paseo PC daemon
  every 5 min (PC + three servers + staff daemons; read only, `state` ok / missing / broken / other_month). The extension's
  share arrives at **`UsageReceiver` — HTTP on 127.0.0.1:51888 TCP** (same number as the single-instance UDP socket; TCP does
  not clash), `POST /v1/tts-usage` `{"v":1,"source":"<install id>","label":"Aside","months":{…}}`, accepted only when
  `Origin` starts with `chrome-extension://` (a web page cannot fake it), 16 KB max, each source's record replaced whole
  (`%APPDATA%\BluemingReadAloud\tts-usage-extension.json`, at most 20 sources); `GET /v1/health`. A body may also carry
  `keys` (same shape as above, 2026-11-12) → kept as `sources[source].keys`; missing / `null` = no keys (Paseo counts that
  source under the PC key); a wrong shape rejects the whole body (reason `keys`), like `months`. Spec agreed with the
  extension conversation (peer_mail 423b8e9a). `summarize()` → rows for the usage window.
- **usage_pill.py** — the usage pill (2026-11-01 user request "I want to monitor it — money is going out"): **tray icon
  left click** toggles it (a hidden `default=True, visible=False` pystray item), and since 2026-11-13 also the right-click
  check item "읽기 사용량 표시" / "Show Reading Usage" (user request; `toggle_usage_pill` rebuilds the menu so the check
  follows a left-click toggle too); the on/off state is saved as `usage_pill_visible`. Text = the selected voice kind's three-place total **for this app's
  key** (Key basis above) "Chirp 3 HD 917,476 / 1,000,000자" — no key shown on the pill —, red with chars over + dollars
  once over the free tier, " · Paseo 빠짐" when Paseo's file is not this month's or has no per-key counts
  (`summary["paseo_known"]`, `tts_usage.pill_text`). **OpenAI voice** (2026-12-02, peer_mail 2d72423f · 186ff84b): the pill
  and the usage window use the **OpenAI key's cell** (`_usage_summary` → `key_provider` / `key_tail`, `OPENAI_SHOWN_KINDS`)
  and show billed time + money "OpenAI 12분 34초 · 약 $0.63" (`live_duration_text` / `live_cost_text` = Paseo
  `liveDurationText` / `liveCostText`, rounding checked against node; no free tier, never red). Paseo's own pill shows the same
  number with the label "gpt-live-1.1" — whether to match the label is the user's call. Draggable (system drag threshold), the dropped spot is kept as
  `usage_pill_position` and clamped into the work area (`pill_position`); a click opens `show_usage_dialog` **right above
  the pill**, right edges aligned, below it if there is no room (`popup_position` — user screenshot 2026-11-01; it used to
  open on another monitor). The settings-dialog button opens it centred on the settings dialog's monitor. Window built like
  the red dot (NOACTIVATE + TOOLWINDOW, `SW_SHOWNOACTIVATE`, no `-alpha`), round ends via `CreateRoundRectRgn`. Refresh: at
  once on "usage_changed" (this app counted / the receiver accepted), and every `USAGE_TICK_MS` = 5 s while the pill or the
  usage window is open (the usage window redraws only when its data changed). The receiver logs each rejection reason once
  per run (`[사용량] 크롬 확장 기록 거절: origin_missing|origin_other|json|source|months|size|path|…`).
- **noeul_live.py** — OpenAI GPT-Live reading. Voices (2026-12-02, Claude State Bar request peer_mail 2d72423f — Paseo did
  it first, the user picked them from samples): **noeul** (`LIVE_VOICE`, the only built-in Korean voice) plus two voices made
  from a description and stored in the OpenAI organisation, so only that organisation's key can use them (this app's OpenAI
  key = the Paseo daemons' key, sha256 `d815a191…`, checked 12-02): `ko_assistant` "비서형" / `ko_narrator` "낭독형"
  (`CUSTOM_VOICES` = id + the exact description). `live_session(voice, lang)`: a made voice is sent as `{"id": …}` and its
  description + one space goes in front of the reading instructions (Paseo `OPENAI_CUSTOM_VOICES`). Until 12-02 it was noeul
  only (11-18 user decision). Live model `gpt-live-1.1` (12-02; `gpt-live-1` before) over a websocket (`wss://api.openai.com/v1/live/sessions`, key in the
  Authorization header; `LiveSocket` = a minimal client on the standard library, no new package). Order, prompts and values
  follow the Paseo plugin's `server/presentation/tts.ts liveRead` (11-18 version): `session.start` → input silence every
  0.1 s → the text via `session.instructions.append`; end = 1.5 s quiet after real sound (0.3 s once the transcript covered
  the source); a new connection when there is no sound within 7 s or the transcript's first three characters differ from a
  Hangul start (3 tries, 30 s to start); whole limit max(90 s, chars × 0.3 s + 30 s); at most 12 connections at once
  (`LIVE_SESSIONS_MAX`). Billed per connected second ($0.05/min), so a cancelled request closes its connection within 0.1 s.
  Two users: `read_noeul(..., sink=)` for this app's own reading (PCM handed over as it arrives; no retry once something was
  handed over) and `handle_extension_request` for the Chrome extension route (`POST /v1/tts/noeul` on 127.0.0.1:51888 —
  a browser cannot put a header on a websocket; peer_mail 91cd11f0 · 090a8be2; returns a whole WAV).
  **Billed seconds** (2026-12-02, peer_mail 186ff84b): `read_noeul(on_billed=)` reports each connection's billed seconds once
  (`_take_usage` / `_close_session`) — after `session.close` a separate thread (`run_closer`, default `_start_closer`)
  waits up to `CLOSE_DELAY_S` = 3 s for `session.closed`, then closes the socket, so reading is not delayed (measured 12-02:
  connection 5.7 s, sound 3.6 s, billed 4.0 s, `session.closed` 0.7 s after the read returned). This app's own reading and
  preview → `openaiSec` in this app's file (`_count_noeul_seconds`); the extension routes → `ExtensionReports.add_relay_seconds`
  = an own source `pc-app-noeul-relay` ("PC 앱 노을 대신 읽기") inside `tts-usage-extension.json`, which Paseo sums as the
  "크롬 확장" share (`_count_relay_seconds`; the extension stopped counting noeul characters; the extension cannot use that
  source name). **Voice field** (2026-12-02, peer_mail 6a64cf73 · extension notice 72497236): both routes read the body's
  `voice` = `"noeul"` / `"ko_assistant"` / `"ko_narrator"` (`extension_voice`; missing or unknown → noeul, never refused).
  Key = the auth dialog's OpenAI key (`openai_api_key`) for both — **never Paseo's key file** (user decision 2026-11-18:
  do not read another repository's file; the extension was told, peer_mail 557092cb). Errors → `STATUS` / `MESSAGES`
  (`no_key` 503, `ip_not_authorized` 401, …). `check_openai_key` = `GET /v1/models` (free) on Save. Logs keep lengths only.
  **Streaming route for the extension** (2026-11-18, extension request peer_mail 20321079, pre-approved by the user there —
  the old route's first sound was 3–4× later than this app's: 76 chars → 17.5 s): `ExtensionStreams`.
  `POST /v1/tts/noeul/stream` `{"v":1,"text","lang","rate","voice"}` → `{"ok":true,"id"}` + `X-Usage-Key`, and the paragraph
  is made at once with this app's play-as-it-arrives engine (`make_noeul_synthesize(key, on_billed=).stream(..., lang=,
  group=, live_voice=)` — billed seconds go to the extension share, see above). `GET …/stream/<id>` (audio element, `crossOrigin="anonymous"`) streams a WAV of unknown
  length (RIFF/data sizes 0xFFFFFFFF) at 48 kHz stereo once the start-gather (`stream_start_sec`) is in — Chrome starts after
  ~250 KB (extension measurement: 24 kHz mono = 5.2 s, 48 kHz stereo = 1.3 s), so `StreamWidener` doubles the rate
  (midpoints between samples, not plain repeats) and the channels. One GET per id; a closed connection cancels within ~0.2 s;
  `GET …/<id>/result` → `done:true` only after the last byte was sent; `DELETE …/<id>` cancels. Jobs never opened are dropped
  after `STREAM_KEEP_S` = 10 min, finished results are kept 10 min (Claude's value — the extension left it to this side; made
  audio costs memory only). Origin: the POST (it creates billed work) takes `chrome-extension://` only; the stream GET, result
  GET and DELETE also take a missing / `"null"` Origin — the extension's audio element sends **no** Origin (extension
  measurement, correction peer_mail 46919744: it has all-site permissions, so Chrome skips the origin check) — and are guarded
  by the unguessable one-time id; another web origin is refused there (`_stream_id_origin_ok`). Access-Control-Allow-Origin is
  added only when an extension Origin came (playback works without it; the audio element still needs
  `crossOrigin="anonymous"`). OPTIONS answered. The connection slots became an ordered
  queue (`_Slots`, ticket = (job group, piece index)) so the paragraph handed over first gets slots first; this app's own
  reading queues in arrival order. Measured 11-18 (dev run, 52 chars): first byte 3.5 s, 250 KB at 3.9 s, 6.4 s of sound in
  6.7 s. The old `POST /v1/tts/noeul` stays.
- **translation.py** — translate sentences that are not in the voice language (2026-09-29). Rules are in its header.
  Voices are Korean only, so "primary language" = Hangul. **Providers** (2026-11-18 user decision, Paseo `speech.ts` /
  `translate.ts`): `google` = Gemini `gemini-3.5-flash-lite`, `openai` = `gpt-4.1-mini` (chat completions, temperature 0),
  `anthropic` = `claude-haiku-5-5` (messages API, `anthropic-version 2023-06-01`, max_tokens 128000, no temperature,
  5 sentences per request in parallel) — `make_translator(provider, …)`; no key → `MissingTranslator` (reading stops at that
  paragraph with a "key not set" box). A refusal or a malformed reply is sent once more (`_Retry`); a reply that contains
  the key is not resent. Request limit `TIMEOUT` = 10 s (2026-11-18 user decision, = Paseo `REQUEST_TIMEOUT_MS`); the
  Save-time key check limit `KEY_CHECK_TIMEOUT` = 3 s is separate.
- **messages.py** — Korean/English UI strings. Add every user-facing message to both `ko` and `en`.
  Keep the nested `messages["ko"]` / `messages["en"]` blocks: `get_message()` indexes them first,
  and removing them turns every message into "[Missing message]".

### TTS Pipeline (whisperer.py)

1. **Entry points** — global hotkey (pynput listener `on_press`), red dot click (`_on_selection_button_click`).
   The floating icon was removed on 2026-09-28 (user decision); the red dot replaces it. The tray has no play/stop item.
   **Browsers**: when "Disable in Browsers" is on (default) and the foreground window belongs to `Aside.exe`,
   `whale.exe` or `chrome.exe` (case-insensitive), the app asks the page's URL scheme (`_unless_web_page` →
   `SourceHighlighter.query_page_scheme`: from the focus up to the first Document element, whose Value is the page URL in
   Chromium — measured 2026-10-23; a focused link's own Value is the link target, so only the Document's Value counts).
   On a normal web page (`http`/`https`) the red dot is not shown and the hotkey starts no new reading (the Chrome
   extension handles it); the hotkey still stops a reading in progress there (no Ctrl+C is sent). Pages the extension
   cannot run on (new tab = `chrome-extension`, settings, local files) and an **unknown** scheme (slow call, focus outside
   the page such as the tab strip, no UIA) behave like any other app (user decision 2026-10-23). Only the scheme is kept or
   logged, never the host. Aside sometimes takes ~2.4 s on one call → the 1 s limit gives "unknown" → the app acts.
   `msedgewebview2.exe` (web views inside other apps) is not a browser. The exe check (`_foreground_exe_name`:
   GetForegroundWindow → GetWindowThreadProcessId → OpenProcess(QUERY_LIMITED) → QueryFullProcessImageNameW) runs on
   the Tk main thread only (`_handle_selection_button_msg`, start of `read_selected_text`), never in a hook callback.
2. **`read_selected_text()`** — releases modifier keys, backs up the clipboard, **clears it**,
   sends Ctrl+C, reads the clipboard as soon as text arrives (`_wait_clipboard_text`, at most 0.5 s). Three-way branch:
   selection → hide the red dot + `_speak_or_ask_follow()`; no selection + playing → `stop_tts()`;
   no selection + idle → **nothing** (user decision 2026-09-28). The clipboard is restored when nothing was selected.
   From the red dot (`from_selection_button=True`) an empty selection never stops playback (the extension's dot only reads).
   **Follow-read window** (2026-10-28 user decisions): if the copied text is one paragraph (`split_paragraphs` = 1), the app
   asks `SourceHighlighter.query_follow_text` (UIA thread): paragraph around the selection + the text below it, fetched for
   at most `FOLLOW_FETCH_S` = 1 s (user decision). Chromium (`FrameworkId` "Chrome" — measured in Aside/Whale) uses UIA
   paragraph units (block, `<br>` line, list item) and walks down with `Move` (stops on 0 / no progress / repeated text —
   Aside repeated the last block thousands of times when the end point was stretched instead); other apps (Notepad) use
   blank lines (line walk) and 2000-character end-point steps. No `DocumentRange`.
   **Where Chromium stops** (2026-10-29 user decision "end of the conversation area + skip icon names and times"): in a chat
   screen the walk went on past the last message into icon names, the toolbar, the input box and Claude's "Routines" side
   panel (measured: Claude page in Aside, Jandi). UIA shows no area boundary (Jandi = one scroll box for the whole window),
   so each block is judged by position (`follow_block_verdict`): stop when any rectangle — the 1 px one included, it marks
   the next block's start — lies wholly above the chosen paragraph's top (`stop_above`), or when its glyph rectangles do not
   overlap the chosen paragraph horizontally (`stop_aside`); a block with no rectangles (off screen) is not judged by
   position. Then a block without Hangul whose text is at most `FOLLOW_SKIP_SHORT` = 8 characters without spaces is skipped
   (icon names, "4:40 PM"; short English messages such as "OK" too). Result keys `stop` / `skipped`, shown in the
   `[따라 읽기]` console line. Known limits: an input box right below the chosen paragraph is read; two-column text stops at
   the end of the first column. The Chrome extension was asked to apply the same rule its own way (peer_mail d65b007f).
   If the selection lies inside that
   paragraph → the window; choice → `speak_text(all or para, hl_area=(id, ...))` (web blocks joined with blank lines).
   Otherwise (several paragraphs, no TextPattern e.g. Telegram, unknown) → `speak_text(clipboard text)` as before.
3. **`speak_text()`** — `readaloud_text.split_paragraphs_for_reading()` (2026-10-28, Paseo plugin rules): paragraphs =
   blocks separated by blank lines; each paragraph → `spoken_text.make_spoken_text` → pieces of at most 2000 UTF-8 bytes
   cut at sentence boundaries (`split_input`, port of `tts.ts splitInput`). Every piece carries `para` (paragraph number) and
   the **paragraph's** source offsets. Pieces start playing one by one (the plugin waits for a whole paragraph; measured
   2026-10-28: one 2000-byte request takes ~13 s, so a long paragraph would delay the first sound). The old per-line split
   (`split_for_reading`, Chrome extension port) is kept but no longer used. Then it stops the previous reading
   and starts a new `tts_engine.TtsSession`. Right before `session.start()` it calls `_begin_source_highlight()`
   → `SourceHighlighter.begin(source_text, segments, on_result)` while the selection is still alive. Sound never waits
   for that result.
   **Translation** (setting `translate_enabled`, default on — user decisions 2026-09-29): a sentence with **no Hangul at
   all** is translated to Korean by the chosen translation provider (Gemini / OpenAI / Claude — translation.py) before
   synthesis; Korean sentences with English terms stay as they are. A paragraph with such a sentence
   (`keep_whole=translation.plan`) stays one piece with its raw text (URLs masked as "URL" so addresses never go to the
   translator) → `translation.mark_for_translation` →
   `make_translating_synthesize` wraps `synthesize`: translate → `spoken_text.make_spoken_text` → TTS (a translated text
   over 2000 bytes is split inside `make_google_synthesize`). Request limit 10 s (2026-11-18 user decision, = Paseo; it was
   3 s from 2026-09-29 — Gemini measured 0.87–1.55 s, Claude 2–3 s on 11-18). A failed translation raises `tts_engine.SegmentFailed` →
   reading **stops at that segment's turn** and a warning box appears (`segment_failed` event → `_notify_segment_failed`).
4. **`tts_engine.TtsSession`** — one object per reading. Thread `tts-producer` synthesizes up to 2 segments ahead
   (`PREFETCH_AHEAD`) with Google Cloud TTS v1 (`make_google_synthesize`, LINEAR16 24 kHz, synthesized at 1.0);
   thread `tts-player` writes 0.1 s blocks to one `sd.OutputStream` (gapless) and applies the speed while playing
   (WSOLA — `set_rate` takes effect from the next block). Recent results are reused
   (2-entry cache, like the extension's `js/tts-engines.js:385-407`). Volume is always 1.0 (user decision 2026-10-24 —
   the volume slider was removed; loudness is the Windows volume).
   **Voice / requests** (2026-10-28, Paseo `tts.ts`): default voice `ko-KR-Chirp3-HD-Zephyr` (was Callirrhoe; a saved
   voice is kept). Korean Chirp3-HD asks for pauses with markup first and falls back to plain text **only on HTTP 400**
   (auth, quota, timeout fail at once). LINEAR16 stays (the player writes samples itself; the plugin uses MP3).
   **OpenAI noeul** (2026-11-18, reading provider `openai`): voices `tts_engine.OPENAI_VOICES` = `ko-KR-OpenAI-noeul`
   (`NOEUL_VOICE`, default) / `ko-KR-OpenAI-ko_assistant` / `ko-KR-OpenAI-ko_narrator` (2026-12-02; saved names — language /
   type checks read ko-KR / OpenAI; `is_openai_voice` = type "OpenAI", `openai_live_voice` = the last part, passed as
   `make_noeul_synthesize(voice=)`). A noeul paragraph is not cut at 2000 bytes
   (`split_paragraphs_for_reading(..., streaming=True)`); `make_noeul_synthesize(...).stream` plans its pieces once when the
   paragraph opens — `readaloud_text.stream_pieces_growing` (first piece ≤ 45 chars, cut at a comma, then growing pieces)
   and `stream_start_sec` (sound gathered before playing starts) — a port of Paseo `tts.ts:595-641` (checked against
   Paseo's own function via node: 506 inputs, 0 mismatches). Up to 8 connections per paragraph; PCM plays **as it
   arrives** (`GrowingAudio`: an empty read means "not yet", not "done" — the player used to treat an empty block as the
   end of a piece; `_StreamingStretcher` does not flush on a receive gap); moving / stopping cancels the open connections.
   Usage = OpenAI's billed seconds per connection (2026-12-02, kind `openaiSec`, `on_billed` → `_count_noeul_seconds`, in
   the OpenAI key's cell — see noeul_live.py above; 11-18 → 12-02 it was characters, kind `openai`). Works on this PC (measured 11-18 — an earlier
   guess that the PC was outside OpenAI's IP allow list was wrong). Implemented by Codex (2 turns) and reviewed by Claude
   (`docs/codex_rescue/261118_055840_*`).
   **Speed** (2026-10-24 list in the bottom bar; ranges from the Paseo plugin 2026-10-28): the step is chosen in the
   settings dialog (`tts_rate_step`: 0.1 → 0.5–2×, 0.25 → 0.5–5×, default 0.1 — `tts_engine.RATE_STEPS`); speeds are
   1× ± steps, rounded like `normalizeRate` (`tts_engine.snap_rate`). The bottom bar list shows 1× and up only, plus the
   current value when it is below 1× (`rate_choices(step, rate)` = `rateOptions`); below 1× is reached with Ctrl+↓ only.
   Labels like the plugin: "1.0x", "1.3x", "2x" (`format_rate`). Speed is picked in the bottom bar (button next to Close →
   list) or with **Ctrl+↓ one step slower / Ctrl+↑ one step faster** (`_step_rate` → `tts_engine.step_rate`, stops at the
   ends). Both go through `_on_bar_command("setRate")`: applied at once, saved, bar list refreshed. Changing the step in
   the settings dialog while reading re-snaps the speed and refreshes the bar list at once. The voice preview clamps the
   speed to 4.0 (server limit; reading always synthesizes at 1.0).
   **Previous / next** (2026-10-28): by paragraph — `TtsSession.forward/rewind` jump to the first piece of the next /
   previous paragraph (`para`); "previous" restarts the current paragraph if it started more than 3 s ago (the paragraph's
   start time is kept while moving to its next piece). Pieces without `para` behave as before (one piece = one paragraph).
5. **Events** — the engine's `on_event(kind, data)` → `gui_queue` → `check_gui_queue()` → `_handle_tts_event()`
   → bottom bar + highlighter. The highlighter and the reader window get the **paragraph** list and paint by paragraph
   number (`_paragraphs_of` / `_para_index` map piece → paragraph; the next piece of the same paragraph is not repainted —
   2026-10-28, "yellow highlight on the paragraph being read"). Highlighter rule (user decision 2026-09-28):
   `on_result(ok=True)` → paint on the original text (`SourceHighlighter.highlight(para)` per `segment` event), **no reader window**;
   `ok=False` → reader window if "Use Reader Window" is on; **while waiting for the result, no reader window**.
   State: `_source_hl_session` + `_source_hl_state` (`None` / `"pending"` / `"on"` / `"off"`); stale results from an
   older session are dropped. `session_end` → `_end_source_highlight()` → `SourceHighlighter.end()`.
   Mouse wheel → `SourceHighlighter.notify_scroll()` from the mouse hook (`_notify_source_scroll`, flag only).
   **Translation caption** (setting `translation_overlay_enabled`, default on): a translated segment is painted as a
   dark-gray box (#383838, text #CCCCCC, yellow border, GDI ClearType) over the original lines (`_caption_for`).
   The first segment is painted before its translation arrives, so `on_translated` → `"translation_ready"` event
   repaints it. If the paragraph is only partly visible (fewer lines than first seen, or clipped), yellow is used instead.
6. **Stop** — `stop_current_playback()` / `stop_tts()`: takes the session under `_tts_state_lock`, then
   `session.stop()` aborts the stream.

### System Integration

- **Tray**: pystray, runs on its own thread. Menu labels (and on Windows also checked/enabled) are re-evaluated only
  when `update_tray_menu()` is called. Items (user decision 2026-09-28, five; the sixth added by the user 2026-11-13 —
  exactly these six): "TTS Settings…", "Use Reader Window" (check), "Disable in Browsers" (check), "Read button on
  selected text" (check), "Show Reading Usage" (check — the usage pill), "Exit".
  Check items go through `gui_queue` to the Tk main thread.
- **Bottom bar** (`bottom_bar.py`, created with `show_settings=False`): the extension's gear button (speed/volume panel)
  is hidden — its code is kept (`_build_panel` …, the default `show_settings=True` is used by `dev_demo_ui.py`).
  Its previous / next buttons move by paragraph like the keys (2026-10-28).
  Right end = [speed] [close]: `set_rate_choices([(rate, text), ...])` shows the speed button ("1.3x"); clicking it opens
  a non-activating list window above the bar (current speed in the accent color; Esc / outside click / foreground change
  closes it, like the panel) → `on_command("setRate", rate)`. Widths in `RATE_*` constants are arbitrary.
- **Settings dialog** (`show_tts_settings_dialog`): voice + preview, speed step (0.1 / 0.25 — the speed itself is in the
  bottom bar), hotkey, and a "General" group moved
  from the tray: language (한국어 / English — applied on Save, then the tray is rebuilt via `_apply_language`),
  "Credentials" button (`show_api_key_dialog`), "Open Console" button (`open_console_window`), "Reading Usage" button
  (`show_usage_dialog`, 2026-11-01). "Open README" was removed.
  **Voices** (2026-11-01 "match the Paseo settings"): `KOREAN_VOICES` = the Paseo plugin's `FEATURED_GOOGLE_VOICES`, same
  eight in the same order (Zephyr, Aoede, Callirrhoe, Despina, Kore, Leda, Wavenet-A, Wavenet-B — the last two are the
  $4 tier); a saved voice outside the list is put first (Paseo `voiceOptions`). Each entry reads like Paseo's button:
  "Zephyr · Chirp 3 HD · 100만 자 30달러 (이번 달 PC 앱 12,345자)" (`tts_usage.voice_label`, this app's own count per kind).
  Preview text = Paseo `PREVIEW_TEXT.ko`, and the preview is counted.
  Only the chosen reading provider's voices are listed (2026-11-18 user decision): Google → the eight above, OpenAI →
  노을 · 비서형 · 낭독형 (2026-12-02, Paseo `FEATURED_OPENAI_VOICES` order; `_voices_for`), each with this month's billed time
  "(이번 달 PC 앱 12분 34초)". Switching OpenAI → Google → OpenAI returns to noeul (Paseo remembers the last OpenAI voice —
  not done here, needs a settings key). The last Google voice is kept (`tts_settings.google_voice`) for switching back; the list is
  refilled when the auth dialog (where the provider is chosen) closes.
  **Reading Usage window** (`show_usage_dialog`): billing month and its local start/end, then (2026-11-13) "Google key …ABCD"
  — the key whose share is counted (Key basis in tts_usage.py above) —, a row per kind — Paseo · PC app ·
  Chrome extension · total · free tier · free left (or chars over + dollars, red; "—" = unknown) — then Paseo per host on
  that key (+ hosts it could not reach), the extension per browser (as received, all keys — the receiver check), receiver
  state, and a note that these are self-counted (Google billing is the authority). The window itself is not in the tray
  (the tray item only shows / hides the pill; clicking the pill opens this window).
- **Red dot** (`selection_button.py` + `setup_selection_button()` / `setup_mouse_listener()` in whisperer.py):
  a pynput **mouse** listener feeds left press/release to `SelectionGestureDetector`; a drag (Windows `SM_CXDRAG`)
  or a double/triple-click release puts `("selection_button", "show", x, y)` on `gui_queue`; a single-click release puts
  `("selection_button", "click", x, y)` (used only for Telegram, dropped for every other app). A keyboard selection
  (Ctrl+A, Shift+arrows) puts `("selection_button", "keyboard")` once every modifier is released (`on_release`).
  **Telegram** (`Telegram.exe`, user decision 2026-10-23): instead of the selection end, the app asks whether a message
  is selected via the right-click menu "선택" (`_show_dot_if_telegram_selected` → `query_telegram_selected`: focus and
  the element under the release point, up to a ListItem whose parent class contains `HistoryInner`, then
  SelectionItem.IsSelected — the chat list on the left is also "selected", so it is excluded). Dot = next to the release
  point, on "선택" and on every further click that selects another message. Right after "선택" the menu may still be
  closing → result `"menu"` when the focus **or the element under the release point** is a menu, or an element vanished
  (`_Lost`) → ask again every 0.1 s up to 1 s (`TELEGRAM_MENU_RETRY_*`, user decision; measured: selected after 0.23 s).
  Once `"menu"` was seen, `False` is retried too until the limit (the focus can return to a message before the selection
  shows — 2026-10-24); `None` (slow/failed) stops. A short message's menu opens over **another** message, so the release
  point is not the chosen one: the mouse hook also posts `("selection_button", "rpress", x, y)` on right press, kept in
  `_tg_right_click` and passed once to the next show/click check, which also looks at that spot (2026-10-24).
  Clicking the dot reads via Ctrl+C — Telegram copies the selected message
  text (measured, no name/time header). Diagnostic `[텔레그램]` log lines are written per check (file log only).
  The Tk main thread (`_handle_selection_button_msg`) drops it for a web page in a disabled browser, the desktop / taskbar / Explorer
  (`_no_dot_window_at`, `_no_dot_foreground`) and non-client spots such as title bars and scrollbars (`_nonclient_at`,
  WM_NCHITTEST), then **asks the foreground app for the selection end** (`SourceHighlighter.query_selection_end` —
  one-spot UIA calls on the highlighter thread). The dot is shown next to the last selected character only when that
  returns a position; `"none"` (no selection) or `None` (unknown) shows nothing (user decision 2026-09-28: "only when
  text is really selected" — a 4 px drag guess also fired on click jitter at 140 % scaling). A keyboard selection whose
  end position is unknown (off-screen, or the last character is a line break — Ctrl+A in Notepad) is shown next to the
  cursor directly (2026-10-28 fix: it used to go back through `"show"`, which asked again and showed nothing). Telegram
  still goes through `"show"` (selected-message check). Drag guessing alone is used only when UIA is unavailable (module missing
  or `source_highlight_enabled` off). Presses on the dot itself and gestures that start on our own windows are filtered.
  Wheel, keys and other buttons hide it. Clicking the dot → `read_selected_text(from_selection_button=True)`.
  Tray off = hide the dot and stop the mouse hook (setting `selection_button_enabled`, default on like the extension).
  Position (`selection_button.dot_position`): right of the given point (selection end, or the release point in the
  fallback) + GAP, clamped into the monitor work area;
  if the clamped dot would cover the cursor pixel (e.g. after dragging a maximized window's scrollbar at the right
  screen edge) it goes to the cursor's left (`x - GAP - size`).
- **Global hotkey**: pynput. Default TTS hotkey Ctrl+Alt+D (user setting may differ). `win32_filter` swallows the
  hotkey's letter key (and its key-up) so it is not typed into the foreground app. Reading keys (2026-10-28, Paseo plugin
  `shared/shortcuts.ts` + `client/web.ts listenTtsSpeedKeys`, replacing the 10-24 "Ctrl+←/→ = speed"):
  **Ctrl+Space pause / resume · Ctrl+← previous paragraph · Ctrl+→ next paragraph · Ctrl+↓ slower · Ctrl+↑ faster**
  (`READ_KEYS` → `_read_key_action`). Swallowed only while a reading exists (`tts_session`); while paused (`tts_paused`)
  only Ctrl+Space is taken and the arrows pass through (word-wise cursor moves work again). With no reading all five pass
  through — Ctrl+Space never starts a new reading. Ctrl+Shift/Alt combinations always pass (`_read_key_swallowing`).
  While a reading exists, Ctrl+Space no longer reaches the foreground app (e.g. VS Code suggestions, Chinese IME switch).
  While the follow-read window is open (`_follow_dialog_open`), Enter and Esc without modifiers are swallowed and passed to
  it (`FOLLOW_KEYS` → `_follow_dialog_key`) — otherwise Enter would replace the selected text in Notepad.
- **Single instance**: Windows named mutex + UDP socket bound to `localhost:51888`.
- **Source highlight** (`source_highlight.py`): all UI Automation calls on one dedicated thread (COM initialized there,
  request queue); the overlay window is drawn on the Tk main thread (click-through `WS_EX_TRANSPARENT|WS_EX_LAYERED`,
  NOACTIVATE, TOOLWINDOW, topmost). It stays visible while the target is not minimized and either in the foreground or
  **not covered at the overlay spot** (5 `WindowFromPoint` probes — user decision 2026-09-29). Wheel → hidden while
  scrolling, one position query after `SETTLE_TICKS` of quiet (user decision "hide while scrolling").
  The user is not satisfied with its accuracy (2026-10-28, parked — see `docs/known_issues.md`; the Chrome extension
  paints the page's HTML directly and is accurate). Known open issue: ranges are taken once at `begin` and never re-verified; Chromium can silently move them after a DOM
  rebuild (Codex analysis `docs/codex_rescue/260929_211454_response_highlight-overlay-vanish.md`). Diagnostic logs
  (position boxes, show/hide reasons) are kept on purpose until that is confirmed.
  2026-09-28 measurements in VS Code: only the ancestor **Document** element (ControlType 50030) has TextPattern;
  `GetCurrentPattern(UIA_TextPatternId).QueryInterface(IUIAutomationTextPattern)` works (`GetCurrentPatternAs` failed);
  `RangeFromPoint` → `ExpandToEnclosingUnit(TextUnit_Line)` → `GetBoundingRectangles()` takes 1–2 ms.
- **Auth** (user decision 2026-09-29, replaced the service account JSON): API keys typed into the auth dialog and saved
  in the settings file. Google needs two (measured: the Gemini key is service-account-bound → TTS 401; the TTS key →
  Gemini 403). **Providers** (2026-11-18 user decisions, like Paseo): the top of the auth dialog picks the **reading**
  provider (Google / OpenAI) and the **translation** provider (Google Gemini / OpenAI / Claude); only the chosen providers'
  key rows are shown (`needed()` / `refresh()` — Google TTS key, Gemini key, OpenAI key, Claude key), each with a one-line
  note, and "where to make keys" at the bottom. The reading provider's key is required, the translation one optional.
  Save checks the shown keys once — free lookups only (`_check_tts_key` list_voices / `translation.check_gemini_key` /
  `noeul_live.check_openai_key` GET /v1/models / `translation.check_anthropic_key`, 3 s each); hidden rows keep their keys.
  Startup does not check; it opens the required auth dialog when `_reading_ready()` is false. The keys live in this app's
  settings only — Paseo's key file is not read (the OpenAI and Claude keys were copied from it once, by hand, 11-18).
  `.env` is not read. `google_credentials.json` in the app folder is no longer used (not deleted).

### Settings

- `whisperer_settings.json` in the working directory (git-ignored — it holds API keys in plain text). Keys: `language`,
  `google_tts_api_key`, `gemini_api_key`, `openai_api_key`, `anthropic_api_key` (2026-11-18), `tts_provider`
  (`google` / `openai`), `translate_provider` (`google` / `openai` / `anthropic`) — a file without `tts_provider` takes it
  from the saved voice —,
  `tts_hotkey`, `tts_settings` (`voice_name`, `speaking_rate` — snapped to the step's list on load, `rate_step`,
  `google_voice` — the last Google voice),
  `reader_window_enabled`,
  `reader_window_geometry`, `bottom_bar_monitor`, `selection_button_enabled`, `disable_in_browsers` (default true),
  `source_highlight_enabled` (default true — deliberately **not** in the tray or the settings dialog; the user fixed the
  tray list, so it can only be turned off by editing the file), `translate_enabled` and `translation_overlay_enabled`
  (both default true, in the settings dialog "General"). Boolean keys with non-boolean values are ignored.
  Settings printed to the console go through `_mask_keys` (key prefix + length only).
- Reading usage is **not** in this file: `%APPDATA%\BluemingReadAloud\tts-usage.json` / `tts-usage-extension.json`
  (tts_usage.py — shared by the dev run and the installed app).
- `save_settings()` rewrites the whole file; keep `save_settings()` and `load_settings()` in sync when adding a key.
  Old keys (STT keys, the floating icon's `controller_position` / `controller_hidden`, `google_credentials_path`,
  `tts_settings.volume`) are ignored on load and dropped from the file at the next save.
- Logging: `setup_logging()` uses `basicConfig(force=True)` — earlier `logging.*` calls in `main()` had installed a
  default handler, so `logs/whisperer_*.log` stayed 0 bytes from 2026-07 until 2026-09-29.

### Threading

- Main thread: tkinter (`root` is hidden) + `check_gui_queue()` polling every 100 ms.
- Tray thread (pystray), pynput keyboard listener thread, pynput mouse listener thread (red dot).
- TTS: `tts-producer` + `tts-player` threads per reading (`tts_engine.TtsSession`); voice preview thread.
- Source highlight: one UI Automation thread inside `source_highlight.py`; results come back via `root.after`.
- Anything that touches Tk from another thread must go through `gui_queue` → `check_gui_queue()`.

### Directory Structure

- `logs/` — app logs (`whisperer_*.log`), `whisperer_console.log` is the live console log
- `docs/session_logs/` — past session logs (historical record; old names/paths are intentional)
- `build/`, `dist/` — PyInstaller output (git-ignored)
- `recordings/`, `tts_audio/` — leftovers from the STT era / old TTS files. Do not delete without asking the user.

### Reading UI

- Bottom playback controller (`bottom_bar.py`) and reader-window highlighter (`reader_window.py`) exist since c9627f4.
- Highlighting directly on the original text (`source_highlight.py`, 2026-09-28) is the primary highlighter; the reader
  window is only the fallback when that is not possible (see TTS Pipeline step 5).

## Important Notes

- **The red dot window must never take focus** (`WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW`, shown with
  `ShowWindow(SW_SHOWNOACTIVATE)`). If it took focus, the Ctrl+C after clicking it would go to the dot instead of the app
  where the text is selected, and it would read "nothing selected". Do not use Tk `attributes("-alpha")` /
  `("-transparentcolor")` or `deiconify()` on it: Tk rewrites the extended style (drops NOACTIVATE) or forces focus.
- **Keep the mouse/keyboard hook callbacks tiny.** They run on pynput threads and Windows silently removes a slow
  low-level hook. Only the detector call, flag updates, `gui_queue.put` and `SourceHighlighter.notify_scroll()`
  (sets a flag) — no Tk calls, no file I/O, no `log_to_console`, no process/window queries such as the browser check
  (see `_make_selection_hook`). The wheel notice exists only while the mouse hook runs, i.e. while the red dot is on.
- **UI Automation rules** (it froze VS Code once on 2026-09-28 — a FindAll over the whole window calling patterns and
  `GetVisibleRanges` on every element). Only `source_highlight.py` may call UIA, only on its own thread. Never call
  whole-range APIs: `GetVisibleRanges`, `GetText` / `GetBoundingRectangles` on the whole `DocumentRange`,
  `FindAll(TreeScope_Descendants)` over a window or document. If a single call takes over 1 s, stop painting on the
  original text for the rest of that reading. `whisperer.py` itself never calls UIA.
- **The red dot needs the app to expose a UIA TextPattern.** Windows gives no "text selected" signal for other apps,
  so the dot asks the foreground app through UI Automation (see Red dot above). Apps without a TextPattern on the
  selected text never show the dot and cannot be highlighted on the original either (`no_text_pattern` → reader
  window). Measured 2026-10-10: **Telegram Desktop** (Qt) exposes messages as ListItems with the whole text in `Name`
  and no TextPattern; only its input box has one (right after a drag the focus may still be there → "no selection").
  So text dragged inside a Telegram message still shows no dot and is never highlighted on the original; since
  2026-10-23 the dot appears for messages selected with the right-click menu "선택" (see Red dot above — this replaced
  the 2026-10-10 decision "Telegram uses the hotkey only"). Do not bring drag guessing back for Telegram or for
  "unknown" apps in general (rejected by the user on 2026-10-10). Neither "unknown" nor "none" is logged for other apps,
  so a missing dot leaves no trace in the log (only the web-page case is logged, at debug level). The dot also appears
  while selecting inside input fields.
- **Judge "is TTS playing" with `tts_playing`.** `is_speaking` is a dead variable.
- **Never reuse or `clear()` a session's stop event** (`TtsSession._stop_event`). A producer blocked in synthesis
  would come back to life as a zombie thread. Every reading creates a new `TtsSession` (tts_engine.py header).
- `sd.stop()` does not stop an `sd.OutputStream`; the engine stops it with `stream.abort()` in `TtsSession.stop()`.
- Do not add the U+2200–22FF range to the noise regex in preprocessing (U+2212 minus sign would be lost).
- `np.frombuffer(...)` is read-only; `.copy()` before writing it to the stream.
- Keep clearing the clipboard before Ctrl+C in `read_selected_text()`; without it an old clipboard is read
  when nothing is selected. After Ctrl+C the clipboard is checked every `COPY_POLL_S` (0.02 s) and read as soon as text
  arrives, up to `COPY_WAIT_S` (0.5 s) (`_wait_clipboard_text`, 2026-10-28 user decision — the follow-read window appeared
  late; it used to be a fixed 0.5 s). The Tk main thread waits ~0.3 s with a selection and ~0.8 s without (stop hotkey) —
  accepted by design. Measured after the change: clipboard 0.02 s, follow-read fetch 0.06 s (Notepad).
- Single-instance port is **51888** (51889 in older docs was wrong). Changing the mutex name or port
  is a user decision — an old exe and a new exe could then run together and both catch the hotkey.
  Since 2026-11-01 the same number is also a **TCP** listener on 127.0.0.1 (the extension usage receiver, tts_usage.py) —
  the Chrome extension posts to it, so moving it means changing the extension too. Since 2026-11-18 it also serves
  `POST /v1/tts/noeul` (the extension's noeul reading, noeul_live.py) and the streaming route `/v1/tts/noeul/stream…`
  (POST / GET / GET result / DELETE / OPTIONS — see noeul_live.py above). Refusals read the whole request body first
  (`tts_usage._read_body_first`) — answering before reading made Windows send a reset instead of the refusal.
- Do not register Windows reserved shortcuts (Win+L, Ctrl+Alt+Del, ...) as hotkeys. The code has no filter for this.
- Keep the pynput `on_press`/`on_release` handlers free of I/O (Windows low-level hook timeout); hand work off with
  `root.after(...)` (keyboard) or `gui_queue.put(...)` (mouse).
- Modifier-key reset in `on_release` (Ctrl/Shift/Alt pressed flags) is required by the TTS hotkey — without it a
  stuck Shift makes a bare key trigger reading.
- `open_console.bat` is rewritten by the app every time the console is opened.

# 뉴스 브리핑 (2026-12-17)

> AI · 바이브코딩 · IT 뉴스를 2시간마다 모아 한 장짜리 웹페이지로 띄우고, 핫뉴스를 텔레그램으로 알립니다 · <https://gimaxax77-sys.github.io/news-brief/> · 가동 중

한국시간 **01~08시에는 아무것도 하지 않고**, 그동안 쌓인 것을 **09시에 한 번에** 묶어 알립니다.

**서버가 없습니다.** 윈도우 예약 작업 `AXdata_NewsBrief` 가 2시간마다(:05) `run_brief.bat` 를 부르고,
그 배치가 `brief.py` 를 돌린 뒤 바뀐 `docs/index.html` 을 커밋 · 푸시하면 GitHub Pages 가 서빙합니다.

```
[수집] 26소스 (RSS · HN 공식 검색 JSON)
  → [요약] 한국어 한 줄 · 분야 밖이면 뺌
  → [제목 판정] 요약 없는 기사도 분야 밖이면 뺌
  → [제목 번역] 요약 없는 영문 제목
  → [화제 접기] 같은 사건은 대표 1건 밑에
  → [신규 판정] → [핫뉴스 고르기] 이미 알린 사건은 뺌
  → [발행] docs/index.html  → [알림] 텔레그램(페이지 반영 뒤)
```

## 분야

| 분야 | 소스 |
|---|---|
| AI·클로드 | 구글뉴스(한 · 영) · Claude Code 릴리스 · Hacker News 검색 · OpenAI · Google AI · The Decoder · AI타임스 |
| 바이브코딩 | GeekNews · 요즘IT · Simon Willison · Latent Space · 구글뉴스 · dev.to #vibecoding · #claudecode · Cursor 변경기록 |
| IT이슈 | 구글뉴스 · 구글뉴스(IT신제품) · ZDNet Korea · 전자신문 · IT동아 · 네이버 D2 · The Verge · Ars Technica · TechCrunch · Hacker News 첫 화면 |

## 모델

| 일 | 모델 |
|---|---|
| 한 줄 요약 · 분야 판정 | Claude Haiku 4.5 |
| 제목 번역 | Claude Haiku 4.5 |
| 제목 판정 · 화제 접기 · 핫뉴스 고르기 | Claude Haiku 5.5 (생각 low) |

실행마다 쓴 달러는 `handoff/credit_spend.jsonl` 에 한 줄씩 남습니다(12-10~16 하루 평균 약 $0.55).

## 쓰는 법

```bash
pip install -r requirements.txt
cp .env.example .env    # 키를 채웁니다. 비워 두면 알림 · 모델 호출만 빠지고 나머지는 돕니다.
```

⚠ `brief.py` 를 손으로 돌리면 요금이 나가고 알림이 갑니다. 실행은 예약 작업에 맡깁니다.

`.env` 항목

| 이름 | 없으면 |
|---|---|
| `TELEGRAM_BOT_TOKEN` · `TELEGRAM_CHAT_ID` | 알림을 보내지 않습니다(방은 `_TOOLS/tg-notify/rooms.local.json` 의 «뉴스»가 먼저) |
| `ANTHROPIC_API_KEY` | 요약 · 번역 · 판정 · 접기 없이 제목 · 링크만, 핫뉴스는 매체 수 순 |
| `BRIEF_URL` | 알림에 페이지 주소를 넣지 않습니다 |

저장소에 올리지 않는 캐시 — `state.json`(본 기사) · `summaries.json` · `titles.json` · `verdicts.json` · `topics.json` · `hot.json` · `brief_log.txt`.

## 테스트

```bash
python -X utf8 -u test_brief.py
```

망 접속 · 요금 없이 돕니다(12-22 31묶음 통과).

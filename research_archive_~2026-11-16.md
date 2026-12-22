# 뉴스 브리핑 옛 기록 — 2026-11-16 장르 교체
> research.md 줄 수 상한 때문에 2026-12-22 옮김 · 그 앞은 `research_archive_~2026-09-08.md`

## 2026-11-16 새 장르로 교체 (발주 77발-012 · Gim 답 «2번»)

**Gim 결정** — 장르를 AI 테크 · IT 최신 뉴스 · 생성형 AI · 바이브코딩 · AI 팁으로 바꾼다(게임개발 · 유튜브·쇼츠 제외).
계획 세 갈래 중 **«② 고치고 시험만, 켜기는 미룸»** 을 골랐다. 그래서 예약 작업은 여전히 `Disabled`, 푸시 · API 호출 · 텔레그램 없음.

### 바꾼 것
- `sources.py` — 게임개발 4 · 유튜브·쇼츠 3 소스 삭제. AI·클로드에 The Decoder · AI타임스 추가.
  새 분야 «바이브코딩»: GeekNews · 요즘IT · Simon Willison · Latent Space · r/vibecoding · 구글뉴스(«바이브코딩» 한 단어).
  분야순서 = AI·클로드 · 바이브코딩 · IT이슈 (탭은 핫이슈 포함 넷).
- `render.py` — 분야색에서 옛 둘을 빼고 바이브코딩=보라. 탭줄임은 AI·클로드→AI 만.
- `summarize.py` — 실을 기사 기준 «게임·유튜브» → «AI 활용 팁·코딩 도구». 보기 «게임기 판매량» → «AI 코딩 도구 사용 팁».
  판정면제 = Claude Code 릴리스 · OpenAI · Google AI · The Decoder · Simon Willison · Latent Space.
- `test_brief.py` — 옛 분야 이름을 새 이름으로. **20묶음 통과.**

### 소스 확인 (11-16, `한소스()` 로 접속)
- 0건으로 안 넣은 곳: GitHub blog AI · DeepMind · Anthropic 커뮤니티 · One Useful Thing · Ben's Bites · MIT TR AI · Cursor changelog · Gemini CLI. 오류: r/ClaudeAI 429 · hnrss 검색 502.
- 무과금 수집 324건(옛 장르보다 35% 많음). GeekNews 는 일반 개발 글이 섞여 요약 판정이 거른다.

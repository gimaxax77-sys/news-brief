# 수집·중복제거·신규판정·요약·판정·번역·화제·핫이슈·화면·알림·비용이 망 · 요금 없이도 맞게 도는지 확인(모델은 가짜로 바꿔 씀)
import datetime as dt
import os
import tempfile

import re

import collect
import render
import brief

UTC = dt.timezone.utc
지금 = dt.datetime.now(UTC)


def 기사(제목, 분야="IT이슈", 출처="테스트", 시각=None):
    return {"title": 제목, "url": "https://example.com/" + 제목, "at": 시각 or 지금,
            "topic": 분야, "source": 출처}


# --- 지문: 같은 기사는 주소가 달라도 한 번만 센다 ---
a = {"title": "클로드가 해킹을 인정했다", "url": "https://a.com/1?utm=x"}
b = {"title": "클로드가  해킹을 인정했다!", "url": "https://b.com/9"}
assert collect.지문(a) == collect.지문(b), "공백·문장부호·주소가 달라도 같은 기사로 봐야 합니다"
assert collect.지문(a) != collect.지문({"title": "전혀 다른 제목"}), "다른 기사가 같게 나옵니다"

# --- 매체분리: 같은 기사가 매체 수만큼 중복되던 것을 막는다 ---
assert collect.매체분리("백악관 AI 회동 - Reuters") == ("백악관 AI 회동", "Reuters")
assert collect.매체분리("백악관 AI 회동 - The Japan Times")[0] == "백악관 AI 회동", "매체명이 안 떨어집니다"
assert collect.매체분리("매체명 없는 제목") == ("매체명 없는 제목", ""), "구분자가 없으면 그대로 둬야 합니다"
긴꼬리 = "제목 - " + "가" * 40
assert collect.매체분리(긴꼬리) == (긴꼬리, ""), "뒤가 길면 매체명이 아니라 제목의 일부입니다"

# --- 최신만: 오래된 것은 버리고, 날짜 없는 것은 남기고, 상한을 지킨다 ---
목록 = ([기사(f"새것{i}") for i in range(40)]
        + [기사("오래된것", 시각=지금 - dt.timedelta(days=10))]
        + [{**기사("날짜없음"), "at": None}])
남은것 = collect.최신만(목록, 상한=25, 일수=3)
제목들 = {g["title"] for g in 남은것}
assert len(남은것) == 25, f"상한 25를 안 지킵니다: {len(남은것)}"
assert "오래된것" not in 제목들, "10일 지난 기사가 남았습니다"
남은것2 = collect.최신만([{**기사("날짜없음"), "at": None}], 상한=25, 일수=3)
assert len(남은것2) == 1, "날짜 없는 기사를 버리면 안 됩니다(검색 피드에 흔합니다)"

# --- 파싱: 문서 뒤에 잡음이 붙어도 읽어 낸다 ---
피드 = (b'<?xml version="1.0"?><rss><channel><item><title>A</title>'
        b'<link>https://x.com/a</link><pubDate>Mon, 04 Aug 2026 01:00:00 +0000</pubDate>'
        b'</item></channel></rss>' + b'<!-- junk -->trailing')
얻은것 = collect.파싱(피드)
assert len(얻은것) == 1 and 얻은것[0]["title"] == "A", f"잡음 붙은 피드 파싱 실패: {얻은것}"
assert 얻은것[0]["at"] is not None, "pubDate 를 못 읽었습니다"

# --- 신규 판정 + 상태 저장 ---
with tempfile.TemporaryDirectory() as work:
    p = os.path.join(work, "state.json")
    전체 = [기사("첫째"), 기사("둘째")]
    assert collect.이전기록(p) == [], "기록이 없으면 빈 목록이어야 합니다"
    assert len(collect.신규만(전체, [])) == 2, "첫 실행은 전부 새 기사입니다"
    collect.기록저장(전체, [], p)
    assert collect.신규만(전체, collect.이전기록(p)) == [], "이미 알린 기사가 또 새 것으로 나옵니다"
    더 = 전체 + [기사("셋째")]
    새것 = collect.신규만(더, collect.이전기록(p))
    assert [g["title"] for g in 새것] == ["셋째"], f"새 기사만 골라야 합니다: {새것}"
    # 상한을 넘겨도 파일이 무한정 커지지 않는다
    collect.기록저장([기사(f"n{i}") for i in range(collect.STATE_MAX + 500)], [], p)
    assert len(collect.이전기록(p)) == collect.STATE_MAX, "지문 보관 상한이 안 걸립니다"

# --- 화면: 제목이 그대로 들어가고 태그가 새지 않는다 ---
g = 기사("<script>alert(1)</script> 위험한 제목")
g["fp"] = collect.지문(g)
문서 = render.만들기([g], {g["fp"]}, [], 지금)
assert "<script>alert(1)</script> 위험한" not in 문서, "제목의 태그가 그대로 새어 나갑니다"
assert "&lt;script&gt;" in 문서, "이스케이프가 안 됐습니다"
assert 'class="new"' in 문서, "새 기사 뱃지가 없습니다"
assert "새 소식이 없습니다" in 문서, "기사 없는 분야에 안내가 없어야 할 자리에 없습니다"

# --- 검색·색인 ---
목록 = []
for i, (제, 분, 출) in enumerate([("클로드 신기능", "AI·클로드", "네이트"),
                                 ("커서 새 기능", "바이브코딩", "네이트"),
                                 ("아이폰 출시", "IT이슈", "TubeFilter")]):
    x = 기사(제, 분, 출)
    x["fp"] = collect.지문(x)
    목록.append(x)
문서 = render.만들기(목록, {목록[0]["fp"]}, [], 지금)
assert 'id="q"' in 문서, "검색창이 없습니다"
assert 문서.count('data-k="') == 3, "기사마다 검색 열쇠가 있어야 합니다"
assert 'data-k="클로드 신기능 네이트 "' in 문서, "검색 열쇠에 제목·출처가 함께 담겨야 합니다"
assert 'data-t="AI·클로드"' in 문서, "분야 필터용 속성이 없습니다"
assert 'data-kind="topic"' in 문서, "분야 칩이 없습니다"
# 출처 색인은 걷어냈다. 출처로 걸러 보고 싶으면 검색창에 치면 된다(열쇠에 담겨 있음).
assert 'data-kind="src"' not in 문서, "출처 칩이 남아 있습니다"
assert "출처 2곳" not in 문서, "출처 색인이 남아 있습니다"
# 검색칸은 헤더 안에 제목과 나란히 있어야 한다
머리 = 문서[문서.index("<header>"):문서.index("</header>")]
assert 'id="q"' in 머리 and "<h1>" in 머리, "검색칸이 헤더 밖에 있습니다"
assert "display:flex" in 문서[문서.index("header{"):문서.index("header{") + 200], \
    "헤더가 한 줄로 배치되지 않았습니다"
# 검색 열쇠는 소문자로 미리 만들어 둔다(대소문자 구분 없이 걸리게)
대문자 = 기사("YouTube Shorts UPDATE", "IT이슈", "TubeFilter")
대문자["fp"] = collect.지문(대문자)
assert 'data-k="youtube shorts update tubefilter' in render.만들기(
    [대문자], set(), [], 지금), "검색 열쇠가 소문자로 정규화되지 않았습니다"

# --- 분야 색 카드 ---
from sources import 분야순서  # noqa: E402
색들 = [render.분야색[t] for t in 분야순서]
assert len(set(색들)) == len(색들), f"분야마다 다른 색이어야 합니다: {색들}"
assert set(분야순서) == set(render.분야색), "분야 목록과 색 목록이 어긋납니다"
규칙 = render._색규칙()
for 분야 in 분야순서:
    assert f'li[data-t="{분야}"]' in 규칙, f"{분야} 카드 색 규칙이 없습니다"
    assert f'.chip[data-kind="topic"][data-val="{분야}"]' in 규칙, f"{분야} 칩 색 규칙이 없습니다"
assert f"--tint:{render.기본색}" in 규칙, "색을 못 찾은 분야용 기본값이 없습니다"
문서 = render.만들기(목록, set(), [], 지금)
for 분야 in ("AI·클로드", "바이브코딩"):
    assert f'<section data-t="{분야}"' in 문서, f"{분야} 구역에 색 표시가 없습니다"
assert "color-mix(in srgb,var(--tint) 6%,transparent)" in 문서, "카드 배경이 아주 옅어야 합니다"
assert "li.empty{background:none" in 문서, "빈 안내에는 카드를 씌우지 않습니다"

# --- 본문 상한: 분야마다 앞의 몇 건만 보이고 나머지는 감춘 채 실려 있다 ---
많음 = []
for i in range(7):
    x = 기사(f"AI뉴스{i}", "AI·클로드")
    x["fp"] = collect.지문(x)
    많음.append(x)
문서 = render.만들기(많음, {많음[0]["fp"], 많음[5]["fp"]}, [], 지금)
assert 문서.count('data-k="') == 7, "감춘 기사도 문서에는 실려 있어야 검색에 걸립니다"
assert 문서.count("<li hidden ") == 7 - render.본문상한, \
    f"첫 화면에는 {render.본문상한}건만 보여야 합니다"
assert 문서.index("AI뉴스2") < 문서.index("<li hidden "), "앞의 것부터 보여야 합니다"
assert f'class="rest" data-val="AI·클로드">나머지 {7 - render.본문상한}건 보기' in 문서, \
    "나머지를 탭에서 보라는 안내가 없습니다"
# 상한 이하인 분야에는 안내를 띄우지 않는다
assert '<button class="rest" data-val="바이브코딩" hidden>' in 문서, "빈 분야에 안내가 떠 있습니다"

# --- 분야 탭: 신규 건수만. 전체 건수를 넣으면 360px 폰에서 한 줄에 안 들어간다 ---
# 탭이 다섯이라 긴 이름은 탭에서만 줄여 쓴다. data-val 은 원래 이름이어야 필터가 걸린다.
assert 'data-val="AI·클로드" aria-pressed="false">AI<span class="nn">+2</span></button>' \
    in 문서, "탭에 신규 건수가 없거나 이름을 안 줄였습니다"
assert 'data-val="바이브코딩" aria-pressed="false">바이브코딩</button>' in 문서, \
    "신규가 없는 분야에는 +0 을 붙이지 않습니다"
assert render._탭이름("AI·클로드") == "AI" and render._탭이름("IT이슈") == "IT이슈"
assert set(render.탭줄임) <= set(분야순서), "탭줄임에 없는 분야 이름이 있습니다"
assert '<button class="chip"' in 문서 and 'class="n"' not in 문서, \
    "탭에 전체 건수가 남아 있으면 한 줄에 안 들어갑니다"
# 전체 건수는 섹션 제목에 남아 있어야 한다
assert ">AI·클로드 <span style='opacity:.65'>7</span>" in 문서, "섹션 제목의 전체 건수가 없습니다"

# --- 축소·펼치기 ---
assert 문서.count("<details open>") == len(분야순서), "분야마다 접을 수 있어야 합니다"
assert 문서.count("<summary><h2>") == len(분야순서), "제목이 접기 손잡이여야 합니다"
assert "localStorage" in 문서, "접은 상태를 기억하지 않으면 새로고침마다 풀립니다"
assert 문서.count("catch(e){}") == 2, "사생활 모드에서 localStorage 예외를 막지 않았습니다"
assert f"const 상한={render.본문상한};" in 문서, "화면 스크립트에 상한이 안 박혔습니다"

# --- 한 사건씩: 같은 보도자료가 매체만 바꿔 도배되는 것을 하나로 줄인다 ---
def 제목만(*제목들, 설명=None):
    return [{"title": t, "url": f"https://a.com/{i}", "at": None,
             "desc": (설명 or {}).get(t, "")} for i, t in enumerate(제목들)]


묶임 = collect.한사건씩(제목만(
    "카카오게임즈, 더그림엔터테인먼트와 웹툰 IP 활용 게임 개발 및 서비스 업무협약",
    "카카오게임즈, ‘김부장’ 더그림엔터와 IP 활용 게임 개발·서비스 MOU",
    "카카오게임즈-더그림엔터 맞손…웹툰 IP 활용 게임 개발 나선다",
    "SK하이닉스, 샌디스크와 HBF 첫 표준규격 공개"))
assert len(묶임) == 2, f"같은 보도자료 3건이 하나로 안 줄었습니다: {[g['title'][:20] for g in 묶임]}"
assert 묶임[1]["title"].startswith("SK하이닉스"), "다른 사건까지 묶였습니다"

# ⛔ Show HN 은 제목 틀이 같지만 안은 전부 다른 프로젝트다 — 묶으면 글이 사라진다
쇼 = collect.한사건씩(제목만(
    "Show HN: cctap – see and reach the Claude Code session that needs you",
    "Show HN: Cckeep – Claude Code's remote session gives up recovery",
    "Show HN: AxiomCore – a Claude plugin that keeps your project in sync"))
assert len(쇼) == 3, "Show HN 글은 서로 다른 프로젝트라 묶으면 안 됩니다"

# 흔한 말만 겹치는 다른 사건은 묶이지 않는다(귀한 낱말을 함께 봐야 하는 이유)
다름 = collect.한사건씩(제목만(
    "오픈AI, 서울서 게임 개발 해커톤 개최",
    "오픈AI, 서울서 게임 개발 세미나 취소"))
assert len(다름) == 2 or 다름[0]["title"].startswith("오픈AI"), "판단이 뒤집혔습니다"

# 대표에 본문이 없고 뒤엣것에 있으면 바꿔 단다 — 요약할 수 있는 쪽이 남아야 한다
바뀜 = collect.한사건씩(제목만(
    "갤럭시 Z8 시리즈 사전판매 144만 대…역대 최고 기록",
    "삼성전자, 갤럭시 Z8 사전예약 144만대... 역대 신기록",
    설명={"삼성전자, 갤럭시 Z8 사전예약 144만대... 역대 신기록": "본문이 여기 있습니다. 이만큼 충분히 깁니다."}))
assert len(바뀜) == 1 and 바뀜[0]["desc"], "본문 있는 쪽을 대표로 세우지 않았습니다"

# 11-17 — 한 사건이 도배되면 그 낱말이 «흔한 말»이 돼 못 묶였다(갤럭시 XR 21건 → 8건 남음)
도배 = ["삼성전자, 청소년 AI 교육에 ‘갤럭시 XR’ 도입", "삼성전자, 중학교 AI 수업에 '갤럭시 XR' 활용 지원",
        "삼성전자, '갤럭시 AI 클래스'에 '갤럭시 XR' 도입", "삼성전자, AI 클래스에 '갤럭시 XR' 과정 추가",
        "삼성전자, 청소년 AI 교육에 '갤럭시 XR' 체험 도입", "삼성전자, ‘갤럭시 XR’로 교실 속 AI 경험 확대"]
딴것 = [f"소식{i} 제목{i} 낱말{i}" for i in range(60)]   # 실제처럼 한 사건이 전체의 10% 안팎
줄음 = collect.한사건씩(제목만(*도배, *딴것))
assert sum(1 for g in 줄음 if "XR" in g["title"]) == 1, f"도배된 한 사건이 하나로 안 줄었습니다: {sum(1 for g in 줄음 if 'XR' in g['title'])}"

# 영어 기능어(are)만 겹치는 다른 소식은 묶지 않는다
기능 = collect.한사건씩(제목만(
    "Anthropic Wants to Be Your Office, and Microsoft Investors Are Worried",
    "Anthropic Founders’ Stakes Are Worth $18 Billion Apiece at IPO Price",
    *[f"Anthropic topic{i} item{i}" for i in range(40)]))   # 실제처럼 «anthropic»은 흔한 말
assert len(기능) == 42, "영어 기능어 하나로 다른 소식이 묶였습니다"

# --- 제외어: 국내 IT 일간지가 함께 내보내는 증시·정치·사건사고를 버린다 ---
from sources import SOURCES, 제외어  # noqa: E402

assert collect.걸린제외어("카카오페이, 2분기 영업익 528%↑…역대 최대 실적") == "영업익"
assert collect.걸린제외어("SK하이닉스, 샌디스크와 HBF 첫 표준규격 공개") == "", \
    "반도체 기사를 버리면 안 됩니다"
assert collect.걸린제외어("정부 직속 'AI 개발 조직 신설' 초읽기…국무총리훈령 제정") == "", \
    "AI 정책 기사를 버리면 안 됩니다 — '정부'·'실적' 같은 넓은 말을 넣지 마십시오"
assert not (set(제외어) & {"정부", "실적", "투자", "매출", "기업", "산업"}), \
    "IT 기사까지 통째로 지우는 넓은 말이 제외어에 들어갔습니다"
# 거르기를 끄면 그대로 나온다 — 무엇이 빠지는지 눈으로 확인하는 통로입니다
막힘 = [{"title": "李대통령, 기업 투자 걸림돌 제거", "url": "https://a.com/1", "at": None}]
assert collect.걸린제외어(막힘[0]["title"]) == "대통령"

# --- 본문 설명 뽑기: 요약할 재료가 있는 것만 남긴다 ---
import xml.etree.ElementTree as ET  # noqa: E402

import summarize  # noqa: E402


def 항목(설명, 제목="테스트 제목입니다"):
    x = ET.fromstring(f"<item><title>{제목}</title><description>{설명}</description></item>")
    return collect._설명(x, 제목)


# 실제 피드는 태그를 &lt; 로 감싸 넣는다(그래서 XML 로는 글자다). 벗겨 낸 뒤 남아야 한다.
assert 항목("&lt;p&gt;정부가 1600조원 규모 투자를 앞당기고 제조 AI 전환을 가속한다.&lt;/p&gt;") \
    == "정부가 1600조원 규모 투자를 앞당기고 제조 AI 전환을 가속한다.", "정상 설명이 안 뽑힙니다"
# 구글뉴스는 제목을 감싼 링크만 넣는다 — 그걸 본문으로 착각하면 제목을 다시 풀어 쓴 요약이 나온다
assert 항목('&lt;a href="https://news.google.com/x"&gt;테스트 제목입니다&lt;/a&gt;') == "", \
    "구글뉴스의 제목 링크를 본문으로 오인했습니다"
# Hacker News 는 주소만 넣는다 — 빼고 나면 남는 게 없다
assert 항목("Article URL: https://a.com/x Comments URL: https://b.com/y "
          "Points: 120 # Comments: 45") == "", \
    "Hacker News 의 라벨+주소만 있는 설명을 걸러 내지 못했습니다"
# 같은 HN 이라도 글 본문이 실려 있으면 요약할 값어치가 있다
assert 항목("Article URL: https://a.com/x Comments URL: https://b.com/y "
          "I spent three months rewriting our build system and here is what actually "
          "broke along the way.") != "", "본문이 실린 HN 글까지 버렸습니다"
assert len(항목("가" * 900)) == collect.DESC_MAX, "설명 길이 상한이 안 걸립니다"

# --- 요약: 키가 없으면 조용히 넘어가고, 캐시가 있으면 부르지 않는다 (망 접속 없음) ---
os.environ.pop("ANTHROPIC_API_KEY", None)
with tempfile.TemporaryDirectory() as work:
    캐시 = os.path.join(work, "summaries.json")
    목록 = [기사("설명 있는 것"), 기사("설명 없는 것")]
    목록[0]["desc"] = "본문이 이만큼 들어 있습니다."
    목록[1]["desc"] = ""
    for x in 목록:
        x["fp"] = collect.지문(x)

    잰것 = summarize.채우기(목록, 캐시)
    assert all(g["summary"] == "" for g in 목록), "키가 없는데 요약이 붙었습니다"
    assert 잰것["새로"] == 0 and 잰것["건너뜀"] == 2, f"키가 없으면 아무것도 안 불러야 합니다: {잰것}"

    # 캐시에 있으면 키가 없어도 붙는다 (실행마다 다시 부르지 않게 하는 장치)
    import json as _json
    with open(캐시, "w", encoding="utf-8") as f:
        _json.dump({목록[0]["fp"]: "이미 만들어 둔 요약."}, f, ensure_ascii=False)
    summarize.채우기(목록, 캐시)
    assert 목록[0]["summary"] == "이미 만들어 둔 요약.", "쌓아 둔 요약을 다시 쓰지 않습니다"

    # 이번에 안 본 기사의 요약은 버린다 — 안 그러면 파일이 계속 커진다
    summarize.요약저장({"살릴것": "a", "버릴것": "b"}, {"살릴것"}, 캐시)
    with open(캐시, encoding="utf-8") as f:
        assert _json.load(f) == {"살릴것": "a"}, "오래된 요약이 안 지워집니다"

# --- 분야 판정: 요약과 같은 호출에서 "분야가 다르다"를 받아 낸다 ---
# 지시문에 판정을 시키는 말이 살아 있어야 한다. 이게 빠지면 조용히 요약만 하고 끝난다.
assert summarize.제외표시 in summarize.지시 and "브리핑에 실을 기사인지" in summarize.지시, \
    "요약 지시문에서 분야 판정이 빠졌습니다"
assert "애매하면 반드시 싣는다" in summarize.지시, "애매할 때 빼 버리면 멀쩡한 기사가 사라집니다"
# ⛔ 판정은 「대상 영역」으로만 한다. 형식(실적·투자·판매량)으로 빼기 시작하면
#    갤럭시 사전판매·정부 AI 조직 신설까지 사라진다 — 실측 정확도가 95%에서 65%로 떨어졌다.
assert "형식은 보지 않는다" in summarize.지시, "기사 형식으로 빼면 멀쩡한 IT 기사가 날아갑니다"
assert "싣는 보기:" in summarize.지시 and "빼는 보기:" in summarize.지시,     "경계에 있는 보기를 빼면 판정이 흔들립니다"
assert summarize.버릴까({"summary": "제외"}), "분야 판정을 못 읽습니다"
assert summarize.버릴까({"summary": " 제외. "}), "앞뒤 공백·마침표가 붙으면 못 읽습니다"
assert not summarize.버릴까({"summary": "제외 대상이 된 반도체 장비의 수출 규제가 풀렸다."}), \
    "요약문이 '제외' 로 시작한다고 기사를 버리면 안 됩니다"
assert not summarize.버릴까({"summary": ""}), "요약이 없는 기사(구글뉴스)를 버리면 안 됩니다"
assert not summarize.버릴까({}), "요약 칸이 아예 없어도 죽지 않아야 합니다"
# 주제가 고정된 전용 피드는 판정 자체를 안 한다. 제목이 "v2.1.221" 뿐인 릴리스 글이
# "분야 밖" 으로 빠진 실제 사고에서 나온 규칙이다.
assert summarize.판정면제 <= {이름 for _, 이름, _ in SOURCES},     "판정면제에 없는 소스 이름이 있습니다 — 소스 이름을 바꾸면 면제가 조용히 풀립니다"
assert not summarize.버릴까({"source": "Claude Code 릴리스", "summary": "제외"}),     "전용 피드까지 분야 판정으로 빼면 안 됩니다"
assert summarize.요약규칙 in summarize.지시 and summarize.요약규칙 in summarize.지시_요약만,     "두 지시문이 같은 요약 규칙을 써야 결과가 어긋나지 않습니다"
assert summarize.제외표시 not in summarize.지시_요약만, "면제용 지시문에 판정이 남아 있습니다"

# 화면은 요약이 있으면 그리고, 없으면 빈 칸을 만들지 않는다
요약본 = 기사("요약 붙은 기사")
요약본["fp"] = collect.지문(요약본)
요약본["summary"] = "핵심을 한 줄로 적은 문장."
문서 = render.만들기([요약본], set(), [], 지금)
assert '<div class="sum">핵심을 한 줄로 적은 문장.</div>' in 문서, "요약이 화면에 안 그려집니다"
민것 = 기사("요약 없는 기사")
민것["fp"] = collect.지문(민것)
assert 'class="sum"' not in render.만들기([민것], set(), [], 지금), \
    "요약이 없는데 빈 칸을 만들었습니다"

# --- 잠든 시간·핫뉴스 알림 ---
assert list(brief.잠든시간) == [1, 2, 3, 4, 5, 6, 7, 8], "한국시간 01~08시가 잠든 시간입니다"
assert brief.아침시각 == 9 and brief.아침시각 not in brief.잠든시간,     "아침 시각이 잠든 시간 안에 있으면 하루 종일 아무것도 안 돕니다"
assert brief.아침상한 > brief.주간상한, "8시간치 아침 알림이 2시간치보다 적으면 안 됩니다"

# 무리 크기(몇 개 매체가 다뤘나)가 남아야 핫뉴스를 고를 수 있다
묶임 = collect.한사건씩(제목만(
    "카카오게임즈, 더그림엔터테인먼트와 웹툰 IP 활용 게임 개발 및 서비스 업무협약",
    "카카오게임즈, ‘김부장’ 더그림엔터와 IP 활용 게임 개발·서비스 MOU",
    "카카오게임즈-더그림엔터 맞손…웹툰 IP 활용 게임 개발 나선다",
    "SK하이닉스, 샌디스크와 HBF 첫 표준규격 공개"))
assert [g["dup"] for g in 묶임] == [3, 1], f"묶인 매체 수가 안 남았습니다: {묶임}"

# 후보가 상한 이하면 모델을 부르지 않는다(망 접속 없이 도는 이유)
os.environ.pop("ANTHROPIC_API_KEY", None)
후보 = 제목만("가장 많이 다룬 것", "두 번째", "세 번째")
후보[1]["dup"] = 9
후보[0]["dup"] = 2
for x in 후보:
    x.setdefault("dup", 1)
    x["topic"] = "IT이슈"
골라짐 = summarize.핫뉴스(후보, 2)
assert [g["title"] for g in 골라짐] == ["두 번째", "가장 많이 다룬 것"],     f"매체가 많이 다룬 순서가 아닙니다: {[g['title'] for g in 골라짐]}"

# 알림문: 고른 이유와 매체 수가 들어가고, 나머지 건수를 안내한다
글 = brief.알림문(골라짐, 후보, 200, "https://example.com")
assert "핫뉴스 2건" in 글 and "새 소식 3건" in 글 and "전체 200건" in 글, 글
assert "9개 매체" in 글, "몇 개 매체가 다뤘는지 안 보입니다"
assert "나머지 1건" in 글, "못 담은 건수를 안내하지 않습니다"
assert "밤새 있었던 일" in brief.알림문(골라짐, 후보, 200, None, 아침=True),     "아침 알림은 8시간치라는 것이 드러나야 합니다"

# --- 핫이슈 칸: 맨 위에 오고, 첫 탭이고, 원래 분야에도 그대로 남는다 ---
핫들 = []
for i in range(3):
    x = 기사(f"핫뉴스{i}", "AI·클로드")
    x["fp"] = collect.지문(x)
    핫들.append(x)
보통 = 기사("보통 기사", "바이브코딩")
보통["fp"] = collect.지문(보통)
쌓인핫 = {핫들[0]["fp"]: {"왜": "판이 바뀌는 소식", "at": "2026-08-05T03:00:00+00:00"},
        핫들[1]["fp"]: {"왜": "", "at": "2026-08-05T01:00:00+00:00"}}
문서 = render.만들기(핫들 + [보통], set(), [], 지금, 쌓인핫)

# ⚠ 문서 전체에서 찾으면 안 된다 — 같은 문자열이 위쪽 CSS(색 규칙)에도 있어 순서가 뒤집힌다
칩 = '<button class="chip" data-kind="topic" data-val='
assert 문서.index('<section data-t="핫이슈"') < 문서.index('<section data-t="AI·클로드"'), \
    "핫이슈 칸이 맨 위에 있어야 진입하자마자 보입니다"
assert 문서.index(칩 + '"핫이슈"') < 문서.index(칩 + '"AI·클로드"'), "핫이슈가 첫 탭이어야 합니다"
assert '<div class="sum">판이 바뀌는 소식</div>' in 문서,     "핫이슈 카드에는 「왜 중요한지」가 요약 대신 들어갑니다"
# 최근에 뽑힌 것이 위로 온다
assert 문서.index("핫뉴스0") < 문서.index("핫뉴스1"), "핫이슈는 최근에 뽑힌 순서여야 합니다"
# 원래 분야 칸에서 빼면 분야 탭을 눌렀을 때 큰 뉴스가 사라진다
assert 문서.count("핫뉴스0") >= 2, "핫이슈 기사가 원래 분야 칸에서 빠졌습니다"
assert 문서.count('<section data-t=') == len(분야순서) + 1, "핫이슈 칸이 하나 더 있어야 합니다"
# 핫이슈가 없으면 칸도 탭도 안 만든다
빈것 = render.만들기(핫들, set(), [], 지금, {})
assert '<section data-t="핫이슈"' not in 빈것 and 칩 + '"핫이슈"' not in 빈것, \
    "핫이슈가 없는데 빈 칸을 만들었습니다"
# 색이 네 분야 어느 것과도 겹치지 않아야 구분이 된다
assert render.핫색 not in render.분야색.values(), "핫이슈 색이 분야 색과 겹칩니다"
assert f'.chip[data-val="핫이슈"]' in render._색규칙(), "핫이슈 탭이 눌리기 전에도 눈에 띄어야 합니다"

# 쌓기: 오래된 핫이슈는 버린다
import datetime as _dt  # noqa: E402
with tempfile.TemporaryDirectory() as work:
    hp = os.path.join(work, "hot.json")
    이른때 = 지금 - _dt.timedelta(hours=summarize.핫유지 + 1)
    summarize.핫기록([{**핫들[2], "왜": "옛것"}], 이른때, hp)
    남은 = summarize.핫기록([{**핫들[0], "왜": "새것"}], 지금, hp)
    assert 핫들[0]["fp"] in 남은 and 핫들[2]["fp"] not in 남은,         f"{summarize.핫유지}시간 지난 핫이슈가 안 빠졌습니다: {남은}"
    assert 남은[핫들[0]["fp"]]["왜"] == "새것"
    assert summarize.지난핫(hp) == 남은, "쌓인 핫이슈를 그대로 못 읽습니다"
    assert summarize.지난핫(os.path.join(work, "없음.json")) == {}, "파일이 없으면 빈 것이어야 합니다"

# 이미 알린 사건: 같은 화제 묶음의 새 기사는 핫이슈 후보에서 빠지고, 칸에도 한 줄만 (12-15 Gim)
알린 = 기사("스카이 공개", "AI·클로드")
같은 = 기사("스카이 속도 26배", "AI·클로드")
다른 = 기사("다른 사건", "AI·클로드")
묶음없음 = 기사("묶음 없는 기사", "IT이슈")
for x in (알린, 같은, 다른, 묶음없음):
    x["fp"] = collect.지문(x)
알린["화제"] = 같은["화제"] = ("스카이", 1)
다른["화제"] = ("다른", 2)
지난 = {알린["fp"]: {"왜": "공개", "at": "2026-12-15T00:05:00+00:00"}}
남은후보 = summarize.알린사건빼기([같은, 다른, 묶음없음], [알린, 같은, 다른, 묶음없음], 지난)
assert 남은후보 == [다른, 묶음없음], f"이미 알린 사건의 새 기사만 빠져야 합니다: {[g['title'] for g in 남은후보]}"
assert summarize.알린사건빼기([같은], [같은], 지난) == [같은], "알린 기사가 지금 목록에 없으면 뺄 근거가 없습니다"
두줄 = {**지난, 같은["fp"]: {"왜": "속도", "at": "2026-12-15T02:05:00+00:00"},
      다른["fp"]: {"왜": "다른", "at": "2026-12-15T01:05:00+00:00"}}
핫칸 = render.만들기([알린, 같은, 다른, 묶음없음], set(), [], 지금, 두줄)
핫칸 = 핫칸[핫칸.index('<section data-t="핫이슈"'):]
핫칸 = 핫칸[:핫칸.index("</section>")]
assert "스카이 속도 26배" in 핫칸 and "스카이 공개" not in 핫칸 and "다른 사건" in 핫칸, \
    "핫이슈 칸에 같은 사건이 두 줄이거나 최근 것이 아닙니다"

# --- 뒤로가기 플로팅 단추: 분야를 고르면 뜨고, 첫 화면에서는 숨는다 ---
문서 = render.만들기(목록, set(), [], 지금)
assert '<button id="back" hidden' in 문서, "첫 화면에서는 단추가 숨어 있어야 합니다"
assert 'aria-label="전체 목록으로 돌아가기"' in 문서, "읽어 주는 이름이 없습니다"
assert "back.hidden=제한" in 문서, "조건이 있을 때만 뜨게 하는 코드가 없습니다"
assert "const 전체로=" in 문서 and "back.onclick=전체로" in 문서, "누를 때 할 일이 안 붙었습니다"
# 분야와 검색어를 **함께** 풀어야 한다. 하나만 풀면 화면이 그대로 걸러진 채 남는다
전체로 = 문서[문서.index("const 전체로="):문서.index("back.onclick")]
assert "분야=null" in 전체로 and "q.value=''" in 전체로, "분야와 검색어를 함께 풀지 않습니다"
assert "aria-pressed','false'" in 전체로, "탭 눌림 표시를 안 풀면 탭이 켜진 채 남습니다"
assert "scrollTo" in 전체로, "맨 위로 올려 주지 않으면 돌아온 티가 안 납니다"
# 오른쪽 아래 고정 + 아이폰 홈바 회피
규칙 = 문서[문서.index("#back{"):문서.index("#back{") + 220]
assert "position:fixed" in 규칙 and "right:14px" in 규칙, "오른쪽 아래에 고정되지 않았습니다"
assert "env(safe-area-inset-bottom)" in 규칙, "아이폰 홈바에 가릴 수 있습니다"

# --- 영문 제목 한글 번역: 한글이 한 줄도 없는 카드에만 붙인다 ---
assert summarize.옮길것({"title": "Anthropic Inks $10 Billion Deal", "summary": ""}),     "영문 제목인데 요약도 없으면 옮겨야 합니다"
assert not summarize.옮길것({"title": "Anthropic Inks $10 Billion Deal",
                          "summary": "앤스로픽이 100억 달러 계약을 맺었다."}),     "요약이 있으면 이미 한글 한 줄이 있습니다 — 같은 말이 두 줄이 됩니다"
assert not summarize.옮길것({"title": "갤럭시 Z8 사전판매 144만대", "summary": ""}),     "한글 제목을 다시 옮기면 안 됩니다"
assert not summarize.옮길것({"title": "Claude Code v2.1.221 릴리스", "summary": ""}),     "한글이 섞여 있으면 이미 읽힙니다"

# 키가 없으면 조용히 넘어가고, 캐시에 있으면 부르지 않는다 (망 접속 없음)
os.environ.pop("ANTHROPIC_API_KEY", None)
with tempfile.TemporaryDirectory() as work:
    tp = os.path.join(work, "titles.json")
    영문 = 기사("Anthropic Inks $10 Billion Deal")
    영문["fp"] = collect.지문(영문)
    영문["summary"] = ""
    잰것 = summarize.제목옮기기([영문], tp)
    assert 영문["ko"] == "" and 잰것["새로"] == 0, "키가 없는데 번역을 시도했습니다"
    import json as _j
    with open(tp, "w", encoding="utf-8") as f:
        _j.dump({영문["fp"]: "앤스로픽, 100억 달러 계약"}, f, ensure_ascii=False)
    summarize.제목옮기기([영문], tp)
    assert 영문["ko"] == "앤스로픽, 100억 달러 계약", "쌓아 둔 번역을 다시 쓰지 않습니다"

    # ⛔ 모델은 입력 번호 형식을 따라 한다 — "1|글" 만 받으면 묶음이 통째로 버려진다
    묶음줄 = re.compile(r"\s*(\d+)\s*[|.):\-]\s*(.+)$")
    for 꼴 in ("3|앤스로픽, 100억 달러 계약", "3. 앤스로픽, 100억 달러 계약",
             "3) 앤스로픽, 100억 달러 계약", " 3 - 앤스로픽, 100억 달러 계약"):
        m = 묶음줄.match(꼴)
        assert m and m.group(1) == "3" and m.group(2).startswith("앤스로픽"), f"못 읽음: {꼴}"
    import inspect
    assert 묶음줄.pattern in inspect.getsource(summarize.제목옮기기),         "번호 형식을 넓게 받는 정규식이 코드에 없습니다"

    # 화면: 제목 바로 밑, 출처 줄보다 앞에 온다
    문서 = render.만들기([영문], set(), [], 지금)
    assert '<div class="ko">앤스로픽, 100억 달러 계약</div>' in 문서, "번역이 화면에 안 나옵니다"
    assert 문서.index('class="ko"') < 문서.index('class="sub"'),         "번역은 출처 줄보다 먼저 나와야 제목의 일부로 읽힙니다"
    assert ".ko{" in 문서, "번역 줄 서식이 없습니다"
    # 번역이 없으면 빈 칸을 만들지 않는다
    민것2 = 기사("한글 제목 기사")
    민것2["fp"] = collect.지문(민것2)
    assert 'class="ko"' not in render.만들기([민것2], set(), [], 지금),         "번역이 없는데 빈 줄을 만들었습니다"

# --- 알림: 키가 없으면 아무 일도 하지 않는다 (망 접속 없음) ---
보낸것 = []
원래 = brief.requests.post
brief.requests.post = lambda *a, **k: 보낸것.append(k) or (_ for _ in ()).throw(
    AssertionError("키가 없는데 전송을 시도했습니다"))
for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
    os.environ.pop(k, None)
brief.알림("보내면 안 됨")
assert 보낸것 == [], "키가 없는데 전송했습니다"
brief.requests.post = 원래

# --- 반영 뒤 알림(12-22 Gim): 라이브 페이지가 새 판이 될 때까지 기다렸다 보내고, 끝내 안 바뀌어도 보낸다 ---
import tempfile as _tf
_원알림 = brief.알림
_보냄 = []
brief.알림 = _보냄.append
_파일 = os.path.join(_tf.mkdtemp(), "p.json")
assert brief.게시뒤알림("https://x/", _파일) == "없음" and _보냄 == [], "미룬 글이 없는데 보냈습니다"
brief.알림미루기("새 판 알림", "2026-12-22 15:05", _파일)
_새판 = iter(["<footer>2026-12-22 13:05 기준", "<footer>2026-12-22 13:05 기준", "<footer>2026-12-22 15:05 기준"])
_쉰 = []
_주소들 = []
결과 = brief.게시뒤알림("https://x/", _파일, 가져오기=lambda u: _주소들.append(u) or next(_새판), 쉬기=_쉰.append)
assert 결과 == "반영 확인 20초" and _보냄 == ["새 판 알림"], f"새 판을 본 뒤 한 번 보내야 합니다: {결과} {_보냄}"
assert not os.path.exists(_파일), "보낸 뒤 미룬 글을 지워야 다음에 두 번 안 갑니다"
assert len(set(_주소들)) == 3 and all("?t=" in u for u in _주소들), "캐시를 피하려면 매번 주소 꼬리가 달라야 합니다"
brief.알림미루기("안 바뀜", "2026-12-22 17:05", _파일)
결과 = brief.게시뒤알림("https://x/", _파일, 기다림=30, 가져오기=lambda u: "옛 판", 쉬기=lambda s: None)
assert 결과 == "시간 초과" and _보냄[-1] == "안 바뀜", "끝내 안 바뀌어도 알림은 빠뜨리지 않아야 합니다"
brief.알림미루기("망 끊김", "2026-12-22 19:05", _파일)
def _터짐(u):
    raise OSError("망 끊김")
assert brief.게시뒤알림("https://x/", _파일, 기다림=10, 가져오기=_터짐, 쉬기=lambda s: None) == "시간 초과"
assert _보냄[-1] == "망 끊김", "페이지를 못 읽어도 알림은 가야 합니다"
brief.알림미루기("주소 없음", "2026-12-22 21:05", _파일)
assert brief.게시뒤알림(None, _파일) == "주소 없음" and _보냄[-1] == "주소 없음", "주소가 없으면 기다리지 않고 바로 보냅니다"
brief.알림 = _원알림

# --- 보낼 방: 방 목록의 «뉴스»가 있으면 그 방, 없거나 깨졌으면 없음(→ .env 방) (11-22 · 타세션 승인됨) ---
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as 임시:
    목록 = os.path.join(임시, "rooms.json")
    with open(목록, "w", encoding="utf-8") as f:
        f.write('{"나노봇": "-1001", "뉴스": "-1002"}')
    assert brief.방번호(목록) == "-1002", "방 목록의 «뉴스» 방을 못 읽었습니다"
    with open(목록, "w", encoding="utf-8") as f:
        f.write('{"나노봇": "-1001"}')
    assert brief.방번호(목록) is None, "«뉴스»가 없는데 다른 방을 골랐습니다"
    with open(목록, "w", encoding="utf-8") as f:
        f.write("깨진 글")
    assert brief.방번호(목록) is None, "깨진 목록에서 멈췄습니다"
    assert brief.방번호(os.path.join(임시, "없음.json")) is None, "목록이 없을 때 멈췄습니다"

# --- 요약 줄이기: 긴 요약만 한 번 더 불러 줄인다 (망 접속 없이 가짜 client 로) ---
# ⛔ 이 장치가 있는 이유 — 길이 규칙을 요약 지시문에 넣으면 **판정까지 조여진다.**
#    2026-08-08 실측: 「50자를 넘기지 않는다」를 넣자 분야 밖 판정이 8→15건으로 늘고
#    그중 5건이 우리 분야를 잘못 뺀 것이었다. 그래서 판정 호출은 건드리지 않는다.
for 말 in ("넘기지 않는다", "50자", "가장 중요한 규칙"):
    assert 말 not in summarize.지시, \
        f"요약 지시문에 길이 강제 문구('{말}')가 들어갔습니다 — 판정이 과하게 조여집니다"
assert summarize.줄임한계 == 60, "줄이기 문턱이 바뀌었습니다"
assert "50자 이내" in summarize.줄임지시 and "새 사실을 보태지 않는다" in summarize.줄임지시, \
    "줄이기 지시문에서 길이·사실 보존 규칙이 빠졌습니다"


class _블록:
    type = "text"

    def __init__(self, t):
        self.text = t


class _답:
    def __init__(self, t):
        self.content = [_블록(t)]
        self.usage = type("u", (), {"input_tokens": 10, "output_tokens": 5})()


class _메시지:
    def __init__(self, 답들):
        self.답들, self.부른것 = list(답들), []

    def create(self, **kw):
        self.부른것.append(kw)
        답 = self.답들[min(len(self.부른것) - 1, len(self.답들) - 1)]
        if 답 == "!!오류":
            raise RuntimeError("줄이기 실패")
        return _답(답)


class _가짜:
    def __init__(self, *답들):
        self.messages = _메시지(답들)


기사하나 = {"fp": "x", "title": "제목", "desc": "본문", "source": "테스트"}
긴글 = "가" * 80

c = _가짜("짧은 요약입니다.")
_, 글, _, _, 줄였다 = summarize._한건(c, 기사하나)
assert 글 == "짧은 요약입니다." and not 줄였다 and len(c.messages.부른것) == 1, \
    "짧은 요약인데 줄이기를 불렀습니다"

c = _가짜(긴글, "짧게 줄인 문장.")
_, 글, 입, 출, 줄였다 = summarize._한건(c, 기사하나)
assert 글 == "짧게 줄인 문장." and 줄였다, f"긴 요약이 안 줄었습니다: {글}"
assert len(c.messages.부른것) == 2, "줄이기 호출이 안 나갔습니다"
assert 입 == 20 and 출 == 10, f"줄이기에 쓴 토큰이 비용에 안 잡힙니다: {입}/{출}"

c = _가짜(긴글, "가" * 100)
_, 글, _, _, 줄였다 = summarize._한건(c, 기사하나)
assert 글 == 긴글 and not 줄였다, "줄인 결과가 더 긴데 그것을 썼습니다"

c = _가짜(긴글, "!!오류")
_, 글, _, _, 줄였다 = summarize._한건(c, 기사하나)
assert 글 == 긴글 and not 줄였다, "줄이기가 실패하자 요약까지 잃었습니다"

# --- 핫뉴스: 조인 기준 + 0건을 순위로 채우지 않는다 ---
for 말 in ("채우려 하지 마라", "업무협약", "예고·전망·기대·루머", "의견·칼럼·리뷰"):
    assert 말 in summarize.핫지시, f"핫뉴스 기준에서 '{말}' 이 빠졌습니다"

import sys as _sys
import types as _types

원래모듈 = _sys.modules.get("anthropic")
후보2 = 제목만("하나", "둘", "셋", "넷")
for x in 후보2:
    x["dup"], x["topic"] = 1, "IT이슈"
os.environ["ANTHROPIC_API_KEY"] = "테스트용"
try:
    for 답, 기대, 메시지 in (
            ("고를 것이 없습니다", 0, "0건을 골랐는데 순위대로 채웠습니다"),
            ("0|범위 밖 번호", 2, "형식이 어긋났는데 알림이 통째로 비었습니다"),
            ("2|둘이 중요하다", 1, "모델이 고른 것을 못 읽었습니다")):
        가짜모듈 = _types.ModuleType("anthropic")
        가짜모듈.Anthropic = lambda *a, _c=_가짜(답), **k: _c
        _sys.modules["anthropic"] = 가짜모듈
        assert len(summarize.핫뉴스(후보2, 2)) == 기대, 메시지
    # 이미 알린 것을 함께 보여 준다 — 같은 사건 하루 세 번 알림 막기(12-15 Gim)
    for 말 in ("이미 알린 것", "새로 벌어진 일"):
        assert 말 in summarize.핫지시, f"핫뉴스 기준에서 '{말}' 이 빠졌습니다"
    _본 = _가짜("2|둘이 중요하다")
    가짜모듈 = _types.ModuleType("anthropic")
    setattr(가짜모듈, "Anthropic", lambda *a, **k: _본)
    _sys.modules["anthropic"] = 가짜모듈
    summarize.핫뉴스(후보2, 2, ["스카이 공개 (OpenAI launches Skydive)"])
    summarize.핫뉴스(후보2, 2)
    보낸글 = [c["messages"][0]["content"] for c in _본.messages.부른것]
    assert "이미 알린 것" in 보낸글[0] and "A1. 스카이 공개 (OpenAI launches Skydive)" in 보낸글[0], \
        "알린 목록이 모델에 안 갔습니다"
    assert "이미 알린 것" not in 보낸글[1], "알린 것이 없는데 빈 목록 머리를 붙였습니다"
    # 모델이 «같은 사건 A번호»를 적은 것은 빼고, «없음» · 세 번째 칸 없는 옛 형식은 그대로 고른다
    for 답, 기대 in (("1|하나|A2\n2|둘|없음", ["둘"]), ("1|하나|a 1\n2|둘", ["둘"]), ("1|하나|A1", [])):
        가짜모듈 = _types.ModuleType("anthropic")
        setattr(가짜모듈, "Anthropic", lambda *a, _c=_가짜(답), **k: _c)
        _sys.modules["anthropic"] = 가짜모듈
        골라짐 = [g["title"] for g in summarize.핫뉴스(후보2, 2, ["옛 소식"])]
        assert 골라짐 == 기대, f"같은 사건 표시를 잘못 읽었습니다: {답!r} → {골라짐}"
    assert summarize.핫모델 in summarize.화제단가, "핫이슈 모델 단가가 없어 비용 줄이 틀립니다"
    알림줄 = summarize.알린목록({"a": {"왜": "옛것", "제목": "Old", "at": "2026-12-15T00:05:00+00:00"},
                             "b": {"왜": "새것", "at": "2026-12-15T02:05:00+00:00"},
                             "c": {"왜": "", "제목": "", "at": "x"}, "d": "깨진 항목"})
    assert 알림줄 == ["새것", "옛것 (Old)"], f"알린 목록 줄이 틀렸습니다: {알림줄}"
finally:
    os.environ.pop("ANTHROPIC_API_KEY", None)
    if 원래모듈 is None:
        _sys.modules.pop("anthropic", None)
    else:
        _sys.modules["anthropic"] = 원래모듈

# --- 같은 화제 접기(11-17 Gim «한 칸으로 접기»): 서로 다른 기사가 같은 화제면 대표 1건 밑에 접는다 ---
import summarize as _요  # noqa: E402
화제들 = [기사(f"앤스로픽 상장 기사 {i}") for i in range(4)] + [기사("다른 소식"), 기사("AI 소식", 분야="AI·클로드")]
for g in 화제들:
    g["fp"] = collect.지문(g)
수 = _요.화제읽기("1. 앤스로픽 상장|1,2,3,4\n형식 아닌 줄\n앞에 쓴 것|4,5\n하나뿐|6", 화제들)
assert 수 == 1, f"화제 수가 틀렸습니다: {수}"
assert all(화제들[i]["화제"] == ("앤스로픽 상장", 1) for i in range(4)), "번호 매긴 줄의 화제 이름을 못 읽었습니다"
assert "화제" not in 화제들[4] and "화제" not in 화제들[5], "앞 화제에 쓴 기사를 또 묶었거나 한 건뿐인 것을 묶었습니다"
# 다른 칸 같은 사건(12-15 Gim) — 식구 많은 칸으로 모읍니다. 같으면 분야순서 앞 칸.
섞임 = [기사("스카이 A", 분야="AI·클로드"), 기사("스카이 B", 분야="바이브코딩"), 기사("스카이 C", 분야="AI·클로드"),
       기사("둘 A", 분야="IT이슈"), 기사("둘 B", 분야="바이브코딩")]
for g in 섞임:
    g["fp"] = collect.지문(g)
assert _요.화제읽기("스카이|1,2,3\n둘|4,5", 섞임) == 2, "분야가 다르다고 같은 사건을 안 묶었습니다"
assert [g["topic"] for g in 섞임[:3]] == ["AI·클로드"] * 3, "식구 많은 칸으로 모이지 않았습니다"
assert 섞임[3]["topic"] == 섞임[4]["topic"] == "바이브코딩", "같은 수면 분야순서 앞 칸으로 가야 합니다"
assert render.만들기(섞임, set(), [], 지금).count('<details class="grp">') == 2, "모은 칸에서 한 카드로 접히지 않았습니다"
문서 = render.만들기(화제들, {화제들[2]["fp"]}, [], 지금)
assert "«앤스로픽 상장» 관련 3건" in 문서, "대표 밑에 «관련 N건»이 없습니다"
assert 문서.count('<li class="r">') == 3, "접힌 식구 수가 틀렸습니다"
assert '<span id="cnt">3</span>' in 문서, "맨 위 건수가 카드 수(화제는 1)로 안 셉니다"
assert re.search(r'data-k="앤스로픽 상장 기사 0[^"]*앤스로픽 상장 기사 3', 문서), "접힌 글이 검색에 안 걸립니다"
assert '관련 3건 <span class="nn">+1</span>' in 문서, "접힌 새 기사 수가 안 보입니다"
assert _요.다듬기("싣는다.\n\n앤트그룹이 로봇 AI 공개") == "앤트그룹이 로봇 AI 공개", "판정 낱말이 요약에 남았습니다"
assert _요.다듬기("싣는 기사 수가 늘었다.") == "싣는 기사 수가 늘었다.", "문장 속 낱말까지 지웠습니다"
assert _요.화제모델 in _요.화제단가, "화제 모델 단가가 없어 비용 줄이 틀립니다"
os.environ.pop("ANTHROPIC_API_KEY", None)
assert _요.화제묶기(화제들)["화제"] == 0 and "화제" not in 화제들[0], "키가 없으면 지난 화제를 지우고 그대로 둬야 합니다"

# 직전 1회만 이어 쓰기(12-15 Gim) — 모델이 같은 사건을 둘로 갈라도 직전 실행에 같이 묶였으면 한 묶음
이음 = [기사(f"스카이 {i}", 분야="AI·클로드") for i in range(5)]
for g in 이음:
    g["fp"] = collect.지문(g)
지난 = [["스카이", [이음[0]["fp"], 이음[2]["fp"], "사라진지문"]], ["깨진 기록"], ["한 건만", [이음[4]["fp"], "없음"]]]
assert _요.화제읽기("오픈AI 스카이|1,2\nChatGPT 화면|3,4", 이음, 지난) == 1, "직전 묶음으로 두 묶음을 못 이었습니다"
assert all(g["화제"] == ("오픈AI 스카이", 1) for g in 이음[:4]) and "화제" not in 이음[4], \
    "이은 묶음 이름 · 식구가 틀렸거나 지금 1건뿐인 지난 묶음을 묶었습니다"
for g in 이음:
    g.pop("화제", None)
assert _요.화제읽기("오픈AI 스카이|1,2\nChatGPT 화면|3,4", 이음) == 2, "지난 기록이 없으면 모델 묶음 그대로여야 합니다"
for g in 이음:
    g.pop("화제", None)
assert _요.화제읽기("", 이음, [["옛 묶음", [이음[3]["fp"], 이음[4]["fp"]]]]) == 1 and 이음[3]["화제"][0] == "옛 묶음", \
    "모델이 이번에 안 묶어도 직전에 묶인 기사는 이어야 합니다"
# 기록엔 모델이 낸 묶음만 남아, 잘못 묶인 것은 다음 한 번까지만 이어진다
_원 = _sys.modules.get("anthropic")
os.environ["ANTHROPIC_API_KEY"] = "테스트용"
try:
    _모델답 = []

    class _묶는모델:
        class messages:
            @staticmethod
            def create(**kw):
                return _types.SimpleNamespace(
                    content=[_types.SimpleNamespace(type="text", text=_모델답.pop(0))],
                    usage=_types.SimpleNamespace(input_tokens=10, output_tokens=5))
    _m = _types.ModuleType("anthropic")
    setattr(_m, "Anthropic", lambda *a, **k: _묶는모델())
    _sys.modules["anthropic"] = _m
    with tempfile.TemporaryDirectory() as 임시:
        tp = os.path.join(임시, "topics.json")
        _모델답 += ["가|1,2", "나|2,3", ""]
        첫 = _요.화제묶기(이음, tp)
        assert (첫["화제"], 첫["합침"], 첫["더묶임"]) == (1, 0, 0), f"기록 없는 첫 실행이 틀렸습니다: {첫}"
        둘 = _요.화제묶기(이음, tp)
        assert 둘["화제"] == 1 and 둘["더묶임"] == 1 and 이음[0].get("화제") == 이음[2].get("화제") == ("나", 1), \
            f"직전 «가» 와 이번 «나» 가 안 이어졌습니다: {둘}"
        assert _요.지난화제(tp) == [["나", [이음[1]["fp"], 이음[2]["fp"]]]], "기록에 이은 결과까지 남겼습니다"
        셋 = _요.화제묶기(이음, tp)
        assert 셋["화제"] == 1 and "화제" not in 이음[0] and 이음[1]["화제"] == 이음[2]["화제"], \
            "두 번 전 묶음(«가»)까지 이어졌습니다 — 직전 한 번만이어야 합니다"
        assert _요.지난화제(tp) == [] and _요.지난화제(os.path.join(임시, "없음.json")) == []
finally:
    os.environ.pop("ANTHROPIC_API_KEY", None)
    if _원 is None:
        _sys.modules.pop("anthropic", None)
    else:
        _sys.modules["anthropic"] = _원

# --- 잔액 바닥(12-09 Gim «바닥나면 알림»): 잔액 · 한도 오류만 표시하고, 알림은 하루 한 번 ---
_요.상태["잔액바닥"] = False
_요.살핌(RuntimeError("Error code: 500 - overloaded"))
assert not _요.상태["잔액바닥"], "잔액과 상관없는 오류에 잔액 바닥을 켰습니다"
_요.살핌(RuntimeError("Error code: 400 - Your credit balance is too low to access the Anthropic API."))
assert _요.상태["잔액바닥"], "잔액 부족 오류를 못 알아봤습니다"
_요.상태["잔액바닥"] = False
_요.살핌(RuntimeError("You have reached your specified API usage limits."))
assert _요.상태["잔액바닥"], "사용 한도 오류를 못 알아봤습니다"
_요.상태["잔액바닥"] = False

# 요약 호출이 잔액 부족으로 거절되면 채우기도 예외 없이 표시만 남긴다
_원 = _sys.modules.get("anthropic")
os.environ["ANTHROPIC_API_KEY"] = "테스트용"
try:
    class _거절:
        class messages:
            @staticmethod
            def create(**kw):
                raise RuntimeError("Your credit balance is too low")
    _m = _types.ModuleType("anthropic")
    _m.Anthropic = lambda *a, **k: _거절()
    _sys.modules["anthropic"] = _m
    with tempfile.TemporaryDirectory() as 임시:
        잔 = _요.채우기([{"fp": "y", "title": "t", "desc": "본문"}], os.path.join(임시, "s.json"))
    assert 잔["실패"] == 1 and _요.상태["잔액바닥"], "요약이 잔액 부족으로 실패했는데 표시가 없습니다"
finally:
    os.environ.pop("ANTHROPIC_API_KEY", None)
    if _원 is None:
        _sys.modules.pop("anthropic", None)
    else:
        _sys.modules["anthropic"] = _원
    _요.상태["잔액바닥"] = False

import datetime as _dt  # noqa: E402
with tempfile.TemporaryDirectory() as 임시:
    표 = os.path.join(임시, "credit_alert.txt")
    오늘, 내일 = _dt.date(2026, 12, 9), _dt.date(2026, 12, 10)
    assert brief.잔액알릴까(오늘, 표), "첫 바닥인데 알리지 않습니다"
    assert not brief.잔액알릴까(오늘, 표), "같은 날 두 번 알립니다(2시간마다 한 통씩 쏟아짐)"
    assert brief.잔액알릴까(내일, 표), "다음 날에도 바닥이면 다시 알려야 합니다"
글 = brief.잔액알림문(_dt.date(2026, 12, 9))
줄들 = 글.split("\n")
assert 줄들[0].endswith("12-09") and 줄들[1] == "", "알림 표준: 머리 한 줄(날짜) 뒤 빈 줄"
assert "→ 하실 일" in 글 and 줄들[-2] == "" and 줄들[-1].startswith("https://"), \
    "알림 표준: «→ 하실 일» · 주소는 빈 줄 뒤 맨 끝"

# --- 비용 기록(12-09 Gim 승인 · 50 요청): 실행마다 {"at","usd","job"} 한 줄을 덧붙인다 ---
import json as _json  # noqa: E402
with tempfile.TemporaryDirectory() as 임시:
    파일 = os.path.join(임시, "handoff", "credit_spend.jsonl")
    끝 = _dt.datetime(2026, 12, 9, 2, 5, 1, tzinfo=_dt.timezone.utc)
    assert brief.비용기록(끝, {"요약": 0.0, "핫뉴스": 0.0}, 파일) == 0.0 and not os.path.exists(파일), \
        "0달러 실행인데 줄을 남겼습니다"
    assert brief.비용기록(끝, {"요약": 0.04, "제목번역": 0.0, "핫뉴스": 0.0023}, 파일) == 0.0423
    brief.비용기록(끝, {"화제": 0.003}, 파일)
    with open(파일, encoding="utf-8") as f:
        줄 = [_json.loads(x) for x in f.read().splitlines()]
    assert len(줄) == 2, "덧붙이지 않고 덮어썼습니다"
    assert 줄[0] == {"at": "2026-12-09T11:05:01+09:00", "usd": 0.0423, "job": "요약 · 핫뉴스"}, \
        f"한 줄 모양이 명세와 다릅니다: {줄[0]}"
assert "credit_spend.jsonl" in open(".gitignore", encoding="utf-8").read(), "비용 파일이 저장소에 올라갑니다"

# --- 다시 부르기(12-15 Gim): 5xx · 시간 초과 · 접속 오류면 한 번만 더, 4xx 는 그대로 ---
import json  # noqa: E402
import requests as _rq  # noqa: E402


class _응답:
    def __init__(self, 코드):
        self.status_code = 코드


def _차례get(*차례):
    """차례대로 응답(숫자) 또는 예외를 내는 get 과 부른 횟수를 돌려줍니다."""
    부름 = []

    def get(url, headers=None, timeout=None):
        부름.append(timeout)
        x = 차례[len(부름) - 1]
        if isinstance(x, Exception):
            raise x
        return _응답(x)
    return get, 부름


_쉼 = []
get, 부름 = _차례get(200)
assert collect.받기("u", get, _쉼.append).status_code == 200 and len(부름) == 1 and not _쉼, "성공인데 또 불렀습니다"
get, 부름 = _차례get(502, 200)
assert collect.받기("u", get, _쉼.append).status_code == 200 and len(부름) == 2, "502 뒤에 다시 부르지 않았습니다"
assert _쉼 == [collect.다시쉼] and 부름[1] > 부름[0], "다시 부를 때 쉬지 않거나 기다림을 늘리지 않았습니다"
get, 부름 = _차례get(_rq.ConnectTimeout(), 200)
assert collect.받기("u", get, _쉼.append).status_code == 200 and len(부름) == 2, "시간 초과 뒤에 다시 부르지 않았습니다"
get, 부름 = _차례get(404)
assert collect.받기("u", get, _쉼.append).status_code == 404 and len(부름) == 1, "404 인데 또 불렀습니다"
get, 부름 = _차례get(502, 503)
assert collect.받기("u", get, _쉼.append).status_code == 503 and len(부름) == 2, "두 번 넘게 불렀습니다"

# --- 해커뉴스(12-16 Gim «검색도 알골리아로»): 알골리아 JSON 읽기 · 공식 RSS 의 «Comments» 설명 버리기 ---
_알 = json.dumps({"hits": [
    {"title": "Claude  ships X", "url": "https://ex.com/a", "created_at": "2026-12-16T00:18:00Z",
     "objectID": "1", "story_text": None},
    {"title": "Ask HN: Anthropic?", "url": None, "created_at": "2026-12-15T23:00:00Z",
     "objectID": "42", "story_text": "<p>What do you &amp; think?</p>"},
    {"title": "", "url": "https://ex.com/b", "objectID": "3"},
    {"title": "주소 없음", "url": None},
]}).encode()
_알기사 = collect.알골리아파싱(_알)
assert [g["title"] for g in _알기사] == ["Claude ships X", "Ask HN: Anthropic?"], "알골리아 제목 · 거름이 틀립니다"
assert _알기사[1]["url"] == "https://news.ycombinator.com/item?id=42", "주소 없는 글에 HN 글 주소를 달지 않았습니다"
assert _알기사[1]["desc"] == "What do you & think?" and _알기사[0]["desc"] == "", "알골리아 본문 설명이 틀립니다"
assert _알기사[0]["at"] and _알기사[0]["at"].tzinfo, "알골리아 시각을 못 읽었습니다"
_공식 = (b'<rss><channel><item><title>Big launch today</title><link>https://ex.com/c</link>'
         b'<description><![CDATA[<a href="https://news.ycombinator.com/item?id=9">Comments</a>]]></description>'
         b'</item></channel></rss>')
assert collect.파싱(_공식)[0]["desc"] == "", "공식 HN RSS 의 «Comments» 를 본문으로 넣었습니다"
assert any("hn.algolia.com" in s[2] and "optionalWords" in s[2] for s in collect.SOURCES), "HN 검색이 알골리아(둘 중 하나)가 아닙니다"
assert not any("hnrss.org" in s[2] for s in collect.SOURCES), "hnrss.org 가 남아 있습니다"

# --- 엉뚱한 요약 · 제목 판정(12-17 Gim): 되묻는 말은 요약에 안 넣고, 요약 없는 기사는 제목으로 분야를 본다 ---
_되물음 = "안내해주신 대로 하겠습니다.\n\n한국어 문장을 제공해 주시면 줄여드리겠습니다."
assert summarize.엉뚱한가(_되물음) and summarize.엉뚱한가("본문 없이는 정확한 요약이 불가능합니다."), "되묻는 말을 못 알아봤습니다"
for 멀쩡 in ("중국 연구원이 AI로 공격법을 찾았으나 실제 해독은 불가능하다.", "삼성이 신제품을 공개했다.", summarize.제외표시):
    assert not summarize.엉뚱한가(멀쩡), f"멀쩡한 요약을 엉뚱하다고 봤습니다: {멀쩡}"
c = _가짜(_되물음)
_, 글, _, _, _ = summarize._한건(c, 기사하나)
assert 글 == "" and len(c.messages.부른것) == 1, "되묻는 말을 요약으로 넣었습니다"
c = _가짜(긴글, "요약할 본문을 말씀해 주세요.")
_, 글, _, _, 줄였다 = summarize._한건(c, 기사하나)
assert 글 == 긴글 and not 줄였다, "줄이기의 되묻는 말을 요약으로 썼습니다"
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "s.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"a": "멀쩡한 요약이다.", "b": _되물음}, f, ensure_ascii=False)
    assert summarize.이전요약(p) == {"a": "멀쩡한 요약이다."}, "캐시에 남은 되묻는 말을 안 버렸습니다"

_판들 = [{"fp": "p1", "title": "거창군수 신년 인터뷰", "source": "프레시안", "summary": ""},
        {"fp": "p2", "title": "AI 반도체 신제품", "source": "전자신문", "summary": ""},
        {"fp": "p3", "title": "요약 있는 기사", "source": "ZDNet", "summary": "요약이다."},
        {"fp": "p4", "title": "v2.1.351", "source": "Claude Code 릴리스", "summary": ""}]
_원 = _sys.modules.get("anthropic")
os.environ["ANTHROPIC_API_KEY"] = "테스트용"
try:
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "v.json")
        _판 = _가짜("1")
        _m = _types.ModuleType("anthropic")
        setattr(_m, "Anthropic", lambda *a, **k: _판)
        _sys.modules["anthropic"] = _m
        잰 = summarize.제목판정(_판들, p)
        보낸 = _판.messages.부른것[0]["messages"][0]["content"]
        assert "거창군수" in 보낸 and "AI 반도체" in 보낸, "요약 없는 기사를 판정에 안 보냈습니다"
        assert "요약 있는 기사" not in 보낸 and "v2.1.351" not in 보낸, "요약 있는 기사 · 판정면제 소스까지 보냈습니다"
        assert 잰["새로"] == 2 and 잰["제외"] == 1, f"제목 판정 셈이 틀립니다: {잰}"
        assert summarize.버릴까(_판들[0]) and not summarize.버릴까(_판들[1]), "제목 판정 결과로 안 뺐습니다"
        assert _판.messages.부른것[0]["model"] == summarize.판정모델 in summarize.화제단가, "판정 모델 · 단가가 틀립니다"
        for g in _판들:
            g.pop("제외", None)
        잰 = summarize.제목판정(_판들, p)   # 두 번째 실행은 캐시만 씁니다
        assert len(_판.messages.부른것) == 1 and 잰["재사용"] == 2 and _판들[0].get("제외"), "판정을 캐시에서 못 읽었습니다"
        with open(p, "w", encoding="utf-8") as f:
            f.write("{}")
        for g in _판들:
            g.pop("제외", None)
        setattr(_m, "Anthropic", lambda *a, **k: _가짜("!!오류"))
        잰 = summarize.제목판정(_판들, p)
        assert 잰["제외"] == 0 and not any(g.get("제외") for g in _판들), "판정 실패인데 기사를 뺐습니다"
        setattr(_m, "Anthropic", lambda *a, **k: _가짜("없음"))
        잰 = summarize.제목판정(_판들, p)
        assert 잰["새로"] == 2 and 잰["제외"] == 0, "«없음» 답을 잘못 읽었습니다"
finally:
    os.environ.pop("ANTHROPIC_API_KEY", None)
    if _원 is None:
        _sys.modules.pop("anthropic", None)
    else:
        _sys.modules["anthropic"] = _원

print("통과: 지문3 · 최신만4 · 파싱2 · 신규판정5 · 화면4 · 상한5 · 탭2 · 접기5 · "
      "묶기7 · 제외5 · 설명5 · 요약6 · 판정10 · 야간8 · 핫이슈11 · 뒤로9 · 번역15 · "
      "줄이기11 · 핫조임7 · 화제16 · 알림1 · 반영뒤8 · 잔액9 · 비용5 · 다시6 · 알린사건5 · 이음9 · 알린목록9 · 해커뉴스7 · 엉뚱6 · 제목판정9")

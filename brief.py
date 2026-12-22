# 수집 → 신규 판정 → 화면 생성 → 텔레그램 알림. 스케줄러가 2시간마다 이 파일을 부릅니다.
import datetime as dt
import json  # 뉴스 방 목록 읽기(타세션 승인됨 11-22)
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

from collect import 기록저장, 모으기, 신규만, 이전기록, 지문  # noqa: E402
from render import 만들기  # noqa: E402
import summarize  # noqa: E402
from summarize import (버릴까, 제목옮기기, 핫기록, 핫뉴스, 화제묶기,  # noqa: E402
                       채우기 as 요약채우기)

OUT = os.path.join("docs", "index.html")  # GitHub Pages 가 docs/ 를 그대로 서빙합니다.
KST = dt.timezone(dt.timedelta(hours=9))

# Gim 이 자는 시간(한국시간 01~08시)에는 아무것도 하지 않습니다 — 알림도, 요약 호출도.
# 그동안 쌓인 것은 09시에 한 번에 처리해 「밤새 있었던 일」로 묶어 알립니다.
잠든시간 = range(1, 9)
아침시각 = 9
주간상한 = 5   # 2시간마다 보내는 알림에 담을 기사 수
아침상한 = 8   # 09시 알림은 8시간치라 조금 더 담습니다


# 뉴스 전용 그룹 «뉴스 브리핑»(2026-11-22 Gim · 77 세션이 고침 — 타세션 승인됨).
# 방 번호는 공용 텔레그램 도구의 방 목록(저장소 밖)에 «뉴스»로 있습니다.
# 목록이 없거나 «뉴스»가 없으면 .env 의 TELEGRAM_CHAT_ID(옛 봇 1:1 대화)로 보냅니다.
방목록 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_TOOLS", "tg-notify", "rooms.local.json")


def 방번호(목록: str = 방목록) -> str | None:
    try:
        with open(목록, encoding="utf-8") as f:
            return json.load(f).get("뉴스") or None
    except (OSError, ValueError):
        return None


def 알림(text: str) -> None:
    """텔레그램으로 한 통 보냅니다. 키가 없으면 아무 일도 하지 않습니다."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID") and (방번호() or os.environ.get("TELEGRAM_CHAT_ID"))
    if not (token and chat):
        return
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=15,
                          data={"chat_id": chat, "text": text,
                                "disable_web_page_preview": "true"})
        if not r.json().get("ok"):
            # 제목에 < > 가 있으면 거부당합니다. 원인을 눈에 보이게 남깁니다.
            print(f"  (알림 거부: {r.json().get('description')})")
    except Exception as e:
        # 알림이 실패해도 수집·화면 생성은 이미 끝나 있어야 합니다.
        print(f"  (알림 전송 실패: {e})")


# 뉴스 알림은 웹 페이지 반영이 끝난 뒤에 보냅니다(12-22 Gim «반영 뒤 보내기»).
# 바로 보내면 링크를 눌렀을 때 1분쯤 옛 판이 보입니다(푸시 15:06 · 반영 15:07:00 실측).
# brief.py 는 글을 이 파일에 남기고, run_brief.bat 이 푸시한 뒤 «--after-publish» 로 불러 보냅니다.
대기알림 = "pending_alert.json"   # 저장소 밖(gitignore)


def 알림미루기(text: str, 기준: str, 파일: str = 대기알림) -> None:
    """기준 = 화면 바닥의 «YYYY-MM-DD HH:MM 기준» 시각. 라이브 페이지에 이 글자가 보이면 보냅니다."""
    with open(파일, "w", encoding="utf-8") as f:
        json.dump({"기준": 기준, "글": text}, f, ensure_ascii=False)


def 게시뒤알림(주소: str | None, 파일: str = 대기알림, 기다림: float = 300, 간격: float = 10,
             가져오기=None, 쉬기=None) -> str:
    """미뤄 둔 알림을 라이브 페이지가 새 판이 된 뒤 보냅니다. 끝내 안 바뀌어도 보냅니다(늦어도 빠뜨리지 않음)."""
    import time
    가져오기 = 가져오기 or (lambda u: requests.get(u, timeout=15, headers={"Cache-Control": "no-cache"}).text)
    쉬기 = 쉬기 or time.sleep
    try:
        with open(파일, encoding="utf-8") as f:
            대기 = json.load(f)
    except (OSError, ValueError):
        return "없음"
    결과 = "주소 없음"
    if 주소:
        표시 = f"{대기['기준']} 기준"
        결과 = "시간 초과"
        for i in range(int(기다림 // 간격) + 1):
            try:
                # 주소 뒤에 매번 다른 꼬리를 붙여 중간 캐시(CDN)의 옛 판을 피합니다.
                if 표시 in 가져오기(f"{주소}{'&' if '?' in 주소 else '?'}t={int(time.time())}{i}"):
                    결과 = f"반영 확인 {int(i * 간격)}초"
                    break
            except Exception:
                pass
            쉬기(간격)
    알림(대기["글"])
    os.remove(파일)
    return 결과


# 실행마다 API 에 쓴 달러 한 줄(2026-12-09 Gim 승인 · 50 세션 요청 — 사용량 띠가 Ultra 크레딧 사용액을 읽음).
# 덧붙이기만 합니다. 저장소에는 올리지 않습니다(gitignore). 명세 정본은 50 넘김 장부 «작업-07».
비용파일 = os.path.join("handoff", "credit_spend.jsonl")


def 비용기록(끝: dt.datetime, 갈래: dict[str, float], 파일: str = 비용파일) -> float:
    """0달러가 아니면 {"at","usd","job"} 한 줄을 덧붙이고 합계를 돌려줍니다. 기록 실패로 실행을 멈추지 않습니다."""
    쓴것 = {k: v for k, v in 갈래.items() if v > 0}
    합 = round(sum(쓴것.values()), 6)
    if 합 <= 0:
        return 0.0
    줄 = {"at": 끝.astimezone(KST).isoformat(timespec="seconds"), "usd": 합, "job": " · ".join(쓴것)}
    try:
        os.makedirs(os.path.dirname(파일) or ".", exist_ok=True)
        with open(파일, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(줄, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"  (비용 기록 실패: {e})")
    return 합


잔액표 = "credit_alert.txt"   # 잔액 바닥 알림을 보낸 날(KST). 하루 한 번만 보냅니다. 저장소 밖(gitignore).
충전주소 = "https://platform.claude.com/settings/billing"


def 잔액알림문(날: dt.date) -> str:
    """알림 글 표준(_TOOLS/tg-notify/README.md): 머리 · 빈 줄 · 항목 · → 하실 일 · 빈 줄 · 주소."""
    return "\n".join([
        f"💳 뉴스 브리핑 잔액 바닥 {날:%m-%d}", "",
        "⛔ 요약 · 제목 번역이 멈췄습니다",
        "· 수집 · 게시 · 알림은 그대로 돕니다",
        "→ 하실 일: 콘솔에서 크레딧 충전", "",
        충전주소])


def 잔액알릴까(날: dt.date, 표: str = 잔액표) -> bool:
    """오늘 처음이면 True 를 돌려주고 오늘 날짜를 적어 둡니다."""
    try:
        with open(표, encoding="utf-8") as f:
            if f.read().strip() == 날.isoformat():
                return False
    except OSError:
        pass
    with open(표, "w", encoding="utf-8") as f:
        f.write(날.isoformat())
    return True


def 알림문(핫: list[dict], 새것: list[dict], 전체: int, 주소: str | None,
         아침: bool = False) -> str:
    머리 = "밤새 있었던 일" if 아침 else "핫뉴스"
    줄 = [f"[뉴스 브리핑] {머리} {len(핫)}건 · 새 소식 {len(새것)}건 (전체 {전체}건)", ""]
    for g in 핫:
        줄.append(f"■ {g['title'][:70]}")
        속 = g.get("왜") or g.get("summary") or ""
        if 속:
            줄.append(f"   {속[:70]}")
        꼬리 = [g["topic"]]
        if g.get("dup", 1) > 1:
            꼬리.append(f"{g['dup']}개 매체")
        줄.append(f"   ({' · '.join(꼬리)})")
        줄.append("")
    남음 = len(새것) - len(핫)
    if 남음 > 0:
        줄.append(f"나머지 {남음}건은 페이지에서 보실 수 있습니다.")
    if 주소:
        줄 += ["", 주소]
    return "\n".join(줄)


def main() -> int:
    지금 = dt.datetime.now(dt.timezone.utc)
    한국시 = 지금.astimezone(KST)
    # ⛔ 수집보다 먼저 막습니다. 수집한 뒤에 막으면 기사가 「이미 본 것」으로 기록돼
    #    아침 알림에서 통째로 빠집니다. 여기서 나가면 상태 파일을 건드리지 않습니다.
    if 한국시.hour in 잠든시간:
        print(f"[{한국시:%Y-%m-%d %H:%M} KST] 잠든 시간({잠든시간.start}~{잠든시간.stop - 1}시)"
              f"이라 건너뜁니다. {아침시각}시에 한 번에 처리합니다.")
        return 0
    아침 = 한국시.hour == 아침시각

    기사, 실패 = 모으기()
    if not 기사:
        # 전부 실패했으면 화면을 빈 것으로 덮어쓰지 않습니다(있던 화면이 더 낫습니다).
        print(f"[{지금:%Y-%m-%d %H:%M}] 수집 0건. 화면을 건드리지 않습니다. 실패: {실패}")
        알림("[뉴스 브리핑] 수집에 실패했습니다. 소스가 전부 응답하지 않습니다.")
        return 1

    for g in 기사:
        g["fp"] = 지문(g)

    잰것 = 요약채우기(기사)
    # 요약이 없는 기사는 제목으로 분야 판정합니다(12-17 Gim). 아래 버릴까가 두 판정을 함께 봅니다.
    판정 = summarize.제목판정(기사)
    # 요약하면서 "분야가 다르다"고 판정한 기사는 여기서 뺍니다. 본문을 읽고 내린 판단이라
    # 제목의 낱말만 보는 제외어보다 정확합니다(제외어는 본문이 없는 기사를 맡습니다).
    # ⚠ 신규 판정보다 **먼저** 빼야 합니다. 뒤로 미루면 뺀 기사가 알림에 그대로 나갑니다.
    버린것 = [g for g in 기사 if 버릴까(g)]
    기사 = [g for g in 기사 if not 버릴까(g)]
    print(f"  요약: 새로 {잰것['새로']}건 · 재사용 {잰것['재사용']}건 · 건너뜀 {잰것['건너뜀']}건"
          + (f" · 줄임 {잰것['줄임']}건" if 잰것.get("줄임") else "")
          + (f" · 실패 {잰것['실패']}건" if 잰것["실패"] else "")
          + (f" · 분야밖 {len(버린것)}건 뺌" if 버린것 else "")
          + (f" · ${잰것['비용']:.4f}" if 잰것["새로"] else ""))
    if 판정["새로"] or 판정["재사용"]:
        print(f"  제목판정: 새로 {판정['새로']}건 · 재사용 {판정['재사용']}건 · 분야밖 {판정['제외']}건"
              + (f" · ${판정['비용']:.4f}" if 판정["새로"] else ""))

    # 요약이 못 붙은 영문 제목에만 한국어 제목을 답니다(요약이 있으면 이미 한글이 한 줄 있습니다).
    옮긴것 = 제목옮기기(기사)
    if 옮긴것["새로"] or 옮긴것["재사용"]:
        print(f"  제목번역: 새로 {옮긴것['새로']}건 · 재사용 {옮긴것['재사용']}건"
              + (f" · ${옮긴것['비용']:.4f}" if 옮긴것["새로"] else ""))

    # 같은 화제(서로 다른 기사)는 화면에서 대표 1건 밑에 접습니다. 기사는 버리지 않습니다.
    묶은것 = 화제묶기(기사)
    if 묶은것["화제"]:
        print(f"  화제: {묶은것['화제']}개로 {묶은것['접힘']}건 접음 · ${묶은것['비용']:.4f}"
              + (f" · 직전 묶음 이음(합침 {묶은것['합침']} · 더 묶임 {묶은것['더묶임']}건)"
                 if 묶은것["합침"] or 묶은것["더묶임"] else ""))

    본것 = 이전기록()
    새것 = 신규만(기사, 본것)

    # 알림에 나갈 핫뉴스를 먼저 고릅니다 — 같은 목록이 화면 맨 위 「핫이슈」 칸이 됩니다.
    # 화면용으로 따로 부르지 않으므로 추가 비용이 없습니다.
    # 이미 알린 사건의 새 기사는 핫이슈 후보에서 뺍니다(같은 사건 알림 두 번 막기 · 12-15 Gim).
    # 묶음으로 못 거른 것(옛 기사가 피드에서 빠짐 · 묶음이 갈림)은 알린 목록을 모델에 보여 줘 거릅니다.
    지난 = summarize.지난핫()
    고를것 = summarize.알린사건빼기(새것, 기사, 지난)
    if len(고를것) < len(새것):
        print(f"  핫이슈: 이미 알린 사건 {len(새것) - len(고를것)}건은 후보에서 뺌")
    핫 = (핫뉴스(고를것, 아침상한 if 아침 else 주간상한, summarize.알린목록(지난))
          if 고를것 else [])
    쌓인핫 = 핫기록(핫, 지금)

    # 요약 · 번역 · 화제 · 핫뉴스 호출 가운데 하나라도 «잔액 부족 · 사용 한도»로 거절되면 하루 한 번 알립니다.
    if summarize.상태["잔액바닥"]:
        print("  ⛔ API 잔액 바닥(또는 사용 한도) — 요약 · 번역이 빠졌습니다")
        if 잔액알릴까(한국시.date()):
            알림(잔액알림문(한국시.date()))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"  # 쓰다 죽어도 이전 화면이 남도록 임시파일에 쓰고 교체합니다.
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(만들기(기사, {지문(g) for g in 새것}, 실패, 지금, 쌓인핫))
    os.replace(tmp, OUT)

    print(f"[{한국시:%Y-%m-%d %H:%M} KST] 전체 {len(기사)}건 · 새 소식 {len(새것)}건 · "
          f"실패 {len(실패)}개 → {OUT}")
    if 실패:
        # 어느 소스가 자주 죽는지 로그만 보고 알 수 있게 이름(오류 종류)을 남깁니다(12-13 Gim).
        print(f"  실패 소스: {' · '.join(실패)}")
    합 = 비용기록(dt.datetime.now(dt.timezone.utc),
               {"요약": 잰것["비용"], "제목판정": 판정["비용"], "제목번역": 옮긴것["비용"],
                "화제": 묶은것["비용"], "핫뉴스": summarize.상태["핫비용"]})
    if 합:
        print(f"  이번 실행 API ${합:.4f} → {비용파일}")
    if 새것:
        print(f"  알림: {'밤새 있었던 일' if 아침 else '핫뉴스'} {len(핫)}건 "
              f"· 화면 핫이슈 칸 {len(쌓인핫)}건")
        알림미루기(알림문(핫, 새것, len(기사), os.environ.get("BRIEF_URL"), 아침), f"{한국시:%Y-%m-%d %H:%M}")
    기록저장(기사, 본것)
    return 0


if __name__ == "__main__":
    if "--after-publish" in sys.argv:
        결과 = 게시뒤알림(os.environ.get("BRIEF_URL"))
        if 결과 != "없음":
            print(f"  알림 보냄: {결과}")
        sys.exit(0)
    sys.exit(main())

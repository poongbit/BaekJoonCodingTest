#!/usr/bin/env python3
"""README의 solved.ac 통계 블록을 갱신한다.

- solved.ac 공식 API(v4)에서 티어·해결 수·랭킹·난이도별 해결 수를 가져온다.
  (비공식 v3는 2026-11-17 공지로 지원이 끝났다.)
- v4는 앱 자격증명이 필요하다. https://backstage.solved.ac/developer/apps 에서
  앱을 만들고, 환경변수 SOLVEDAC_CLIENT_ID / SOLVEDAC_CLIENT_SECRET 로 넘긴다.
  시크릿은 코드나 README에 적지 않는다. (GitHub Actions에서는 저장소 Secrets 사용)
- README에서 건드리는 범위는 START/END 마커 사이뿐이다.
  그 밖의 내용은 손으로 고쳐도 덮어써지지 않는다.
- 티어·해결 수가 그대로면 파일을 건드리지 않는다. (랭킹·날짜만 바뀌는 빈 커밋 방지)
- 표준 라이브러리만 쓴다. Python 3.9 이상.
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

HANDLE = "poongbit"  # solved.ac 사용자명 (백준 아이디와 별개)
API = os.environ.get("SOLVEDAC_API", "https://solved.ac/api/v4").rstrip("/")
CLIENT_ID = os.environ.get("SOLVEDAC_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("SOLVEDAC_CLIENT_SECRET", "").strip()
USER_AGENT = "boj-readme-sync/1.0 (+https://github.com/poongbit/BaekJoonCodingTest)"

README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- STATS:START -->"
END = "<!-- STATS:END -->"

TIER_NAMES = ["Unrated"] + [
    f"{name} {roman}"
    for name in ("Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ruby")
    for roman in ("V", "IV", "III", "II", "I")
] + ["Master"]

# (표에 쓸 이름, 검색 쿼리의 티어 범위)
BUCKETS = [
    ("브론즈", "b5..b1"),
    ("실버", "s5..s1"),
    ("골드", "g5..g1"),
    ("플래티넘", "p5..p1"),
    ("다이아몬드", "d5..d1"),
    ("루비", "r5..r1"),
]

# 이 줄들은 매번 바뀌므로 "변화가 있는가" 비교에서 뺀다.
VOLATILE_PREFIXES = ("> 마지막 업데이트:", "- 랭킹:")


class FetchError(Exception):
    pass


def get_json(path, **params):
    url = f"{API}/{path}"
    if params:
        url += "?" + urlencode(params)
    req = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "x-client-id": CLIENT_ID,
        "x-client-secret": CLIENT_SECRET,
    })
    try:
        with urlopen(req, timeout=20) as res:
            body = res.read().decode("utf-8", "replace")
    except HTTPError as e:
        snippet = e.read(200).decode("utf-8", "replace").strip().replace("\n", " ")
        raise FetchError(f"HTTP {e.code} ({path}) {snippet}")
    except (URLError, TimeoutError) as e:
        raise FetchError(f"연결 실패 ({path}): {e}")
    try:
        return json.loads(body)
    except ValueError:
        raise FetchError(f"JSON이 아닌 응답 ({path}): {body[:200]!r}")


def solved_per_tier():
    """[(표에 쓸 이름, 해결한 문제 수)] — 티어마다 검색 결과의 총 개수만 읽는다."""
    rows = []
    for label, tier_range in BUCKETS:
        data = get_json("problems", q=f"solved_by:{HANDLE} tier:{tier_range}", page=1)
        if not isinstance(data, dict) or not isinstance(data.get("total"), int):
            raise FetchError(f"검색 응답에 total이 없습니다 ({label}): {str(data)[:200]}")
        rows.append((label, data["total"]))
    return rows


def global_rank():
    """레이팅 기준 전체 순위. 못 가져오면 None (랭킹 줄만 생략한다)."""
    try:
        data = get_json("rankings/users/search", q=HANDLE, sort="rating")
        return int(data["exact"]["rank"])
    except (FetchError, KeyError, TypeError, ValueError) as e:
        print(f"랭킹 조회 실패(생략): {e}", file=sys.stderr)
        return None


def build_block(user, rows, rank, now):
    tier = int(user.get("tier") or 0)
    tier_name = TIER_NAMES[tier] if 0 <= tier < len(TIER_NAMES) else "Unknown"
    total = sum(n for _, n in rows)

    lines = [
        START,
        f"> 마지막 업데이트: {now}",
        "",
        "### 기본 정보",
        f"- 티어: {tier_name}",
        f"- 해결한 문제 수: {user['solvedCount']}개",
    ]
    if rank is not None:
        lines.append(f"- 랭킹: {rank}위")
    lines += [
        "",
        "## 🚀 진행 상황",
        "| 난이도 | 해결한 문제 수 |",
        "|:-------:|:-------:|",
    ]
    lines += [f"| {label} | {n}문제 |" for label, n in rows]
    lines += [f"| **합계** | **{total}문제** |", END]
    return "\n".join(lines)


def stable_part(block):
    return "\n".join(
        line for line in block.splitlines() if not line.startswith(VOLATILE_PREFIXES)
    )


def main():
    text = README.read_text(encoding="utf-8")
    match = re.search(re.escape(START) + r".*?" + re.escape(END), text, re.S)
    if not match:
        print(f"README에 {START} / {END} 마커가 없습니다.", file=sys.stderr)
        return 1

    if not CLIENT_ID or not CLIENT_SECRET:
        # 자격증명을 넣기 전에는 실패로 치지 않고 건너뛴다.
        print("::warning::SOLVEDAC_CLIENT_ID / SOLVEDAC_CLIENT_SECRET 이 없어 갱신을 건너뜁니다.")
        return 0

    try:
        user = get_json(f"users/{quote(HANDLE, safe='')}")
        if not isinstance(user, dict) or "solvedCount" not in user:
            raise FetchError(f"사용자 응답 형식이 예상과 다릅니다: {str(user)[:200]}")
        rows = solved_per_tier()
    except FetchError as e:
        # 실패하면 README는 그대로 둔다.
        print(f"solved.ac 조회 실패: {e}", file=sys.stderr)
        return 2

    now = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M KST")
    rank = global_rank()
    block = build_block(user, rows, rank, now)

    if stable_part(block) == stable_part(match.group(0)):
        print("통계 변화 없음")
        return 0

    README.write_text(text[: match.start()] + block + text[match.end():], encoding="utf-8")
    print(f"README 갱신: {user['solvedCount']}문제")
    return 0


if __name__ == "__main__":
    sys.exit(main())

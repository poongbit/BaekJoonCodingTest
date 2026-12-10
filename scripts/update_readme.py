#!/usr/bin/env python3
"""README의 solved.ac 통계 블록을 갱신한다.

- solved.ac API에서 티어·해결 수·랭킹·난이도별 해결 수를 가져온다.
- README에서 건드리는 범위는 START/END 마커 사이뿐이다.
  그 밖의 내용은 손으로 고쳐도 덮어써지지 않는다.
- 티어·해결 수가 그대로면 파일을 건드리지 않는다. (랭킹·날짜만 바뀌는 빈 커밋 방지)
- 표준 라이브러리만 쓴다. Python 3.9 이상.

GitHub Actions 같은 클라우드 서버에서는 solved.ac가 요청을 막으므로
개인 컴퓨터에서 실행한다. (scripts/install_readme_sync.sh 참고)
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

HANDLE = "rladydgnj"
API = os.environ.get("SOLVEDAC_API", "https://solved.ac/api/v3").rstrip("/")
USER_AGENT = "boj-readme-sync/1.0 (+https://github.com/poongbit/BaekJoonCodingTest)"

README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- STATS:START -->"
END = "<!-- STATS:END -->"

TIER_NAMES = ["Unrated"] + [
    f"{name} {roman}"
    for name in ("Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ruby")
    for roman in ("V", "IV", "III", "II", "I")
] + ["Master"]

# (표에 쓸 이름, 해당하는 level 범위)
BUCKETS = [
    ("브론즈", range(1, 6)),
    ("실버", range(6, 11)),
    ("골드", range(11, 16)),
    ("플래티넘", range(16, 21)),
    ("다이아몬드", range(21, 26)),
    ("루비", range(26, 31)),
]

# 이 줄들은 매번 바뀌므로 "변화가 있는가" 비교에서 뺀다.
VOLATILE_PREFIXES = ("> 마지막 업데이트:", "- 랭킹:")


class FetchError(Exception):
    pass


def get_json(path, **params):
    url = f"{API}/{path}?{urlencode(params)}"
    req = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "x-solvedac-language": "ko",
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


def solved_per_level():
    """level(0~30) -> 해결한 문제 수."""
    # 1순위: 레벨별 집계를 한 번에 주는 엔드포인트
    try:
        stats = get_json("user/problem_stats", handle=HANDLE)
        if isinstance(stats, list) and stats and all(
            isinstance(s, dict) and "level" in s and "solved" in s for s in stats
        ):
            return {int(s["level"]): int(s["solved"]) for s in stats}
    except FetchError as e:
        print(f"problem_stats 실패, 검색 방식으로 대체: {e}", file=sys.stderr)

    # 2순위: 푼 문제를 페이지 단위로 훑으며 직접 센다
    counts, seen, page = {}, 0, 1
    while True:
        data = get_json("search/problem", query=f"solved_by:{HANDLE}", page=page)
        items = data.get("items", [])
        if not items:
            break
        for item in items:
            level = int(item.get("level", 0))
            counts[level] = counts.get(level, 0) + 1
        seen += len(items)
        if seen >= int(data.get("count", 0)):
            break
        page += 1
    return counts


def build_block(user, per_level, now):
    tier = int(user["tier"])
    tier_name = TIER_NAMES[tier] if 0 <= tier < len(TIER_NAMES) else "Unknown"

    rows = [(label, sum(per_level.get(lv, 0) for lv in levels)) for label, levels in BUCKETS]
    unrated = per_level.get(0, 0)
    if unrated:
        rows.append(("언레이티드", unrated))
    total = sum(n for _, n in rows)

    lines = [
        START,
        f"> 마지막 업데이트: {now}",
        "",
        "### 기본 정보",
        f"- 티어: {tier_name}",
        f"- 해결한 문제 수: {user['solvedCount']}개",
        f"- 랭킹: {user['rank']}위",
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

    try:
        user = get_json("user/show", handle=HANDLE)
        per_level = solved_per_level()
    except FetchError as e:
        # 실패하면 README는 그대로 둔다.
        print(f"solved.ac 조회 실패: {e}", file=sys.stderr)
        return 2

    now = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M KST")
    block = build_block(user, per_level, now)

    if stable_part(block) == stable_part(match.group(0)):
        print("통계 변화 없음")
        return 0

    README.write_text(text[: match.start()] + block + text[match.end():], encoding="utf-8")
    print(f"README 갱신: {user['solvedCount']}문제")
    return 0


if __name__ == "__main__":
    sys.exit(main())

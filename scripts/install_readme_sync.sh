#!/bin/bash
# README의 solved.ac 통계를 이 맥에서 주기적으로 갱신하도록 등록한다. (macOS 전용)
#
#   설치:  bash install_readme_sync.sh
#   제거:  bash install_readme_sync.sh --uninstall
#
# 설치하면 생기는 것
#   ~/.boj-readme-sync/repo      갱신 전용 저장소 사본 (작업용 폴더와 분리)
#   ~/.boj-readme-sync/run.sh    실제로 도는 스크립트
#   ~/.boj-readme-sync/sync.log  실행 기록
#   ~/Library/LaunchAgents/com.poongbit.boj-readme-sync.plist
#
# 동작: 로그인 시 + 3시간마다, 원격 main을 그대로 받아온 뒤
#       scripts/update_readme.py를 돌리고, 통계가 바뀐 경우에만 커밋·푸시한다.

set -euo pipefail

OWNER_REPO="poongbit/BaekJoonCodingTest"
HANDLE="rladydgnj"
LABEL="com.poongbit.boj-readme-sync"
BASE="$HOME/.boj-readme-sync"
REPO="$BASE/repo"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
INTERVAL_SECONDS=10800   # 3시간
DOMAIN="gui/$(id -u)"

say() { printf '%s\n' "$*"; }
die() { printf '오류: %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = "Darwin" ] || die "macOS에서만 동작합니다."

if [ "${1:-}" = "--uninstall" ]; then
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  say "예약 작업을 제거했습니다. 사본과 로그는 $BASE 에 남아 있습니다. (필요 없으면 직접 삭제)"
  exit 0
fi

GIT="$(command -v git)" || die "git이 없습니다. 'xcode-select --install'로 설치하세요."
PYTHON="$(command -v python3)" || die "python3가 없습니다."
"$PYTHON" -c 'import sys, zoneinfo; sys.exit(sys.version_info < (3, 9))' \
  || die "Python 3.9 이상이 필요합니다. ($PYTHON)"

# 1) 이 컴퓨터에서 solved.ac API가 열리는지부터 확인한다. 막혀 있으면 아무것도 설치하지 않는다.
say "1/4 solved.ac 응답 확인"
STATUS="$(curl -s -o /dev/null -m 20 -w '%{http_code}' \
  -A 'boj-readme-sync/1.0 (+https://github.com/poongbit/BaekJoonCodingTest)' \
  -H 'Accept: application/json' \
  "https://solved.ac/api/v3/user/show?handle=$HANDLE" || true)"
[ "$STATUS" = "200" ] || die "solved.ac가 HTTP $STATUS 를 돌려줬습니다. 이 네트워크에서는 갱신할 수 없으니 설치를 중단합니다."

# 2) 전용 사본 준비 + 푸시 권한 확인 (HTTPS가 안 되면 SSH로 시도)
say "2/4 저장소 사본 준비"
mkdir -p "$BASE"
if [ ! -d "$REPO/.git" ]; then
  "$GIT" clone -q --depth 1 "https://github.com/$OWNER_REPO.git" "$REPO"
fi
cd "$REPO"
PUSH_OK=""
for URL in "https://github.com/$OWNER_REPO.git" "git@github.com:$OWNER_REPO.git"; do
  "$GIT" remote set-url origin "$URL"
  if GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10" \
     "$GIT" push -q --dry-run origin HEAD:main 2>/dev/null; then
    PUSH_OK="$URL"
    break
  fi
done
[ -n "$PUSH_OK" ] || die "이 맥에서 GitHub로 푸시할 권한이 없습니다.
  'brew install gh && gh auth login && gh auth setup-git' 을 실행한 뒤 다시 설치하세요."
say "    푸시 경로: $PUSH_OK"

# 커밋 작성자: 전역 설정이 없으면 저장소의 최근 커밋 작성자(= 본인)를 따른다.
if [ -z "$("$GIT" config user.email || true)" ]; then
  "$GIT" config user.name  "$("$GIT" log -1 --format=%an)"
  "$GIT" config user.email "$("$GIT" log -1 --format=%ae)"
fi

# 3) 실행 스크립트
say "3/4 실행 스크립트 작성"
cat > "$BASE/run.sh" <<EOF
#!/bin/bash
# install_readme_sync.sh가 만든 파일. 직접 고치지 말고 설치 스크립트를 다시 실행하세요.
set -euo pipefail
LOG="$BASE/sync.log"
if [ -f "\$LOG" ] && [ "\$(wc -c < "\$LOG")" -gt 200000 ]; then
  tail -n 200 "\$LOG" > "\$LOG.tmp" && mv "\$LOG.tmp" "\$LOG"
fi
exec >> "\$LOG" 2>&1
echo "--- \$(date '+%Y-%m-%d %H:%M:%S')"

cd "$REPO"
# 전용 사본이므로 원격 main을 그대로 따라간다.
"$GIT" fetch -q --depth 1 origin main
"$GIT" reset -q --hard FETCH_HEAD

"$PYTHON" scripts/update_readme.py

if "$GIT" diff --quiet -- README.md; then
  exit 0
fi
"$GIT" commit -q -m "docs: solved.ac 통계 갱신" -- README.md
# 그사이 다른 커밋이 올라와 거절되면 다음 실행 때 다시 시도한다. (강제 푸시는 하지 않는다)
"$GIT" push -q origin HEAD:main
echo "푸시 완료"
EOF
chmod +x "$BASE/run.sh"

# 4) launchd 등록
say "4/4 예약 작업 등록"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$BASE/run.sh</string>
  </array>
  <key>StartInterval</key>
  <integer>$INTERVAL_SECONDS</integer>
  <key>RunAtLoad</key>
  <true/>
  <key>ProcessType</key>
  <string>Background</string>
</dict>
</plist>
EOF

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
launchctl bootstrap "$DOMAIN" "$PLIST"

# 등록 직후 한 번 실행되므로 결과를 보여준다.
sleep 8
say ""
say "설치 완료. 첫 실행 기록:"
tail -n 8 "$BASE/sync.log" 2>/dev/null || say "(아직 기록 없음 — 잠시 뒤 $BASE/sync.log 확인)"

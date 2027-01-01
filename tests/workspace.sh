#!/usr/bin/env bash
#
# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#       https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

# Integration tests use local repositories only, never the host's Git identity.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp" GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
unset GIT_CONFIG_GLOBAL GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
git config --global user.name Fixture
git config --global user.email fixture@example.invalid
git config --global commit.gpgsign false
tmp=$(cd "$tmp" && pwd -P)
remote=$tmp/remotes
mkdir "$remote"
git config --global url."file://$remote/".insteadOf https://github.com/apache/
core=repos/causeway
ui=repos/causeway-antora
nested=viewers/webcomponents
viewer=$core/$nested
stage=publishing/causeway-site-staging
prod=publishing/causeway-site-production
c=$remote/causeway.git
u=$remote/causeway-antora.git
v=$remote/causeway-viewer-webcomponents.git
s=$remote/causeway-site.git

fail() { echo "FAIL: $*" >&2; exit 1; }
reject() {
    if "$@" >"$tmp/rejected" 2>&1; then fail "unexpected success: $*"; fi
    grep -Eq "$reason" "$tmp/rejected" || { cat "$tmp/rejected"; fail "expected $reason"; }
}
commit() { git -C "$1" commit -qm "$2" --allow-empty; }
repo() {
    git init -q -b "$2" "$1"
    commit "$1" initial
}
oid() { git -C "$1" rev-parse HEAD; }
pin() { git -C "$1" update-index --add --cacheinfo "160000,$3,$2"; }

repo "$v" main
repo "$c" main
repo "$u" master
repo "$s" asf-site
git -C "$s" switch -qc asf-staging
historic=content/versions/2.0.0-M2/release-notes/release-notes.html
mkdir -p "$s/$(dirname "$historic")"
printf 'one\r\ntwo\n' > "$s/$historic"
git -C "$s" add "$historic"
echo '*.html text eol=lf' > "$s/.gitattributes"
git -C "$s" add .gitattributes
commit "$s" historic
git -C "$c" config -f .gitmodules submodule.$nested.path "$nested"
git -C "$c" config -f .gitmodules submodule.$nested.url https://github.com/apache/causeway-viewer-webcomponents.git
git -C "$c" add .gitmodules
old_viewer=$(oid "$v")
pin "$c" "$nested" "$old_viewer"
commit "$c" viewer
commit "$v" ahead
ws="$tmp/Release candidate"
repo "$ws" main
cp -R "$root/scripts" "$root/build.sh" "$root/.gitmodules" "$root/.gitignore" "$root/build-image.lock" "$ws/"
cd "$ws"
git add .
old_core=$(oid "$c")
old_ui=$(oid "$u")
pin . "$core" "$old_core"
pin . "$ui" "$old_ui"
commit . inputs
git tag RC1

./build.sh -h > "$tmp/help"
./build.sh --help | cmp - "$tmp/help"
for option in 'update --apply' 'status --fetch' 'release --help'; do grep -Fq "$option" "$tmp/help"; done
echo 'Test offline status and partial initialisation'
./build.sh status > "$tmp/status"
grep -Eq '^Webcomponents +unknown +- +- +missing +origin/main +- +- +-$' "$tmp/status"
grep -Eq '^Checkout +Expected +Actual +Branch +State +Upstream +Tip +Behind +Age$' "$tmp/status"
grep -Eq '^Workspace +[0-9a-f]{12} ' "$tmp/status"
grep -Eq '^Image +.*@sha256:[0-9a-f]{12}$' "$tmp/status"
mv "$s" "$s.offline"
mv "$u" "$u.offline"
reason='causeway-antora' reject ./build.sh init --no-publishing
mv "$u.offline" "$u"
./build.sh init --no-publishing
[[ ! -e publishing && $(oid "$viewer") == "$old_viewer" ]]
git diff --cached --exit-code
echo 'Test cached upstream status and source-only refresh'
git -C "$ui" update-ref -d refs/remotes/origin/master
./build.sh status > "$tmp/status"
grep -Eq '^Antora +[0-9a-f]{12} +.+ +origin/master +- +- +<1h$' "$tmp/status"
./build.sh status --fetch > "$tmp/status"
grep -Eq '^Antora +[0-9a-f]{12} +.+ +origin/master +[0-9a-f]{12} +0 +<1h$' "$tmp/status"
grep -Eq "^Webcomponents +${old_viewer:0:12} +.+ +origin/main +[0-9a-f]{12} +1 +<1h$" "$tmp/status"
[[ ! -e publishing && $(oid "$viewer") == "$old_viewer" ]]
( source "$root/tests/verify.sh" )
mv "$s.offline" "$s"
./build.sh init
./build.sh init
[[ $(git -C "$stage" branch --show-current) == asf-staging ]]
[[ $(git -C "$prod" branch --show-current) == asf-site ]]
[[ $(oid "$stage") != "$(oid "$prod")" ]]
echo edit >> "$stage/$historic"
reason='local changes' reject ./build.sh init
./build.sh init --no-publishing
grep -q edit "$stage/$historic"
echo 'Test source safeguards'
reason='No preview' reject ./build.sh update --apply
git config status.showUntrackedFiles no
git -C "$viewer" config status.showUntrackedFiles no
echo local > workspace-draft
echo untracked > "$viewer/draft"
./build.sh status > "$tmp/status"
grep -Fq '?? workspace-draft' "$tmp/status"
grep -Fq '?? draft' "$tmp/status"
unlink workspace-draft
reason='local changes' reject ./build.sh update
git -C "$viewer" add draft
reason=staged reject ./build.sh init --no-publishing
git -C "$viewer" rm -qf draft
git -C "$ui" remote set-url origin https://example.invalid/repo
reason='unexpected origin' reject ./build.sh status --fetch
reason='unexpected origin' reject ./build.sh update
saved=$(git -C "$ui" rev-parse --absolute-git-dir)
git submodule deinit -- "$ui"
reason='unexpected origin' reject ./build.sh init --no-publishing
[[ ! -e $ui/.git ]]
git --git-dir="$saved" remote set-url origin https://github.com/apache/causeway-antora.git
./build.sh init --no-publishing
mv "$ui" "$tmp/ui.saved"
ln -s "$tmp/ui.saved" "$ui"
reason=symlink reject ./build.sh update
unlink "$ui"
mv "$tmp/ui.saved" "$ui"
commit "$ui" local
reason='expected detached' reject ./build.sh update
git -C "$ui" checkout -q --detach "$old_ui"
git -C "$ui" switch -qc work
reason='expected detached' reject ./build.sh update
git -C "$ui" checkout -q --detach "$old_ui"
cp build-image.lock "$tmp/lock"
echo latest > build-image.lock
reason='Invalid digest' reject ./build.sh status
cp "$tmp/lock" build-image.lock
echo 'Test preview and stale plans'
pin "$c" "$nested" "$(oid "$v")"
commit "$c" advance
commit "$u" advance
./build.sh status > "$tmp/status"
grep -Eq "^Core +${old_core:0:12} +.+ +origin/main +${old_core:0:12} +0 " "$tmp/status"
./build.sh status --fetch > "$tmp/status"
grep -Eq "^Core +${old_core:0:12} +.+ +origin/main +[0-9a-f]{12} +1 " "$tmp/status"
grep -Eq '^Staging .+origin/asf-staging +[0-9a-f]{12} +0 ' "$tmp/status"
[[ $(oid "$viewer") == "$old_viewer" && $(oid "$core") == "$old_core" ]]
git diff --cached --exit-code
reason='No preview' reject ./build.sh update --apply
./build.sh update
[[ $(oid "$core") == "$old_core" && $(oid "$ui") == "$old_ui" ]]
mv "$u" "$u.offline"
reason='fetch failed' reject ./build.sh update --apply
[[ $(oid "$core") == "$old_core" ]]
mv "$u.offline" "$u"
commit "$u" race
reason='target changed' reject ./build.sh update --apply
[[ $(oid "$core") == "$old_core" ]]
./build.sh update
echo 'Test interrupted update'
echo staged > unrelated
git add unrelated
echo unstaged > unrelated
echo draft > local-draft
pin . "$core" "$(oid "$c")"
reason='staged pin' reject ./build.sh update --apply
git restore --staged "$core"
hook=$(git -C "$core" rev-parse --absolute-git-dir)/hooks/post-checkout
printf '#!/bin/sh\nexit 1\n' > "$hook"
chmod +x "$hook"
reason='stopped' reject ./build.sh update --apply
[[ $(oid "$core") == "$(oid "$c")" && $(oid "$ui") == "$old_ui" ]]
unlink "$hook"
./build.sh status > "$tmp/status"
grep -q 'Interrupted update' "$tmp/status"
grep -Fq "Staged pin: ${old_core:0:12} differs from checkout" "$tmp/status"
[[ $(git diff --cached --name-only) == unrelated ]]
echo work > "$ui/local"
reason='local changes' reject ./build.sh update --apply
unlink "$ui/local"
pending=$(git rev-parse --git-path causeway-update.plan.pending)
cp "$pending" "$tmp/resume"
./build.sh update --apply > "$tmp/applied"
[[ $(oid "$viewer") == "$(oid "$v")" && $(oid "$ui") == "$(oid "$u")" ]]
[[ $(git rev-parse ":$core") == "$(oid "$c")" && $(git rev-parse ":$ui") == "$(oid "$u")" ]]
[[ $(git show :unrelated) == staged && $(cat unrelated) == unstaged && $(cat local-draft) == draft ]]
git -C "$core" diff --cached --exit-code
grep -Fxq "  ./build.sh verify --viewer --core $(oid "$c")" "$tmp/applied"
grep -Fxq "  git commit --only -- $core $ui" "$tmp/applied"
./build.sh status > "$tmp/status"
new_pin=$(oid "$c" | cut -c1-12)
grep -Eq "^Core +${old_core:0:12} +$new_pin +detached +staged +origin/main +$new_pin +1 " "$tmp/status"
grep -Eq '^Webcomponents .+detached +staged ' "$tmp/status"
grep -Eq '^Staging .+asf-staging +[0-9a-f]{12} +asf-staging ' "$tmp/status"
# Simulate interruption between staging and removal of the recovery record.
cp "$tmp/resume" "$pending"
./build.sh update --apply
git commit -qm reviewed --only -- "$core" "$ui"
[[ $(git diff --cached --name-only) == unrelated ]]
git restore --staged unrelated
unlink unrelated
unlink local-draft
./build.sh update
./build.sh update --apply > "$tmp/current"
grep -Fq 'All pins are current' "$tmp/current"
git diff --cached --exit-code
commit "$u" ui-only
./build.sh update
./build.sh update --apply > "$tmp/applied"
grep -Fxq "  git commit --only -- $ui" "$tmp/applied"
[[ $(git diff --cached --name-only) == "$ui" ]]
commit . ui-only
echo 'Test tagged replay and offline status'
git clone -q --branch RC1 . "$tmp/replay"
cd "$tmp/replay"
./build.sh init --no-publishing
[[ $(oid "$core") == "$old_core" && $(oid "$viewer") == "$old_viewer" && $(oid "$ui") == "$old_ui" ]]
cmp "$tmp/lock" build-image.lock
reason='workspace branch' reject ./build.sh update --apply
cd "$ws"
git -C "$u" checkout -q --orphan other
commit "$u" unrelated
git -C "$u" branch -f master HEAD
./build.sh status --fetch > "$tmp/status"
grep -Eq '^Antora .+origin/master +[0-9a-f]{12} +diverged ' "$tmp/status"
reason=diverged reject ./build.sh update
git -C "$u" branch -f master "$(oid "$ui")"
pin "$c" "$nested" aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
commit "$c" missing
reason='cannot fetch' reject ./build.sh update
git -C "$c" config -f .gitmodules submodule.$nested.url https://example.invalid/wrong
git -C "$c" add .gitmodules
commit "$c" wrong
reason='unexpected submodule' reject ./build.sh update
mv "$remote" "$remote.offline"
reason="fetch failed" reject ./build.sh status --fetch
./build.sh status
echo 'Workspace integration checks passed'

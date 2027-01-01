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

die() { echo "Workspace: $*" >&2; exit 1; }
core=repos/causeway
ui=repos/causeway-antora
nested=viewers/webcomponents
viewer=$core/$nested
stage=publishing/causeway-site-staging
prod=publishing/causeway-site-production
apache=https://github.com/apache
site_url=$apache/causeway-site.git

[[ $(git rev-parse --show-toplevel) == "$PWD" ]] || die "Run from a workspace checkout"
head=$(git rev-parse --verify HEAD)
branch() { git -C "$1" symbolic-ref --quiet --short HEAD || echo detached; }
revision() { git -C "$1" rev-parse --verify HEAD; }

# Never follow a link through any managed directory.
safe_path() {
    local part=$1
    while [[ $part != . ]]; do
        [[ ! -L $part ]] || die "$part is a symlink. Check the workspace layout."
        part=$(dirname "$part")
    done
}

present() {
    local path=$1
    safe_path "$path"
    [[ -e $path ]] || return 1
    [[ -d $path && ! -L $path/.git ]] || die "Unsafe checkout: $path"
    if [[ ! -e $path/.git ]]; then
        [[ -z $(ls -A "$path") ]] || die "$path is incomplete. Inspect and move it aside before retrying."
        return 1
    fi
    [[ $(git -C "$path" rev-parse --show-toplevel) == "$PWD/$path" ]] ||
        die "$path is not an independent checkout. Inspect its Git metadata."
}

link_at() {
    local entry
    entry=$(git -C "$1" ls-tree "$2" -- "$3") || return 1
    [[ $entry == "160000 commit "* ]] || die "Missing gitlink $1/$3 at $2"
    git -C "$1" rev-parse "$2:$3"
}

module_field() {
    git -C "$1" config --blob "$2:.gitmodules" --get "submodule.$3.$4"
}

check_module() {
    local parent=$1 commit=$2 path=$3 expected=$4 configured
    [[ $(module_field "$parent" "$commit" "$path" path) == "$path" &&
       $(module_field "$parent" "$commit" "$path" url) == "$expected" ]] ||
        die "$parent/$path: unexpected submodule path or URL in $commit"
    configured=$(git -C "$parent" config --get "submodule.$path.url" || true)
    [[ -z $configured || $configured == "$expected" ]] ||
        die "$parent/$path: inspect the configured submodule URL"
}

check_origin() {
    [[ $(git -C "$1" config --get-all remote.origin.url) == "$2" ]] ||
        die "$1: unexpected origin. Expected $2. Inspect the checkout before retrying."
}

# Check the index separately so a staged gitlink cannot hide behind the
# intentional working-tree differences during a partially completed update.
clean() {
    local path=$1 state historic=content/versions/2.0.0-M2/release-notes/release-notes.html
    git -C "$path" diff --cached --quiet --ignore-submodules=none HEAD -- ||
        die "$path: staged changes or conflicts. Preserve them before retrying."
    state=$(git -C "$path" status --porcelain --ignore-submodules=all --untracked-files=normal) ||
        die "$path: cannot inspect working tree"
    [[ -n $state ]] || return 0
    if [[ $path == "$stage" && $state == " M $historic" &&
          -f $path/$historic && ! -L $path/$historic && ! -x $path/$historic &&
          $(git -C "$path" hash-object --no-filters "$historic") == "$(git -C "$path" rev-parse "HEAD:$historic")" ]]; then
        echo "$path: historical mixed line endings, bytes match HEAD" >&2
        return 0
    fi
    die "$path: local changes. Save your work and retry. $state"
}

check_lock() {
    safe_path build-image.lock
    [[ -f build-image.lock ]] || die 'Missing build-image.lock'
    image=$(cat build-image.lock)
    [[ $image =~ ^[a-z0-9./:_-]+@sha256:[a-f0-9]{64}$ && $image != *$'\n'* ]] ||
        die 'Invalid digest in build-image.lock'
}

core_pin=$(link_at . "$head" "$core")
ui_pin=$(link_at . "$head" "$ui")
core_url=$apache/causeway.git
ui_url=$apache/causeway-antora.git
viewer_url=$apache/causeway-viewer-webcomponents.git

check_workspace() {
    safe_path "$core"
    safe_path "$ui"
    safe_path "$viewer"
    safe_path .gitmodules
    check_lock
    clean .
    check_module . "$head" "$core" "$core_url"
    check_module . "$head" "$ui" "$ui_url"
}

inspect_source() {
    local path=$1 expected=$2 url=$3 actual
    check_origin "$path" "$url"
    clean "$path"
    actual=$(revision "$path")
    ! git -C "$path" symbolic-ref --quiet HEAD >/dev/null && [[ $actual == "$expected" ]] ||
        die "$path: expected detached $expected, found $actual ($(branch "$path")). Inspect local work."
}

status_row() {
    printf '%-13s  %-12s  %-12s  %-12s  %-11s  %s\n' "$@"
}

report() {
    local label=$1 path=$2 expected=$3 staged=$4 state=clean changes
    if present "$path"; then
        changes=$(git -C "$path" status --porcelain --ignore-submodules=dirty --untracked-files=normal)
        [[ -z $changes ]] || state=dirty
        status_row "$label" "${expected:0:12}" "${staged:0:12}" \
            "$(revision "$path" | cut -c1-12)" "$(branch "$path")" "$state"
        [[ -z $changes ]] || printf '  %s\n' "$changes"
    else
        status_row "$label" "${expected:0:12}" "${staged:0:12}" - - missing
    fi
}

workspace_status() {
    local expected=unknown staged=unknown digest
    echo "Workspace  ${head:0:12} ($(branch .))"
    if [[ -f $(git rev-parse --git-path causeway-update.plan.pending) ]]; then
        echo 'Interrupted update. Inspect actual revisions below and retry ./build.sh update --apply.'
    fi
    git status --short --ignore-submodules=dirty --untracked-files=normal
    echo
    status_row Checkout Expected Index Actual Branch State
    report Core "$core" "$core_pin" "$(git rev-parse ":$core")"
    if present "$core" && git -C "$core" cat-file -e "$core_pin^{commit}" 2>/dev/null; then
        expected=$(link_at "$core" "$core_pin" "$nested")
        staged=$(git -C "$core" rev-parse ":$nested")
    fi
    report Webcomponents "$viewer" "$expected" "$staged"
    report Antora "$ui" "$ui_pin" "$(git rev-parse ":$ui")"
    report 'Staging (opt)' "$stage" asf-staging -
    report 'Prod (opt)' "$prod" asf-site -
    check_lock
    digest=${image##*:}
    printf '\nImage  %s@sha256:%.12s\n' "${image%@*}" "$digest"
}

check_site() {
    local path=$1 target=$2
    if present "$path"; then
        check_origin "$path" "$site_url"
        [[ $(branch "$path") == "$target" ]] || die "$path: expected branch $target"
        clean "$path"
        git -C "$path" merge-base --is-ancestor HEAD "refs/remotes/origin/$target" ||
            die "$path: local commits or missing tracking ref. Inspect before retrying."
    fi
}

ensure_site() {
    if ! present "$1"; then
        git clone --single-branch --branch "$2" "$site_url" "$1"
    fi
    check_site "$1" "$2"
}

# Deinit leaves a repository behind. Git can fetch from its saved origin
# during reactivation, before a worktree exists for check_origin.
check_retained() {
    local parent=$1 path=$2 full=$3 expected=$4 url=$5 saved
    saved=$(git -C "$parent" rev-parse --absolute-git-dir)/modules/$path
    [[ -e $saved || -L $saved ]] || return 0
    [[ -d $saved && ! -L $saved && ! -L $saved/config ]] ||
        die "$full: inspect unsafe retained repository $saved"
    [[ $(git --git-dir="$saved" config --get-all remote.origin.url) == "$url" ]] ||
        die "$full: unexpected origin in $saved. Inspect before retrying."
    if git --git-dir="$saved" symbolic-ref -q HEAD >/dev/null ||
       [[ $(git --git-dir="$saved" rev-parse HEAD) != "$expected" ]] ||
       ! git --git-dir="$saved" diff --cached --quiet HEAD --; then
        die "$full: inspect retained branch, commits or staged changes in $saved before retrying."
    fi
}

# Initialise only missing paths. Never force an existing checkout to a pin.
ensure_module() {
    local parent=$1 path=$2 full=$3 expected=$4 url=$5
    check_module "$parent" HEAD "$path" "$url"
    if ! present "$full"; then
        check_retained "$parent" "$path" "$full" "$expected" "$url"
        git -C "$parent" submodule update --init --checkout -- "$path" ||
            die "$full: check access and availability of $expected, then retry init"
    fi
    inspect_source "$full" "$expected" "$url"
}

initialise() {
    check_workspace
    if present "$core"; then
        inspect_source "$core" "$core_pin" "$core_url"
        check_module "$core" HEAD "$nested" "$viewer_url"
        if present "$viewer"; then
            inspect_source "$viewer" "$(link_at "$core" HEAD "$nested")" "$viewer_url"
        fi
    fi
    if present "$ui"; then inspect_source "$ui" "$ui_pin" "$ui_url"; fi
    if [[ -z $1 ]]; then
        check_site "$stage" asf-staging
        check_site "$prod" asf-site
    fi
    ensure_module . "$core" "$core" "$core_pin" "$core_url"
    ensure_module "$core" "$nested" "$viewer" "$(link_at "$core" HEAD "$nested")" "$viewer_url"
    ensure_module . "$ui" "$ui" "$ui_pin" "$ui_url"
    if [[ -z $1 ]]; then
        ensure_site "$stage" asf-staging
        ensure_site "$prod" asf-site
    fi
    echo "Workspace initialised at $head"
}

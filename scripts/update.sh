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

# Fetch just the configured branch into FETCH_HEAD without updating local
# branches, tags, nested repositories or the working tree.
fetch_tip() {
    local path=$1 target tip
    target=$(module_field . "$head" "$path" branch)
    git check-ref-format "refs/heads/$target" || die "$path: invalid development branch"
    git -C "$path" fetch --quiet --no-tags --no-recurse-submodules --refmap= origin "refs/heads/$target" ||
        die "$path: fetch failed for $target. Check access and retry."
    tip=$(git -C "$path" rev-parse --verify 'FETCH_HEAD^{commit}') || die "$path: missing fetched commit for $target"
    git -C "$path" merge-base --is-ancestor "$2" "$tip" ||
        die "$path: $target diverged from $2. Review upstream history."
    echo "$tip"
}

resolve_targets() {
    new_core=$(fetch_tip "$core" "$core_pin")
    new_ui=$(fetch_tip "$ui" "$ui_pin")
    check_module "$core" "$new_core" "$nested" "$viewer_url"
    new_viewer=$(link_at "$core" "$new_core" "$nested")
    if ! git -C "$viewer" cat-file -e "$new_viewer^{commit}" 2>/dev/null; then
        git -C "$viewer" fetch --quiet --no-tags --no-recurse-submodules origin "$new_viewer" ||
            die "$viewer: cannot fetch $new_viewer selected by core. Check upstream availability."
        git -C "$viewer" cat-file -e "$new_viewer^{commit}" || die "Missing viewer $new_viewer"
    fi
}

show_plan() {
    printf 'workspace %s %s\n' "$head" "$(branch .)"
    printf '%s %s -> %s\n' "$core" "$core_pin" "$new_core"
    printf '%s %s -> %s (from core)\n' "$viewer" "$viewer_pin" "$new_viewer"
    printf '%s %s -> %s\n' "$ui" "$ui_pin" "$new_ui"
}

check_pin() {
    local staged
    staged=$(git rev-parse --verify --quiet ":$1") || die "$1: missing staged pin"
    # A retry can follow an interruption after staging but before plan removal.
    [[ $staged == "$2" || ( $resume == yes && $staged == "$3" ) ]] ||
        die "$1: review the staged pin before updating."
}

inspect_inputs() {
    local path
    check_workspace update
    check_pin "$core" "$core_pin" "${new_core:-}"
    check_pin "$ui" "$ui_pin" "${new_ui:-}"
    for path in "$core" "$ui" "$viewer"; do
        present "$path" || die "$path is missing. Run ./build.sh init first."
    done
    check_module "$core" "$core_pin" "$nested" "$viewer_url"
    viewer_pin=$(link_at "$core" "$core_pin" "$nested")
    inspect_position "$core" "$core_pin" "$core_url" "${new_core:-}"
    inspect_position "$viewer" "$viewer_pin" "$viewer_url" "${new_viewer:-}"
    inspect_position "$ui" "$ui_pin" "$ui_url" "${new_ui:-}"
}

inspect_position() {
    local expected=$2
    if [[ $resume == yes && -n $4 && $(revision "$1") == "$4" ]]; then
        expected=$4
    fi
    inspect_source "$1" "$expected" "$3"
}

preview() {
    [[ ! -e $pending ]] || die "Interrupted update. Inspect status and retry update --apply."
    inspect_inputs
    resolve_targets
    local tmp
    tmp=$(mktemp "$plan.XXXXXX")
    show_plan > "$tmp"
    mv "$tmp" "$plan"
    show_plan
    echo 'Review these revisions before running ./build.sh update --apply'
}

move_source() {
    local path=$1 target=$2
    echo "$path: $(revision "$path") -> $target"
    if [[ $(revision "$path") != "$target" ]]; then
        git -C "$path" checkout --quiet --detach --no-recurse-submodules --no-overwrite-ignore "$target" ||
            die "$path: stopped. Inspect ./build.sh status and retry update --apply."
    fi
}

stage_selection() {
    local changed=()
    [[ $(revision .) == "$head" ]] || die 'Workspace HEAD changed during update.'
    show_plan | cmp -s - "$pending" || die 'Workspace branch or plan changed during update.'
    check_pin "$core" "$core_pin" "$new_core"
    check_pin "$ui" "$ui_pin" "$new_ui"
    inspect_source "$core" "$new_core" "$core_url"
    inspect_source "$viewer" "$new_viewer" "$viewer_url"
    inspect_source "$ui" "$new_ui" "$ui_url"
    if [[ $core_pin != "$new_core" ]]; then changed+=("$core"); fi
    if [[ $ui_pin != "$new_ui" ]]; then changed+=("$ui"); fi
    if [[ ${#changed[@]} == 0 ]]; then
        rm "$pending"
        echo 'All pins are current.'
        return
    fi
    git add -- "${changed[@]}" || die 'Staging failed. Inspect status and retry update --apply.'
    rm "$pending"
    echo
    echo 'Pins staged. Review the changes and verify the selected sources:'
    echo '  git diff --cached --submodule=log'
    if [[ $core_pin != "$new_core" ]]; then
        echo "  ./build.sh verify --viewer --core $new_core"
    fi
    if [[ $ui_pin != "$new_ui" ]]; then
        echo '  Preview the documentation with the updated Antora checkout.'
    fi
    echo
    echo 'If the checks pass, commit the updated pins:'
    printf '  git commit --only --'
    printf ' %q' "${changed[@]}"
    printf '\n'
}

apply_plan() {
    local expected=$plan
    git symbolic-ref --quiet HEAD >/dev/null || die 'Create a workspace branch before applying updates.'
    if [[ -f $pending ]]; then
        resume=yes
        expected=$pending
    fi
    [[ -f $expected ]] || die 'No preview. Run ./build.sh update first.'
    if [[ $resume == yes ]]; then
        # Resume the exact selection even if upstream has since advanced.
        # Read only the hashes and validate the entire record before using it.
        new_core=$(awk 'NR==2 {print $4}' "$pending")
        new_viewer=$(awk 'NR==3 {print $4}' "$pending")
        new_ui=$(awk 'NR==4 {print $4}' "$pending")
        local oid
        for oid in "$new_core" "$new_viewer" "$new_ui"; do
            [[ $oid =~ ^[0-9a-f]{40}$ ]] || die "Invalid recovery record: $pending"
        done
    fi
    inspect_inputs
    if [[ $resume == no ]]; then
        resolve_targets
    else
        git -C "$core" merge-base --is-ancestor "$core_pin" "$new_core"
        git -C "$ui" merge-base --is-ancestor "$ui_pin" "$new_ui"
        check_module "$core" "$new_core" "$nested" "$viewer_url"
        [[ $(link_at "$core" "$new_core" "$nested") == "$new_viewer" ]] || die 'Invalid recovery viewer'
        git -C "$viewer" cat-file -e "$new_viewer^{commit}"
    fi
    if ! show_plan | cmp -s - "$expected"; then
        show_plan >&2
        die "Workspace or target changed. Inspect $expected and run a fresh preview before applying."
    fi
    if [[ $resume == no ]]; then mv "$plan" "$pending"; fi
    move_source "$core" "$new_core"
    move_source "$viewer" "$new_viewer"
    move_source "$ui" "$new_ui"
    stage_selection
}

update_sources() {
    local plan pending resume=no viewer_pin new_core= new_ui= new_viewer=
    plan=$(git rev-parse --git-path causeway-update.plan)
    pending=$plan.pending
    local record
    for record in "$plan" "$pending"; do
        [[ ! -L $record && ( ! -e $record || -f $record ) ]] || die "Unsafe update record path: $record"
    done
    if [[ $1 == --apply ]]; then apply_plan; else preview; fi
}

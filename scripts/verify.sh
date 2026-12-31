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

# The explicit replay path never checks out or executes fetched host scripts.
fetch_input() {
    git init --quiet --bare "$1"
    git -C "$1" fetch --quiet --depth=1 --no-tags --no-recurse-submodules "$2" "$3" ||
        die "Cannot fetch $3 from $2"
    [[ $(git -C "$1" rev-parse 'FETCH_HEAD^{commit}') == "$3" ]] || die "Unexpected commit from $2"
}

run_verification() (
    set -e
    local tmp image platform version viewer_sha=none
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    image=$(git show "$head:build-image.lock") || die 'Missing committed build-image.lock'
    [[ $image =~ ^[a-z0-9./:_-]+@sha256:[a-f0-9]{64}$ ]] || die 'Invalid committed image digest'
    echo "Workspace $head scope $scope core $revision image $image"
    if [[ $replay == yes ]]; then
        core=$tmp/core.git
        fetch_input "$core" "$core_url" "$revision"
    else
        present "$core" || die "Run ./build.sh init --no-publishing first"
    fi
    if [[ $scope == viewer ]]; then
        viewer_sha=$(link_at "$core" "$revision" "$nested")
        echo "Viewer $viewer_sha"
        if [[ $replay == yes ]]; then
            viewer=$tmp/viewer.git
            fetch_input "$viewer" "$viewer_url" "$viewer_sha"
        else
            present "$viewer" || die "Missing pinned viewer. Run ./build.sh init --no-publishing"
        fi
    fi
    platform=$(docker info --format '{{.OSType}}/{{.Architecture}}') || die 'Start a Linux Docker engine'
    echo "Platform $platform"
    case "$platform" in
        linux/arm64|linux/aarch64|linux/amd64|linux/x86_64) ;;
        *) die "Unsupported Docker platform: $platform" ;;
    esac
    version=$(docker run --rm --network none --pull=missing "$image" causeway-build --interface) ||
        die "Cannot probe $image"
    [[ $version == 1 ]] || die "Expected causeway-build v1, found $version"
    git -C "$core" archive --format=tar "$revision" > "$tmp/sources.tar" || die 'Core archive failed'
    if [[ $scope == viewer ]]; then
        git -C "$viewer" archive --format=tar --prefix="$nested/" "$viewer_sha" >> "$tmp/sources.tar" ||
            die 'Viewer archive failed'
    fi
    docker run --rm -i --pull=never --shm-size=1g --cpus=4 "$image" causeway-build v1 verify "$scope" < "$tmp/sources.tar"
)

verify_sources() {
    local scope=core revision=$core_pin replay=no log
    if [[ ${1:-} == --viewer ]]; then scope=viewer; shift; fi
    if [[ $# != 0 ]]; then
        [[ $# == 2 && $1 == --core && $2 =~ ^[0-9a-f]{40}$ ]] || die 'Expected --core and a full commit ID'
        revision=$2
        replay=yes
    fi
    log=$(mktemp "${TMPDIR:-/tmp}/causeway-verify.XXXXXXXX")
    echo "Verification log: $log"
    run_verification 2>&1 | tee "$log"
}

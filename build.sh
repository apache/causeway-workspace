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

set -euo pipefail
cd -P -- "$(dirname "$0")"
usage() {
    echo 'Usage: ./build.sh init [--no-publishing] | status | update [--apply] | release ... | verify [--viewer] [--core SHA]'
}
case "$#:$*" in
    '1:--help'|'1:-h') usage; exit 0 ;;
    *:release|*:release\ *) ;;
    1:verify|2:'verify --viewer'|3:'verify --core '*|4:'verify --viewer --core '*) ;;
    '1:init'|'2:init --no-publishing'|'1:status'|'1:update'|'2:update --apply') ;;
    *) usage >&2; exit 2 ;;
esac

# Never let a caller's Git environment redirect operations to another checkout.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
export GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0 GIT_NO_LAZY_FETCH=1
if [[ $1 == release ]]; then
    shift
    python=python3
    if [[ -e .build/release-env ]]; then
        python=.build/release-env/bin/python
    fi
    command -v "$python" >/dev/null || { echo "Run ./setup-release.sh with Python 3.10+." >&2; exit 1; }
    exec "$python" -B scripts/release "$@"
fi
source scripts/workspace.sh
case "$1" in
    verify) shift; source scripts/verify.sh; verify_sources "$@" ;;
    status) workspace_status ;;
    init) initialise "${2:-}" ;;
    update) source scripts/update.sh; update_sources "${2:-}" ;;
esac

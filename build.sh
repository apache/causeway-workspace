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
    local bold='' reset=''
    if [[ -t 1 && ${TERM:-dumb} != dumb && -z ${NO_COLOR:-} ]]; then
        bold=$'\033[1m'
        reset=$'\033[0m'
    fi
    cat <<EOF
${bold}Apache Causeway release workspace${reset}

${bold}Usage${reset}
  ./build.sh <command> [options]

${bold}Checkouts${reset}
  init                  Initialise pinned sources and both site clones.
  init --no-publishing  Initialise sources only.
  status                Compare committed pins with cached upstream tips.
  status --fetch        Refresh upstream tips before comparing.
  update                Preview new Core and Antora pins and Core's viewer.
  update --apply        Apply the reviewed selection and stage changed pins.

${bold}Verification and release${reset}
  doctor                Check Git, Python setup, pins and cached Linux image.
                        Read only. Requires Bash, Git and Python 3.10+.
  verify                Build the committed Core revision.
  verify --viewer       Include the viewer selected by Core.
  verify [--viewer] --core SHA
                        Replay a full Core commit, including a staged pin.
  release --help        Show release checklist commands and examples.
  -h, --help            Show this help.

${bold}Review an update${reset}
  ./build.sh update
  ./build.sh update --apply
  git diff --cached --submodule=log

Follow the printed verification and commit instructions.
Plain verify uses HEAD until you commit the new pins.
EOF
}
case "$#:$*" in
    '1:--help'|'1:-h') usage; exit 0 ;;
    *:release|*:release\ *) ;;
    1:verify|2:'verify --viewer'|3:'verify --core '*|4:'verify --viewer --core '*) ;;
    '1:doctor'|'1:init'|'2:init --no-publishing'|'1:status'|'2:status --fetch'|'1:update'|'2:update --apply') ;;
    *) usage >&2; exit 2 ;;
esac

# Never let a caller's Git environment redirect operations to another checkout.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
export GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0 GIT_NO_LAZY_FETCH=1
if [[ $1 == doctor ]]; then
    if ! python3 -I -B -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        echo "Install Python 3.10+ with venv and pip, then run ./setup-release.sh." >&2
        echo "Skipped Python diagnostics. Check Git and Docker manually." >&2
        exit 1
    fi
    exec python3 -I -B scripts/release/doctor.py
fi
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
    status) workspace_status "${2:-}" ;;
    init) initialise "${2:-}" ;;
    update) source scripts/update.sh; update_sources "${2:-}" ;;
esac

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
if [[ $# -ne 0 ]]; then
    echo 'Usage: ./setup-release.sh' >&2
    exit 2
fi

env_dir=.build/release-env
if [[ -L .build || -L $env_dir ]]; then
    echo "Refusing a symlinked environment directory: $env_dir" >&2
    exit 1
fi
if [[ ! -e $env_dir ]]; then
    python3 -c 'import sys, venv; sys.exit(sys.version_info < (3, 10))' || {
        echo 'Install Python 3.10 or newer with venv support and retry.' >&2
        exit 1
    }
    python3 -m venv "$env_dir"
fi

python=$env_dir/bin/python
if [[ ! -f $env_dir/pyvenv.cfg || ! -x $python ]] ||
    ! "$python" -c 'import os, sys; sys.exit(sys.version_info < (3, 10) or sys.prefix == sys.base_prefix or not os.path.samefile(sys.prefix, sys.argv[1]))' "$env_dir"; then
    echo "Inspect and move aside the incompatible environment at $env_dir, then rerun ./setup-release.sh." >&2
    exit 1
fi
"$python" -m pip --disable-pip-version-check --require-virtualenv install -r procedures/release/requirements.txt
./build.sh release --help >/dev/null
echo 'Release environment ready. Run ./build.sh release --help to see the commands.'

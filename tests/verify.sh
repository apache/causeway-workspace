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

# Sourced inside a subshell by the disposable workspace fixture.
mkdir "$tmp/bin"
export PATH="$tmp/bin:$PATH" TMPDIR="$tmp"
cat > "$tmp/bin/docker" <<'DOCKER'
#!/usr/bin/env bash
set -eu
echo "$*" >> "$TMPDIR/calls"
case "$*" in
    info*) echo linux/amd64 ;;
    *' --interface') echo "${VERSION:-1}" ;;
    *' v1 verify '*)
        cat > "$TMPDIR/received"
        echo 'fixture build'
        exit "${RESULT:-0}" ;;
    *) exit 99 ;;
esac
DOCKER
chmod +x "$tmp/bin/docker"
git -C "$core" archive --format=tar "$old_core" > "$tmp/expected"
echo edit >> "$core/.gitmodules"
echo latest > build-image.lock
./build.sh verify
cmp "$tmp/expected" "$tmp/received"
grep -Fq "$(git show HEAD:build-image.lock) causeway-build v1 verify core" "$tmp/calls"
git restore build-image.lock
git -C "$core" restore .gitmodules
git -C "$viewer" archive --format=tar --prefix="$nested/" "$old_viewer" >> "$tmp/expected"
./build.sh verify --viewer
cmp "$tmp/expected" "$tmp/received"
./build.sh verify --viewer --core "$old_core"
cmp "$tmp/expected" "$tmp/received"
mv "$v" "$v.missing"
reason='Cannot fetch' reject ./build.sh verify --viewer --core "$old_core"
./build.sh verify --core "$old_core"
mv "$v.missing" "$v"
reason='full commit' reject ./build.sh verify --core main
unlink "$tmp/received"
VERSION=2 reason='Expected causeway-build' reject ./build.sh verify
[[ ! -e $tmp/received ]]
RESULT=42 reason='fixture build' reject ./build.sh verify --viewer
grep -q 'fixture build' "$(sed -n 's/^Verification log: //p' "$tmp/rejected")"
git diff --exit-code

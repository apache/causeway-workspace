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
work=$(mktemp -d)
cd "$work"
tar --ignore-zeros -xf -
export MAVEN_OPTS="-Duser.home=$HOME"
maven=(mvn -B -ntp -DskipTests -Dgithub)
echo "Stage: Install the supplemental model"
"${maven[@]}" -f supplemental-model/pom.xml install
if [[ $1 == licences ]]; then
    echo "Stage: Check source headers with Apache RAT"
    "${maven[@]}" -Pviewer-webcomponents org.apache.rat:apache-rat-plugin:check \
        -Drat.numUnapprovedLicenses=100000 -Drat.OutputStyle=xml | tee reactor.log
    sed -n 's|^\[INFO\]   from \(.*pom.xml\)$|\1|p' reactor.log > modules.txt
    total=$(sed -n 's|^\[INFO\] Building .*\[1/\([0-9]*\)\]$|\1|p' reactor.log)
    test -s modules.txt
    test "$(sort -u modules.txt | wc -l)" -eq "$total"
    check_reports rat > /out/rat-files.txt
    python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET

with open('/out/rat-errors.txt', 'w') as errors:
    for name in Path('/out/rat-files.txt').read_text().splitlines():
        root = ET.parse(name)
        count = int(root.find(".//statistic[@name='Unapproved']").attrib["count"])
        files = [
            resource.attrib["name"] for resource in root.iter("resource")
            if resource.find("license[@approval='false']") is not None]
        for file in files:
            print(name, file, file=errors)
        if count != len(files):
            raise SystemExit(f"Cannot reconcile RAT report {name}")
PY
    # Keep non-installed sample dependencies available through the same reactor.
    echo "Stage: Build modules and collect Maven dependency licences"
    "${maven[@]}" -Pviewer-webcomponents package license:download-licenses -Dlicense.connectTimeout=500
    check_reports licence > /out/licence-files.txt
    echo "Stage: Compare dependency licences with the supplemental model"
    groovy scripts/checkmissinglicenses.groovy | tee /out/licences.txt
else
    echo "Stage: Build configuration metadata"
    "${maven[@]}" -pl core/config -am install
    meta=core/config/target/classes/META-INF/spring-configuration-metadata.json
    sections=core/config/src/main/adoc/modules/config/pages/sections
    test -s "$meta"
    echo "Stage: Generate configuration pages with Groovy and Pandoc"
    mkdir generated
    # The upstream generator ignores Pandoc's exit status. Record each failure.
    export PANDOC_BIN="$(command -v pandoc)"
    mkdir bin
    cat > bin/pandoc <<'PANDOC'
#!/bin/bash
"$PANDOC_BIN" "$@" || { touch /out/pandoc-failed; exit 1; }
touch /out/pandoc-used
PANDOC
    chmod +x bin/pandoc
    PATH="$PWD/bin:$PATH" groovy core/config/generateConfigDocs.groovy -f "$meta" -o generated
    test -f /out/pandoc-used
    test ! -e /out/pandoc-failed
    test -s generated/_nav.adoc
    sed -n 's|^.*xref:refguide:config:sections/\([a-zA-Z0-9_.-]*\)\.adoc\[.*|\1|p' generated/_nav.adoc > sections.txt
    grep -Fxq causeway.core.config sections.txt
    check_sections generated adoc
    dos2unix -q generated/*.adoc
    cp generated/*.adoc "$sections/"
    echo "Stage: Build Antora site with Kroki and the pinned UI"
    sed 's|https://github.com/apache/causeway-antora/blob/master/build/ui-bundle.zip?raw=true|./build/ui-bundle.zip|' antora/playbooks/site.yml > site.yml
    grep -q 'url: ./build/ui-bundle.zip' site.yml
    grep -q '^    - asciidoctor-kroki' site.yml
    test -s build/ui-bundle.zip
    for repo in . viewers/webcomponents; do
        git -C "$repo" init -q -b main
        git -C "$repo" -c user.name=Preview -c user.email=preview@example.invalid commit -qm preview --allow-empty
    done
    export NODE_OPTIONS=--max-old-space-size=4096
    antora --redirect-facility static --stacktrace site.yml
    test -s antora/target/site/docs/latest/about.html
    check_sections antora/target/site/refguide/latest/config/sections html
    cp -R antora/target/site /out/
fi
echo "Complete: $1"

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

# Maven 3.10 lists every reactor POM, including the top-level pom.xml.
check_reports() {
    local kind=$1 pom report
    while IFS= read -r pom; do
        report=$(dirname "$pom")/target
        if [[ $kind == rat ]]; then
            # Modules without Causeway's reportFile setting use RAT's default name.
            if [[ -e $report/rat.xml ]]; then
                report=$report/rat.xml
            else
                report=$report/rat.txt
            fi
        else
            report=$report/generated-resources/licenses.xml
        fi
        [[ -s $report ]] || { echo "Missing or empty $report" >&2; return 1; }
        echo "$report"
    done < modules.txt
}

check_sections() {
    local directory=$1 extension=$2 section
    while IFS= read -r section; do
        [[ -s $directory/$section.$extension ]] || {
            echo "Missing $directory/$section.$extension" >&2
            return 1
        }
    done < sections.txt
}

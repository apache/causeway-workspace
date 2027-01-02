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

"""Fixed operations for a pinned release procedure."""
from pathlib import Path
import re
import subprocess
import time

import tools
from doctor import Diagnostics
from procedure import SOFTWARE, require
from records import CORE, git, inputs, pin


def changed(head, pins):
    current = dict(core=pin(".", head, CORE), antora=pin(".", head, "repos/causeway-antora"),
                   image=git("show", f"{head}:build-image.lock"))
    return [key for key in current if current[key] != pins[key]]


def dependencies(steps):
    # Procedure validation requires topological order.
    roots = {"candidate.sources": {"core", "viewer"}, "candidate.website": {"antora"},
             "candidate.verify-core": {"image"}, "candidate.tag": {"staging"}}
    if steps.get("candidate.licences", {}).get("operation") == "licences":
        roots["candidate.licences"] = {"image", "core", "viewer"}
        roots["candidate.website"].update(("image", "core", "viewer"))
    # Software readiness gates execution, without making independent evidence
    # (such as source inspection) depend on every toolchain or source change.
    automatic = steps.get(SOFTWARE, {}).get("operation") == "doctor"
    if automatic:
        roots[SOFTWARE] = {"core", "viewer", "antora", "image"}
    result = {}
    for key, step in steps.items():
        parents = (k for k in step["requires"] if not (automatic and k == SOFTWARE))
        result[key] = roots.get(key, set()).union(*(result[k] for k in parents))
    return result


def command(operation, pins):
    if operation == "doctor":
        return ["./build.sh", "doctor"]
    if operation == "inspect":
        return ["Inspect committed core, nested viewer and Antora objects"]
    if operation == "licences":
        return ["Docker · Apache RAT, Maven licence collection and Groovy comparison"]
    if operation == "website":
        return ["Docker · Groovy, Pandoc and Antora with Kroki"]
    require(operation in ("verify-core", "verify-viewer"), "Unsupported operation")
    flags = ["--viewer"] if operation == "verify-viewer" else []
    return ["./build.sh", "verify", *flags, "--core", pins["core"]]


def inspect_commit(repo, commit):
    require(Path(repo, ".git").exists(), "Initialise all pinned checkouts first")
    git("cat-file", "-e", commit + "^{commit}", repo=repo)


class Progress:
    """Sample Maven module changes without losing any evidence from the stream."""

    def __init__(self):
        self.last = 0

    def show(self, line):
        if line.startswith("Stage: "):
            print(f"\n  {line[7:]}", flush=True)
        match = re.fullmatch(r"\[INFO\] Building (.+?) +(\[\d+/\d+\])", line)
        if match and time.monotonic() - self.last >= 20:
            print(f"  {match[2]:>10}  {match[1]}", flush=True)
            self.last = time.monotonic()


def execute(operation, pins, head, *, standalone=False):
    if operation == "doctor":
        platform = Diagnostics().run(pins)
        require(platform, "Software prerequisites failed. Fix the reported issues and see release next.")
        require(git("rev-parse", "HEAD") == head and not changed(head, pins), "Selection changed")
        return platform
    selected = inputs(head)
    require(all(selected[k] == pins[k] for k in selected if k != "workspace"), "Selection changed")
    if operation == "inspect":
        for repo, name in ((CORE, "core"), (CORE + "/viewers/webcomponents", "viewer"),
                           ("repos/causeway-antora", "antora")):
            inspect_commit(repo, pins[name])
        return "objects-present"

    if operation in tools.RESULTS:
        result = tools.generate(operation, pins, head, Progress(), standalone=standalone)
        require(git("rev-parse", "HEAD") == head and not changed(head, pins), "Selection changed")
        return result

    viewer = operation == "verify-viewer"
    scope = "viewer" if viewer else "core"
    expected = [f"Workspace {head} scope {scope} core {pins['core']} image {pins['image']}"]
    if viewer:
        expected.append("Viewer " + pins["viewer"])
        manifest = git("show", pins["core"] + ":scripts/ci/viewer-tests.list", repo=CORE)
        suites = {"node": [], "java": []}
        for line in manifest.splitlines():
            match = re.fullmatch(r"(node|java) ([a-zA-Z0-9][a-zA-Z0-9_-]*)", line)
            require(match and match[2] not in suites[match[1]], "Invalid viewer test list")
            suites[match[1]].append(match[2])
        require(all(suites.values()), "Missing node or java tests")
        confirmation = "Viewer tests confirmed for " + ", ".join(suites["node"] + suites["java"])
    banners, confirmations = [], []
    successes = 0
    failure = False
    progress = Progress()
    phases = ["Supplemental model", "Test dependencies", "Reactor validation", "Maven verification"]
    print("  Preparing pinned sources and build image", flush=True)
    with subprocess.Popen(command(operation, pins), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          errors="replace", stdin=subprocess.DEVNULL) as process:
        for raw in process.stdout:
            line = re.sub(r"\x1b\[[0-9;]*m", "", raw).strip()
            if line.startswith("Verification log: "):
                print(f"  Full log    {line[18:]}", flush=True)
            progress.show(line)
            if line.startswith(("Workspace ", "Viewer ")) and not line.startswith("Viewer tests confirmed"):
                banners.append(line)
            if line.startswith("Viewer tests confirmed"):
                confirmations.append(line)
            if line == "[INFO] BUILD SUCCESS":
                if successes < len(phases):
                    print(f"  Passed      {phases[successes]}", flush=True)
                successes += 1
            failure |= line == "[INFO] BUILD FAILURE"
        require(process.wait() == 0, "Verification failed")
    # Image v1 runs bootstrap, dependency:get, validation and clean verify.
    require(banners == expected and successes >= 4 and not failure, "Missing or mismatched build evidence")
    require(not viewer or confirmations == [confirmation], "Missing or incomplete viewer evidence")
    if viewer:
        print(f"  Passed      {len(suites['node'])} Node and {len(suites['java'])} Java viewer test groups")
    return "maven-and-viewer-tests" if viewer else "maven-success"

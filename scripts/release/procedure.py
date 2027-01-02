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

"""Data-only procedures and guide coverage."""
import re
from string import Formatter

import yaml

GUIDE = "antora/components/comguide/modules/ROOT/pages"
CHAPTERS = ("release-process-prereqs", "cutting-a-release", "verifying-releases",
            "post-release-successful", "post-release-unsuccessful")
FIELDS = {"id", "scope", "path", "requires", "guide", "sections", "instructions",
          "approval", "recovery", "evidence", "optional", "operation", "mode"}
INPUTS = {"version", "snapshot", "jira", "manager", "rc", "branch", "tag",
          "workspace", "core", "viewer", "antora", "image", "staging"}
OPERATIONS = {"candidate.sources": "inspect", "candidate.verify-core": "verify-core",
              "candidate.verify-viewer": "verify-viewer"}
SOFTWARE = "preparation.software"
VOTE = "vote.record-result"


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        require(len(node.value) == len(mapping), "Duplicate YAML key")
        return mapping


def load(text, name):
    try:
        data = yaml.load(text, Loader=Loader)
    except (yaml.YAMLError, ValueError, RecursionError) as error:
        raise ValueError(f"Invalid or duplicate YAML in {name}") from error
    require(isinstance(data, dict), f"Expected mapping in {name}")
    return data


def strings(values):
    return isinstance(values, list) and all(isinstance(x, str) and x.strip() for x in values)


def procedure(text):
    data = load(text, "procedure.yaml")
    require(set(data) == {"schema", "steps"} and type(data["schema"]) is int and data["schema"] in (1, 2, 3, 4, 5, 6) and
            isinstance(data["steps"], list), "Unsupported procedure schema")
    operations = OPERATIONS | ({SOFTWARE: "doctor"} if data["schema"] >= 3 else {})
    if data["schema"] >= 5:
        operations.update({"candidate.licences": "licences", "candidate.website": "website"})
    fields = FIELDS | {"skippable"} if data["schema"] >= 4 else FIELDS
    steps = {}
    for number, step in enumerate(data["steps"], 1):
        msg = f"Invalid procedure step {number}"
        require(isinstance(step, dict) and set(step) == fields, msg)
        key = step["id"]
        require(isinstance(key, str) and re.fullmatch(r"[a-z]+[.][a-z0-9-]+", key)
                and key not in steps, msg + " (invalid or duplicate ID)")
        msg = f"Invalid procedure step {key}"
        require(step["scope"] in ("release", "candidate") and step["mode"] in ("manual", "automated", "external")
                and step["path"] in ("always", "passed", "failed")
                and step["guide"] in CHAPTERS and strings(step["sections"]) and step["sections"]
                and strings(step["requires"]) and type(step["optional"]) is bool
                and step["operation"] in ("manual", *operations.values())
                and step["evidence"] in ("confirm", "thread", "issue", "staging", "vote", "commit"), msg)
        if data["schema"] >= 4:
            eligible = step["mode"] == "manual" and step["evidence"] != "vote"
            if data["schema"] >= 6 and step["mode"] == "automated":
                eligible = key.startswith("candidate.") and step["scope"] == "candidate"
            require(type(step["skippable"]) is bool and (not step["skippable"] or eligible),
                    msg + " invalid skip policy")
        if data["schema"] == 1:
            require(step["mode"] == "manual", msg)
        else:
            require(step["operation"] == operations.get(key, "manual") and
                    (step["mode"] == "automated") == (key in operations), msg + " operation")
            if (key.startswith(("publish.", "cleanup.")) and key != "cleanup.reset") or key in (
                    "candidate.deploy", "candidate.tag", "candidate.close", "candidate.push",
                    "candidate.helloworld", "candidate.simpleapp", "candidate.preview", "vote.call"):
                require(step["mode"] == "external", msg + " needs approval")
            if key.startswith(("publish.", "cleanup.")):
                require(step["path"] == ("passed" if key.startswith("publish.") else "failed"), msg)
            if key in operations:
                require(step["scope"] == "candidate" and not step["optional"], msg)
        require((step["evidence"] == "vote") == (key == VOTE), msg)
        require(not step["optional"] or step["evidence"] == "confirm", msg)
        for field in ("instructions", "approval", "recovery"):
            value = step[field]
            require(isinstance(value, str) and value.strip(), msg)
            for _, name, spec, conversion in Formatter().parse(value):
                if name is not None:
                    require(name in INPUTS and not spec and not conversion, msg + " placeholder")
        # Ordered prerequisites make cycles and forward references impossible.
        for parent in step["requires"]:
            require(parent in steps, f"{key}: unknown, cyclic or later dependency {parent}")
            require(steps[parent]["path"] in ("always", step["path"]), msg + " path")
            if step["scope"] == "release":
                require(steps[parent]["scope"] == "release", msg + " scope")
        if step["path"] != "always":
            require(VOTE in steps and step["scope"] == "candidate", msg + " vote")
        steps[key] = step
    require(VOTE in steps and steps[VOTE]["path"] == "always" and
            steps[VOTE]["scope"] == "candidate" and
            all(any(s["path"] == p for s in steps.values()) for p in ("passed", "failed")),
            "Missing vote or result path")
    if data["schema"] >= 2:
        require(operations.keys() <= steps.keys(), "Missing automated checks")
    if data["schema"] >= 3:
        require(next(iter(steps)) == SOFTWARE and steps[SOFTWARE]["path"] == "always"
                and steps[SOFTWARE]["evidence"] == "confirm"
                and {SOFTWARE, "preparation.consensus"} <= set(steps["candidate.sources"]["requires"]),
                "Invalid software prerequisites")
    return steps


def coverage(steps, chapter_text):
    problems = []
    counts = {}
    for chapter in CHAPTERS:
        actual = set(re.findall(r"^==+ (.+)$", chapter_text(chapter), re.MULTILINE))
        chapter_steps = [step for step in steps.values() if step["guide"] == chapter]
        mapped = {title for step in chapter_steps for title in step["sections"]}
        counts[chapter] = (len(chapter_steps), len(actual))
        for kind, diff in [("unmapped", actual - mapped), ("obsolete", mapped - actual)]:
            problems.extend(f"{chapter}: {kind} {title}" for title in sorted(diff))
    require(not problems, "\n".join(problems))
    return counts

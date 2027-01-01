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

"""Manual release tracking. Instructions are displayed, never executed."""
import argparse
from datetime import datetime, timezone
import json
import re

from procedure import GUIDE, VOTE, require
from records import CORE, PROCEDURE, Records, check_coverage, git, inputs, oid, read_procedure

PATTERNS = {
    "snapshot": r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.]+)?-SNAPSHOT",
    "rc": r"RC[1-9][0-9]{0,5}",
    "manager": r"[A-Za-z][A-Za-z0-9._-]{0,63}",
    "issue": r"CAUSEWAY-[1-9][0-9]{0,8}",
    "thread": r"https://lists\.apache\.org/thread/[A-Za-z0-9_-]{1,100}/?",
    "commit": r"[0-9a-f]{40}",
    "staging": r"[1-9][0-9]{0,9}",
    "vote": r"passed|failed",
    "reason": r"not-applicable|unavailable|duplicate-review",
}


def checked(kind, value):
    require(isinstance(value, str) and re.fullmatch(PATTERNS[kind], value), f"Invalid {kind} value")
    return value


def ask(kind, prompt):
    return checked(kind, input(prompt + ": ").strip())


def confirm():
    require(input("Record locally? [y/N] ").strip().lower() == "y", "Cancelled")


def actor():
    name = git("config", "user.name")
    require(re.fullmatch(r"[\w .'-]{1,100}", name), "Configure a public Git user.name")
    return {"operator": name, "utc": datetime.now(timezone.utc).isoformat(), "mode": "manual"}


def validate_actor(record):
    name = record.get("operator")
    timestamp = record.get("utc")
    require(isinstance(name, str) and re.fullmatch(r"[\w .'-]{1,100}", name)
            and isinstance(timestamp, str) and timestamp.endswith("+00:00")
            and record.get("mode") == "manual", "Invalid operator or timestamp")
    try:
        datetime.fromisoformat(timestamp)
    except ValueError:
        raise ValueError("Invalid completion time") from None


def validate_entry(step, record):
    require(isinstance(record, dict), "Malformed completion")
    validate_actor(record)
    fields = {"operator", "utc", "mode", "outcome"}
    kind = step["evidence"]
    outcome = record.get("outcome")
    if outcome == "skipped":
        require(step["optional"], "Cannot skip a required step")
        checked("reason", record.get("reason"))
        fields.add("reason")
    else:
        if kind == "vote":
            checked("vote", outcome)
            kind = "thread"
        else:
            require(outcome == "done", "Invalid manual outcome")
        if kind != "confirm":
            checked(kind, record.get("evidence"))
            fields.add("evidence")
    require(set(record) == fields, "Unexpected completion fields")


def candidate(store, context):
    rc = context["rc"]
    require(not any(path.startswith(f"{store.base}/{rc}/") for path in store.files),
            "Candidate already recorded")
    require(not git("diff", "--cached", "--name-only", store.head, "--",
                    "repos", "build-image.lock", PROCEDURE),
            "Review and commit staged release inputs before capturing pins")
    pins = inputs(store.head)
    print(f"Release {context['version']} {rc} for {context['jira']} managed by {context['manager']}")
    print(f"Next snapshot {context['snapshot']} on workspace branch {store.branch}")
    for key, value in pins.items():
        print(f"{key}: {value}")
    confirm()
    return {"release.yaml": context, f"{rc}/candidate.yaml": dict(rc=rc, **pins, **actor()),
            f"{rc}/progress.yaml": {}}


def start(store):
    require(not store.files, "Release already exists. Use release status.")
    tree = git("rev-parse", f"{store.head}:{PROCEDURE}")
    read_procedure(tree)
    context = dict(schema=1, version=store.version, procedure=tree, start=store.head,
                   snapshot=ask("snapshot", "Next snapshot (e.g. 4.0.0-SNAPSHOT)"),
                   rc=ask("rc", "Candidate (e.g. RC1)"),
                   jira=ask("issue", "Umbrella issue (CAUSEWAY-...)"),
                   manager=ask("manager", "Release manager Apache ID"))
    updates = candidate(store, context)
    updates["preparation.yaml"] = {}
    store.save(updates, f"starts {store.version} {context['rc']}")


class Release:
    def __init__(self, store):
        self.store = store
        ctx = self.context = store.read("release.yaml")
        require(set(ctx) == {"schema", "version", "start", "procedure", "manager", "jira", "snapshot", "rc"}
                and ctx.get("schema") == 1 and ctx.get("version") == store.version,
                "Invalid release context")
        self.rc = checked("rc", ctx.get("rc"))
        for field in ("snapshot", "manager", "jira"):
            checked("issue" if field == "jira" else field, ctx.get(field))
        tree = git("rev-parse", f"{oid(ctx.get('start'))}:{PROCEDURE}")
        require(ctx.get("procedure") == tree, "Procedure revision mismatch")
        self.steps = read_procedure(tree)
        self.pins = store.read(f"{self.rc}/candidate.yaml")
        require(set(self.pins) == {"rc", "workspace", "core", "viewer", "antora", "image",
                                   "operator", "mode", "utc"} and self.pins["rc"] == self.rc, "Candidate mismatch")
        validate_actor(self.pins)
        for key in ("workspace", "core", "viewer", "antora"):
            oid(self.pins.get(key))
        require(isinstance(self.pins["image"], str) and re.fullmatch(r"[a-z0-9./:_-]+@sha256:[0-9a-f]{64}", self.pins.get("image", "")),
                "Invalid candidate image")
        self.shared = store.read("preparation.yaml")
        self.progress = store.read(f"{self.rc}/progress.yaml")
        for scope, entries in (("release", self.shared), ("candidate", self.progress)):
            for key, entry in entries.items():
                require(key in self.steps and self.steps[key]["scope"] == scope
                        and isinstance(entry, dict) and entry.get("mode") == "manual",
                        "Invalid completion record")
                validate_entry(self.steps[key], entry)
        self.entries = self.shared | self.progress
        self.vote = self.progress.get(VOTE, {}).get("outcome")
        for key in self.entries:
            step = self.steps[key]
            require(step["path"] in ("always", self.vote) and
                    all(parent in self.entries for parent in step["requires"]),
                    "Inconsistent vote path or incomplete prerequisites")
        self.values = dict(ctx, **{k: self.pins[k] for k in ("workspace", "core", "viewer", "antora", "image")})
        self.values.update(branch=f"release-{store.version}-{self.rc}",
                           tag=f"causeway-{store.version}-{self.rc}",
                           staging=self.progress.get("candidate.deploy", {}).get("evidence", "<pending staging ID>"))

    def describe(self, key):
        require(key in self.steps, "Unknown step. See release status.")
        step = self.steps[key]
        blockers = [dep for dep in step["requires"] if dep not in self.entries]
        if step["path"] not in ("always", self.vote):
            state = "excluded" if self.vote else "awaiting-vote"
        elif key in self.entries:
            state = "complete"
        else:
            state = "blocked" if blockers else "ready"
        info = dict(step, state=state, blockers=blockers, record=self.entries.get(key))
        for name in ("instructions", "approval", "recovery"):
            info[name] = step[name].format_map(self.values)
        info["guide"] = (f"https://github.com/apache/causeway/blob/{self.pins['core']}/"
                         f"{GUIDE}/{step['guide']}.adoc")
        return info

    def view(self, args):
        rows = [self.describe(k) for k in self.steps]
        ready = next((s for s in rows if s["state"] == "ready"), None)
        if args.command == "explain":
            rows = [self.describe(args.step)]
        elif args.command == "next":
            rows = [ready] if ready else []
        summary = ready["id"] if ready else (
            "Use release candidate next" if self.vote == "failed" else "Release complete")
        if args.json:
            print(json.dumps(dict(schema=1, context=self.context, inputs=self.pins,
                                  next=summary, steps=rows), sort_keys=True))
            return
        print(f"{self.store.version} {self.rc} · {self.context['manager']} · {self.context['jira']}")
        print("Snapshot", self.context["snapshot"], "· procedure", self.context["procedure"])
        for name in ("workspace", "core", "viewer", "antora", "image"):
            print(f"{name}: {self.pins[name]}")
        for step in rows:
            print(f"{step['state']:14} {step['id']}  {step['instructions']}")
            if step["record"]:
                print("  Recorded", json.dumps(step["record"], ensure_ascii=False))
            if step["state"] == "blocked":
                print("  Waiting for", ", ".join(step["blockers"]))
            if args.command != "status":
                for field in ("scope", "mode", "operation", "optional", "requires", "approval", "evidence", "recovery", "guide", "sections"):
                    print(f"  {field}: {step[field]}")
        print("Next:", summary)

    def done(self, key):
        step = self.describe(key)
        require(step["state"] == "ready", f"{key} is {step['state']}. See release next.")
        print(key, step["instructions"], step["approval"], sep="\n")
        record = dict(actor(), outcome="done")
        kind = step["evidence"]
        if step["optional"] and input("Skip optional review? [y/N] ").lower() == "y":
            record.update(outcome="skipped", reason=ask("reason", "not-applicable, unavailable or duplicate-review"))
        elif kind == "vote":
            record.update(outcome=ask("vote", "Vote outcome (passed or failed)"),
                          evidence=ask("thread", "Public vote thread URL at lists.apache.org/thread/..."))
        elif kind != "confirm":
            record["evidence"] = ask(kind, {"commit": "Full commit ID", "thread": "Public lists.apache.org/thread/... URL",
                                            "staging": "Numeric staging ID", "issue": "CAUSEWAY issue"}[kind])
        print(json.dumps(record))
        confirm()
        shared = step["scope"] == "release"
        path = "preparation.yaml" if shared else f"{self.rc}/progress.yaml"
        entries = self.shared if shared else self.progress
        self.store.save({path: entries | {key: record}}, f"records {self.rc} {key}")

    def rollover(self):
        require(self.vote == "failed" and all(self.describe(k)["state"] in ("complete", "excluded")
                                             for k in self.steps), "Requires failed vote and completed cleanup")
        rc = checked("rc", f"RC{int(self.rc[2:]) + 1}")
        self.store.save(candidate(self.store, dict(self.context, rc=rc)), f"starts {self.store.version} {rc}")


def main():
    parser = argparse.ArgumentParser(prog="./build.sh release")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start")
    for name in ("status", "next", "explain", "done"):
        command = commands.add_parser(name)
        if name in ("explain", "done"):
            command.add_argument("step")
        if name != "done":
            command.add_argument("--json", action="store_true")
    commands.add_parser("candidate").add_argument("action", choices=["next"])
    commands.add_parser("check-guide").add_argument("--core-dir", default=CORE)
    args = parser.parse_args()
    if args.command == "check-guide":
        return check_coverage(args.core_dir)
    store = Records()
    if args.command == "start":
        return start(store)
    release = Release(store)
    if args.command == "done":
        return release.done(args.step)
    if args.command == "candidate":
        return release.rollover()
    release.view(args)

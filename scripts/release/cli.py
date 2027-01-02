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

"""Release tracking with confirmed local checks."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
import re
import shutil
import subprocess
import sys
import time
from textwrap import fill, shorten

import yaml

import checks
import tools
from doctor import PLATFORMS
from procedure import GUIDE, SOFTWARE, VOTE, require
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
}


def status_detail(step):
    record = step["record"]
    if step["state"] == "stale":
        return "Inputs changed"
    if step["state"] == "blocked":
        return ", ".join(step["blockers"])
    if step["state"] == "ready":
        return "Optional" if step["optional"] else ""
    if step["state"] == "awaiting-vote":
        return "If vote " + ("passes" if step["path"] == "passed" else "fails")
    if record:
        if step["state"] == "skipped":
            return record["reason"]
        if record["outcome"] != "done":
            return record["outcome"]
        return record.get("result") or record["operator"]
    return ""


def show_status(context, rows, drift, summary, no_pager):
    counts = Counter(s["state"] for s in rows)
    totals = " · ".join(f"{count} {state.replace('-', ' ')}" for state, count in counts.items())
    lines = [f"Release {context['version']} {context['rc']} · {context['jira']} · {context['manager']}",
             f"{len(rows)} steps · {totals}"]
    if drift:
        lines.append("Changed inputs: " + ", ".join(drift))
    lines.extend([f"Next: {summary}", "Run ./build.sh release next for instructions.", ""])

    columns, height = shutil.get_terminal_size()
    step_width = max(len(row["id"]) for row in rows)
    prefix = f"    {'Step':{step_width}}  {'State':13}  {'Mode':9}"
    detail_width = columns - len(prefix) - 3
    lines.append(prefix + ("  Result / waiting for" if detail_width >= 20 else ""))
    lines.append("-" * min(columns - 1, len(prefix) + 26))
    phase = None
    for step in rows:
        group = step["id"].split(".")[0]
        if phase and group != phase:
            lines.append("")
        phase = group
        marker = "->" if summary == step["id"] else "  "
        state = step["state"].replace("-", " ")
        line = f"{marker}  {step['id']:{step_width}}  {state:13}  {step['mode']:9}"
        if detail_width >= 20:
            line += "  " + shorten(status_detail(step), width=detail_width, placeholder="...")
        lines.append(line.rstrip())
    lines.extend(["", "Details: ./build.sh release explain STEP"])
    text = "\n".join(lines) + "\n"
    if (not no_pager and sys.stdout.isatty() and sys.stdin.isatty()
            and os.environ.get("TERM") != "dumb" and len(lines) >= height):
        try:
            result = subprocess.run(["less", "-F"], input=text, text=True,
                                    env=dict(os.environ, LESSHISTFILE="-"))
            if result.returncode == 0:
                return
        except OSError:
            pass
    sys.stdout.write(text)


def checked(kind, value):
    require(isinstance(value, str) and re.fullmatch(PATTERNS[kind], value), f"Invalid {kind} value")
    return value


# Catch common accidental pastes before previewing or storing public evidence.
PRIVATE_OR_LOG = re.compile(
    r"""\b(?:password|passphrase|passwd|(?:access[_-]?)?token|api[_-]?key|secret|authorization)["']?\s*[:=>]"""
    r"|-----BEGIN [A-Z ]*PRIVATE KEY|\bBearer\s+\S+|https?://[^/\s]+:[^/\s]+@"
    r"|^\s*\[(?:TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL)\]",
    re.IGNORECASE,
)


def valid_reason(value):
    return (isinstance(value, str) and bool(value.strip()) and value.isprintable()
            and not PRIVATE_OR_LOG.search(value))


def ask_reason():
    while True:
        reason = input("Reason for skipping (committed to Git, omit secrets): ").strip()
        if valid_reason(reason):
            return reason
        print("Enter a non-empty reason on one line without credentials, logs or control characters.")


def ask(kind, prompt, default=None):
    hint = f" [{default}]" if default is not None else ""
    value = input(f"{prompt}{hint}: ").strip()
    if kind == "issue" and value.isdecimal():
        value = "CAUSEWAY-" + value
    return checked(kind, value or default)


def next_snapshot(version):
    major = version.split(".", 1)[0]
    return f"{major}.0.0-SNAPSHOT"


def confirm(action, branch):
    require(input(f"{action} and commit locally to {branch}? [y/N] ").strip().lower() == "y", "Cancelled")


def actor():
    name = git("config", "user.name")
    require(re.fullmatch(r"[\w .'-]{1,100}", name), "Configure a public Git user.name")
    return {"operator": name, "utc": datetime.now(timezone.utc).isoformat(), "mode": "manual"}


def validate_actor(record, mode="manual"):
    name = record.get("operator")
    timestamp = record.get("utc")
    require(isinstance(name, str) and re.fullmatch(r"[\w .'-]{1,100}", name)
            and isinstance(timestamp, str) and timestamp.endswith("+00:00")
            and record.get("mode") == mode, "Invalid operator or timestamp")
    try:
        datetime.fromisoformat(timestamp)
    except ValueError:
        raise ValueError("Invalid completion time") from None


def require_skippable(step):
    require(step["mode"] != "external", "External actions cannot be skipped.")
    require(step.get("skippable"), f"{step['id']} cannot be skipped under this release procedure.")


def validate_entry(step, record):
    require(isinstance(record, dict), "Malformed completion")
    if step["mode"] == "automated" and record.get("outcome") == "skipped":
        require_skippable(step)
    elif step["mode"] == "automated":
        validate_actor(record, "automated")
        expected = {**tools.RESULTS, "inspect": "objects-present", "verify-core": "maven-success",
                    "verify-viewer": "maven-and-viewer-tests"}
        require(set(record) == {"operator", "utc", "mode", "outcome", "operation", "result", "head"}
                and record["outcome"] == "done" and record["operation"] == step["operation"]
                and (record["result"] in PLATFORMS.values() if step["operation"] == "doctor"
                     else record["result"] == expected[step["operation"]]), "Invalid check evidence")
        oid(record["head"])
        return
    validate_actor(record)
    fields = {"operator", "utc", "mode", "outcome"}
    kind = step["evidence"]
    outcome = record.get("outcome")
    if outcome == "skipped":
        # Earlier procedures allowed optional reviews through done, including approved external actions.
        require(step.get("skippable", step["optional"]), "Invalid skipped step")
        require(valid_reason(record.get("reason")), "Invalid skip reason")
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


def candidate(store, context, refresh=False):
    rc = context["rc"]
    require(refresh or not any(path.startswith(f"{store.base}/{rc}/") for path in store.files),
            "Candidate already recorded")
    require(not git("diff", "--cached", "--name-only", store.head, "--",
                    "repos", "build-image.lock", PROCEDURE),
            "Review and commit staged release inputs before capturing pins")
    pins = inputs(store.head)
    print(f"Release {context['version']} {rc} for {context['jira']} managed by {context['manager']}")
    print(f"Next snapshot {context['snapshot']} on workspace branch {store.branch}")
    for key, value in pins.items():
        print(f"{key}: {value}")
    confirm("Save release records", store.branch)
    return {"release.yaml": context, f"{rc}/candidate.yaml": dict(rc=rc, **pins, **actor()),
            f"{rc}/progress.yaml": {}}


def start(store):
    require(not store.files, "Release already exists. Use release status.")
    tree = git("rev-parse", f"{store.head}:{PROCEDURE}")
    read_procedure(tree)
    context = dict(schema=1, version=store.version, procedure=tree, start=store.head,
                   snapshot=ask("snapshot", "Next snapshot", next_snapshot(store.version)),
                   rc=ask("rc", "Candidate", "RC1"),
                   jira=ask("issue", "Umbrella issue (number or CAUSEWAY key)"),
                   manager=ask("manager", "Release manager Apache ID"))
    updates = candidate(store, context)
    updates["preparation.yaml"] = {}
    store.save(updates, f"starts {store.version} {context['rc']}")
    print("Run ./build.sh release next to see the first checklist step.")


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
        self.entries = self.shared | self.progress
        self.modern = self.steps.get("candidate.sources", {}).get("mode") == "automated"
        self.needs_doctor = self.steps.get(SOFTWARE, {}).get("operation") == "doctor"
        self.depends = checks.dependencies(self.steps)
        self.drift = checks.changed(store.head, self.pins) if self.modern else []
        self.attempt_path = f"{self.rc}/attempt.yaml"
        self.attempt = (store.read(self.attempt_path)
                        if str(store.base / self.attempt_path) in store.files else {})
        for scope, entries in (("release", self.shared), ("candidate", self.progress)):
            for key, entry in entries.items():
                require(key in self.steps and self.steps[key]["scope"] == scope
                        and isinstance(entry, dict), "Invalid completion record")
                record = entry.copy()
                if self.modern:
                    require(record.pop("inputs", None) == self.binding(key), "Incorrect completion inputs")
                    if self.steps[key]["mode"] == "external":
                        self.validate_attempt(record.pop("approval", None), key, ("approved",))
                validate_entry(self.steps[key], record)
        self.vote = self.progress.get(VOTE, {}).get("outcome")
        for key in self.entries:
            step = self.steps[key]
            require(step["path"] in ("always", self.vote) and
                    all(parent in self.entries or (self.needs_doctor and parent == SOFTWARE)
                        for parent in step["requires"]),
                    "Inconsistent vote path or incomplete prerequisites")
        self.values = dict(ctx, **{k: self.pins[k] for k in ("workspace", "core", "viewer", "antora", "image")})
        self.values.update(branch=f"release-{store.version}-{self.rc}",
                           tag=f"causeway-{store.version}-{self.rc}",
                           staging=self.progress.get("candidate.deploy", {}).get("evidence", "<pending staging ID>"))

        self.frozen = ("candidate.tag" in self.entries or "vote.call" in self.entries or
                       bool(git("tag", "--list", self.values["tag"], f"{store.version}-{self.rc}")))
        if self.attempt:
            key = self.attempt.get("step")
            require(isinstance(key, str) and key in self.steps and key not in self.entries,
                    "Invalid pending step")
            self.validate_attempt(self.attempt, key, ("approved", "running", "failed"))

    def binding(self, key):
        bound = {"procedure": self.context["procedure"]}
        if self.steps[key]["scope"] == "candidate":
            bound["rc"] = self.rc
            for name in sorted(self.depends[key]):
                if name == "staging":
                    deploy = self.progress.get("candidate.deploy")
                    require(isinstance(deploy, dict), "Missing deployment")
                    bound[name] = checked("staging", deploy.get("evidence"))
                else:
                    bound[name] = self.pins[name]
        return bound

    def validate_attempt(self, item, key, states):
        require(isinstance(item, dict) and set(item) == {"operator", "utc", "mode", "step", "state", "inputs"}
                and item["step"] == key and item["state"] in states
                and self.steps[key]["mode"] == ("external" if item["state"] == "approved" else "automated")
                and item["inputs"] == self.binding(key), "Invalid intent or approval")
        validate_actor(item)

    def act(self, action, key):
        step = self.describe(key)
        if action == "recover":
            require(self.attempt.get("step") == key, "No matching pending action")
            print(step["recovery"])
            if step["mode"] == "external":
                print("If the external action succeeded, record it with done instead.")
            require(input("Checked that no action is still running or took effect? [y/N] ").lower() == "y",
                    "Cancelled")
            return self.store.save({self.attempt_path: {}}, f"reconciles {self.rc} {key}")
        run = action == "run"
        require(step["mode"] == ("automated" if run else "external") and step["state"] == "ready"
                and not self.attempt and not self.stale(key), "Action unavailable. See release next.")
        intent = dict(actor(), step=key, state="running" if run else "approved", inputs=self.binding(key))
        print(f"\n{key} · {self.store.version} {self.rc}")
        if run:
            print("  " + " ".join(checks.command(step["operation"], self.pins)))
            for name in ("core", "viewer", "antora", "image"):
                if name in intent["inputs"]:
                    value = self.pins[name].split("sha256:")[-1]
                    print(f"  {name.capitalize():<10} {value[:12]}")
            print(f"  Full inputs    ./build.sh release explain {key} --yaml\n")
        else:
            print(step["instructions"], json.dumps(intent["inputs"]), step["approval"], sep="\n")
        prompt = f"Run check {key}" if run else "Approve this manual external action"
        require(input(prompt + "? [y/N] ").lower() == "y", "Cancelled")
        self.store.save({self.attempt_path: intent}, f"{'starts' if run else 'approves'} {self.rc} {key}")
        if not run:
            return
        fresh = Records()
        require(fresh.branch == self.store.branch and git("rev-parse", fresh.head + "^") == self.store.head
                and fresh.read(self.attempt_path) == intent, "Workspace changed. Inspect release status.")
        started = time.monotonic()
        try:
            result = checks.execute(step["operation"], self.pins, fresh.head)
        except (ValueError, OSError) as exc:
            fresh.save({self.attempt_path: dict(intent, state="failed")}, f"fails {self.rc} {key}")
            raise ValueError(f"{key} failed. {exc}\nCheck the result, then run ./build.sh release recover {key}") from exc
        record = dict(actor(), mode="automated", operation=step["operation"], outcome="done",
                      head=fresh.head, inputs=intent["inputs"], result=result)
        fresh.save({self.attempt_path: {}, f"{self.rc}/progress.yaml": self.progress | {key: record}},
                   f"verifies {self.rc} {key}")

        minutes, seconds = divmod(int(time.monotonic() - started), 60)
        print(f"\nPassed  {key}  ({minutes}m {seconds:02}s)")
        print("See the next step with ./build.sh release next")

    def stale(self, key):
        return self.vote != "failed" and bool(self.depends[key].intersection(self.drift))

    def refresh(self):
        require(not self.frozen, "Frozen candidate. Restore original pins or finish failed vote cleanup and use candidate next.")
        require(self.drift and not self.attempt, "Requires changed inputs and no unresolved action")
        if "candidate.deploy" in self.progress:
            require(input("Reconciled and discarded the old staging repository? [y/N] ").lower() == "y",
                    "Cancelled")
        print("Invalidate:", ", ".join(k for k in self.progress if self.stale(k)))
        if "antora" in self.drift and "candidate.sources" in self.entries and "core" not in self.drift:
            # Retain the core and viewer inspection only after checking the replacement UI object.
            checks.inspect_commit("repos/causeway-antora", inputs(self.store.head)["antora"])
        updates = candidate(self.store, self.context, refresh=True)
        updates[f"{self.rc}/progress.yaml"] = {k: v for k, v in self.progress.items() if not self.stale(k)}
        self.store.save(updates, f"refreshes {self.rc} inputs")

    def software_blocked(self, key):
        return (self.needs_doctor and key != SOFTWARE and self.vote != "failed"
                and (SOFTWARE not in self.entries or self.stale(SOFTWARE)))

    def describe(self, key):
        require(key in self.steps, "Unknown step. See release status.")
        step = self.steps[key]
        blockers = [dep for dep in step["requires"] if dep not in self.entries]
        if self.needs_doctor and SOFTWARE in blockers and key in self.entries:
            blockers.remove(SOFTWARE)  # Retained evidence after a refresh.
        if key not in self.entries and self.software_blocked(key) and SOFTWARE not in blockers:
            blockers.append(SOFTWARE)
        if step["path"] not in ("always", self.vote):
            state = "excluded" if self.vote else "awaiting-vote"
        elif self.attempt.get("step") == key:
            state = self.attempt["state"]
        elif self.stale(key):
            state = "stale" if key in self.entries else "blocked"
            blockers += sorted(self.depends[key].intersection(self.drift))
        elif key in self.entries:
            state = "skipped" if self.entries[key]["outcome"] == "skipped" else "complete"
        else:
            state = "blocked" if blockers else "ready"
        info = dict(step, state=state, blockers=blockers, record=self.entries.get(key))
        for name in ("instructions", "approval", "recovery"):
            info[name] = step[name].format_map(self.values)
        info["guide"] = (f"https://github.com/apache/causeway/blob/{self.pins['core']}/"
                         f"{GUIDE}/{step['guide']}.adoc")
        return info

    def show_next(self, step):
        print(f"Release {self.store.version} {self.rc} · {self.context['jira']} · {self.context['manager']}")
        if self.drift and self.vote != "failed":
            print("\nChanged inputs:", ", ".join(self.drift))
            if self.frozen:
                print("Frozen candidate. Restore the original pins or finish failed vote cleanup.")
            elif not self.attempt:
                print("Review the changes before refreshing the candidate.")
                print("  ./build.sh release candidate refresh")
            if not self.attempt:
                return
        if not step:
            if self.vote == "failed":
                print("\nStart the next candidate\n  ./build.sh release candidate next")
            else:
                print("\nRelease complete")
            return

        key = step["id"]
        mode = step["mode"]
        required = "Optional" if step["optional"] else "Required"
        scope = "Once per release" if step["scope"] == "release" else "Per candidate"
        print(f"\nNext step\n  {key}")
        print(f"  {required} · {mode.capitalize()} · {scope}")
        if self.attempt:
            print(f"\nPending action ({step['state']})")
            print("  Check whether the action is still running or has already taken effect.")
            print("  Only if nothing is running and nothing took effect, clear the attempt with")
            print(f"  ./build.sh release recover {key}")
            if step["state"] == "approved":
                print("\nApproved action")
                print(f"  {step['instructions']}")
                if self.stale(key):
                    print("  Restore the original inputs before recording the result.")
                print(f"  If completed, record the result with ./build.sh release done {key}")
        else:
            print(f"\nWhat to do\n  {step['instructions']}")
        print("\nCommitters' Guide")
        for section in step["sections"]:
            print(f"  {section}")
        print(f"  {step['guide']}")
        if not self.attempt:
            label, command = {
                "manual": ("When complete", "done"),
                "automated": ("Run the check", "run"),
                "external": ("Approve before performing this action", "approve"),
            }[mode]
            print(f"\n{label}\n  ./build.sh release {command} {key}")
        if step["state"] == "ready" and step.get("skippable"):
            print(f"\nTo skip with a reason\n  ./build.sh release skip {key}")
        print(f"\nFor more information\n  ./build.sh release explain {key}")

    def next_step(self, rows):
        if self.attempt:
            return self.describe(self.attempt["step"])
        return next((step for step in rows if step["state"] == "ready"), None)

    def implicit_step(self, command):
        step = self.next_step(self.describe(key) for key in self.steps)
        if self.attempt and command == "explain":
            return step["id"]
        if self.attempt and self.attempt["state"] != "approved":
            raise ValueError(f"{step['id']} needs recovery. See ./build.sh release next.")
        if self.drift and self.vote != "failed":
            raise ValueError("Candidate inputs changed. See ./build.sh release next.")
        if not step:
            raise ValueError("Use ./build.sh release candidate next." if self.vote == "failed"
                             else "Release complete.")
        key = step["id"]
        if command in ("explain", "skip"):
            return key
        if step["state"] == "approved":
            action = "done"
        else:
            action = {"manual": "done", "automated": "run", "external": "approve"}[step["mode"]]
        require(command == action, f"Next step is {key}. Use ./build.sh release {action} {key}.")
        return key

    def view(self, args):
        rows = [self.describe(k) for k in self.steps]
        ready = self.next_step(rows)
        notice = ""
        if self.drift and self.vote != "failed":
            notice = ("Frozen candidate. Restore original pins or use candidate next after failed vote cleanup."
                      if self.frozen else "Review changed inputs and use release candidate refresh.")
        if self.attempt:
            notice = f"Check existing effects before retry. Use release recover {ready['id']} if none."
            if ready["state"] == "approved":
                notice += f" If applied, use release done {ready['id']}."
        if args.command == "next" and not args.json:
            return self.show_next(ready)
        if args.command == "explain":
            rows = [self.describe(args.step)]
        elif args.command == "next":
            rows = [ready] if ready else []
        summary = ready["id"] if ready else (
            "Use release candidate next" if self.vote == "failed" else "Release complete")
        if notice:
            summary = notice
        if args.json or (args.command == "explain" and args.yaml):
            report = dict(schema=1, context=self.context, inputs=self.pins, next=summary, steps=rows,
                          changed=self.drift, frozen=self.frozen, attempt=self.attempt)
            if args.json:
                print(json.dumps(report, sort_keys=True))
            else:
                print(yaml.safe_dump(report, sort_keys=False, allow_unicode=True), end="")
            return
        if args.command == "status":
            return show_status(self.context, rows, self.drift, summary, args.no_pager)
        self.show_explanation(rows[0], notice)

    def show_explanation(self, step, notice):
        key, state, mode = step["id"], step["state"], step["mode"]
        width = min(88, shutil.get_terminal_size().columns - 1)

        def section(title, message):
            print(f"\n{title}")
            print(fill(message, width=max(32, width), initial_indent="  ", subsequent_indent="  ",
                       break_long_words=False, break_on_hyphens=False))

        scope = "Once per release" if step["scope"] == "release" else "Per candidate"
        print(f"{key} · {state.replace('-', ' ').capitalize()}")
        print(f"{self.store.version} {self.rc} · {self.context['jira']} · {mode.capitalize()} · {scope}")
        section("Instructions", step["instructions"])
        if step["requires"] and state == "ready":
            section("Prerequisites met", ", ".join(step["requires"]))
        if step["record"]:
            record = step["record"]
            section("Recorded", f"{record['outcome'].capitalize()} by {record['operator']} on {record['utc'][:10]}")
            for field in ("reason", "evidence", "result"):
                if field in record:
                    section(field.capitalize(), record[field])
        elif state in ("ready", "approved"):
            evidence = {"commit": "Full Git commit ID", "thread": "Public lists.apache.org thread URL",
                        "staging": "Numeric Nexus staging ID", "issue": "Jira number or CAUSEWAY key",
                        "vote": "Vote outcome and public thread URL", "confirm": "Your confirmation"}
            if mode != "automated":
                section("What to record", evidence[step["evidence"]])
        if state == "blocked":
            section("Waiting for", ", ".join(step["blockers"]))
        elif state in ("awaiting-vote", "excluded"):
            section("Applies when", f"The vote has {step['path']}.")
        if notice:
            section("Before proceeding", notice)
            if self.attempt.get("step") == key:
                section("Recovery", step["recovery"])
            print("  ./build.sh release next")
        elif state == "ready":
            label, command = {"manual": ("When complete", "done"), "automated": ("Run the check", "run"),
                              "external": ("Approve before acting", "approve")}[mode]
            print(f"\n{label}\n  ./build.sh release {command} {key}")
            if step.get("skippable"):
                print(f"\nTo skip with a reason\n  ./build.sh release skip {key}")
        section("Committers' Guide", " · ".join(step["sections"]))
        print(f"  {step['guide']}")
        print(f"\nFull record and pins\n  ./build.sh release explain {key} --yaml")

    def record_step(self, key, *, skip):
        step = self.describe(key)
        if skip:
            require_skippable(step)
            require(not self.attempt, "Resolve the pending action first. See ./build.sh release next.")
        external = step["mode"] == "external"
        require(skip or step["mode"] != "automated", "Use release run for automated checks")
        require(not self.stale(key) and not self.software_blocked(key), "Restore inputs or see release next.")
        require(step["state"] == ("approved" if external else "ready"), f"{key} is {step['state']}. See release next.")
        print(key, step["instructions"], sep="\n")
        if not skip:
            print(step["approval"])
        record = dict(actor(), outcome="done")
        if self.modern:
            record["inputs"] = self.binding(key)
        if external:
            record["approval"] = self.attempt
        kind = step["evidence"]
        if skip or ("skippable" not in step and step["optional"] and input("Skip optional review? [y/N] ").lower() == "y"):
            record.update(outcome="skipped", reason=ask_reason())
        elif kind == "vote":
            record.update(outcome=ask("vote", "Vote outcome (passed or failed)"),
                          evidence=ask("thread", "Public vote thread URL at lists.apache.org/thread/..."))
        elif kind != "confirm":
            record["evidence"] = ask(kind, {"commit": "Full commit ID", "thread": "Public lists.apache.org/thread/... URL",
                                            "staging": "Numeric staging ID", "issue": "Jira issue (number or CAUSEWAY key)"}[kind])
        skipped = record["outcome"] == "skipped"
        print(f"Reason: {record['reason']}" if skipped else json.dumps(record))
        confirm(f"Skip {key}" if skipped else f"Save the result for {key}", self.store.branch)
        shared = step["scope"] == "release"
        path = "preparation.yaml" if shared else f"{self.rc}/progress.yaml"
        entries = self.shared if shared else self.progress
        updates = {path: entries | {key: record}}
        if external:
            updates[self.attempt_path] = {}
        verb = "skips" if skipped else "records"
        self.store.save(updates, f"{verb} {self.rc} {key}")

    def try_check(self, key):
        step = self.describe(key)
        require(step["mode"] == "automated", "Only automated checks can be tried.")
        require(not self.attempt, "Resolve the pending action first. See ./build.sh release next.")
        require(not self.drift, "Candidate inputs changed. See ./build.sh release next.")
        if key != SOFTWARE:
            require(self.describe(SOFTWARE)["state"] == "complete", "Run preparation.software first.")
        print(f"Trial  {key} · {self.store.version} {self.rc} · No progress will be recorded.")
        print("  " + " ".join(checks.command(step["operation"], self.pins)), flush=True)
        started = time.monotonic()
        try:
            checks.execute(step["operation"], self.pins, self.store.head, standalone=True)
        except (ValueError, OSError) as exc:
            raise ValueError(f"Trial failed for {key}. {exc}") from exc
        minutes, seconds = divmod(int(time.monotonic() - started), 60)
        print(f"Trial passed  {key}  ({minutes}m {seconds:02}s) · Checklist unchanged.")

    def preview(self, build):
        step = self.describe("candidate.website")
        require(step["operation"] == "website", "This procedure uses manual website preparation.")
        if build:
            return self.try_check("candidate.website")
        require(not self.drift, "Candidate inputs changed. See ./build.sh release next.")
        require(step["state"] == "complete", "Run candidate.website or use release preview --build.")
        tools.serve(self.pins, tools.output_directory("website", step["record"]["head"]))

    def rollover(self):
        require(self.vote == "failed" and all(self.describe(k)["state"] in ("complete", "skipped", "excluded")
                                             for k in self.steps), "Requires failed vote and completed cleanup")
        rc = checked("rc", f"RC{int(self.rc[2:]) + 1}")
        self.store.save(candidate(self.store, dict(self.context, rc=rc)), f"starts {self.store.version} {rc}")


def release_parser():
    parser = argparse.ArgumentParser(
        prog="./build.sh release",
        description="Track a Causeway release on a release/<version> branch.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  ./build.sh release next
  ./build.sh release explain
  ./build.sh release run
  ./build.sh release done

Use ./build.sh release COMMAND --help for details.
Progress is committed locally. Push explicitly to hand over.""")
    commands = parser.add_subparsers(title="commands", metavar="COMMAND", dest="command", required=True)

    def command(name, summary, details=None):
        return commands.add_parser(name, help=summary, description=details or summary)

    guide = command("check-guide", "Compare checklist references with pinned guide headings.")
    guide.add_argument("--core-dir", default=CORE, metavar="PATH",
                       help="Core repository containing the pinned commit (default: %(default)s)")
    command("start", "Start a release and record the first candidate.",
            "Press Enter to accept the major version snapshot (e.g. 4.0.0-SNAPSHOT for any 4.x release) and RC1, or type replacements. "
            "Enter the Jira number or full CAUSEWAY key and your Apache ID. Review the pins before confirming.")
    status = command("status", "Show all steps, recorded evidence and changed inputs.")
    status.add_argument("--no-pager", action="store_true", help="Print directly even when the table fills the terminal")
    next_step = command("next", "Show what to do next or how to resume.")
    explain = command("explain", "Show instructions, prerequisites and evidence for a step.")
    preview = command("preview", "Serve the generated candidate site on localhost until interrupted.")
    preview.add_argument("--build", action="store_true",
                         help="Generate a fresh preview without advancing the checklist, even before licence clearance")
    run = command("run", "Run a software, source, licence, site or build check after confirmation.",
                  "Choose preparation.software, candidate.sources, candidate.licences, candidate.website, candidate.verify-core or candidate.verify-viewer "
                  "when ready. Initialise sources first. Builds require Docker and network access.")
    trial = command("try", "Try an automated check out of order without recording progress.",
                    "Run a named check immediately using the candidate pins. Complete preparation.software "
                    "first for downstream checks. Resolve pending attempts first. No release records change.")
    trial.add_argument("step", metavar="STEP", help="For example candidate.licences, candidate.website "
                       "(serves until Ctrl-C), candidate.verify-core or candidate.verify-viewer")
    approve = command("approve", "Approve a manual external action without performing it.",
                      "Review and approve one action, such as candidate.deploy. Perform it "
                      "separately, then use done to record the result.")
    done = command("done", "Record a manual result and any required evidence.",
                   "Confirm work already completed, such as preparation.signing. "
                   "External steps require prior approval. Use run for automated checks.")
    skip = command("skip", "Skip a ready step when the procedure permits it.",
                   "Enter a free-text reason and confirm the step. The reason is committed to Git. Omit secrets. "
                   "Only manual or automated steps marked skippable in the pinned procedure can be skipped.")
    recover = command("recover", "Reconcile a failed or interrupted step before retrying.",
                      "Inspect the log and external state first. If an approved action succeeded, "
                      "use done. Clear the pending attempt only if nothing took effect and no "
                      "process is running. Recovery does not retry the action.")
    candidate = command("candidate", "Refresh candidate pins or start the next candidate.")
    candidate.add_argument("action", choices=["refresh", "next"],
                           help="refresh updates pins before tagging and invalidates affected work. "
                                "next starts a new candidate after a failed vote and cleanup.")
    for sub in (explain, run, done, skip):
        sub.add_argument("step", nargs="?", metavar="STEP",
                         help="Defaults to the current step shown by release next.")
    for sub in (approve, recover):
        sub.add_argument("step", metavar="STEP", help="Step ID from release next or release status")
    formats = explain.add_mutually_exclusive_group()
    formats.add_argument("--yaml", action="store_true", help="Show full step details, pins and evidence as YAML")
    for sub in (status, next_step, formats):
        sub.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    return parser


def main():
    args = release_parser().parse_args()
    if args.command == "check-guide":
        return check_coverage(args.core_dir)
    store = Records()
    if args.command == "start":
        return start(store)
    require(store.files, f"No release has been started on {store.branch}. Run ./build.sh release start first.")
    release = Release(store)
    if args.command in ("explain", "run", "done", "skip") and args.step is None:
        args.step = release.implicit_step(args.command)
    if args.command in ("run", "approve", "recover"):
        return release.act(args.command, args.step)
    if args.command in ("done", "skip"):
        return release.record_step(args.step, skip=args.command == "skip")
    if args.command == "try":
        return release.try_check(args.step)
    if args.command == "preview":
        return release.preview(args.build)
    if args.command == "candidate":
        return release.refresh() if args.action == "refresh" else release.rollover()
    release.view(args)

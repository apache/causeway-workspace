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

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/release"))
from procedure import CHAPTERS, coverage, procedure
from records import Records

TEXT = (ROOT / "procedures/release/procedure.yaml").read_text()
STEPS = procedure(TEXT)
BRANCH = "release/4.0.0-M3"
START = "4.0.0-SNAPSHOT\nRC1\nCAUSEWAY-4123\ndanhaywood\ny\n"
THREAD = "https://lists.apache.org/thread/example"
CORE = "repos/causeway"


class ProcedureTest(unittest.TestCase):
    def test_schema(self):
        for bad in ["schema: [", TEXT + "\nschema: 1", "!!python/object:Foo {}"]:
            with self.assertRaises(ValueError):
                procedure(bad)
        for edit in [dict(requires=["missing"]), dict(requires=["preparation.maven"]),
                     dict(id="preparation.maven"), dict(operation="sh -c bad"), dict(command="exit"),
                     dict(instructions="{unknown}")]:
            data = yaml.safe_load(TEXT)
            data["steps"][0].update(edit)
            with self.assertRaises(ValueError):
                procedure(yaml.safe_dump(data))

    def test_mapping(self):
        pages = {chapter: "\n".join("== " + title for s in STEPS.values()
                                    if s["guide"] == chapter for title in s["sections"])
                 for chapter in CHAPTERS}
        coverage(STEPS, pages.get)
        pages[CHAPTERS[0]] = "== Newly added"
        with self.assertRaisesRegex(ValueError, "(?s)unmapped.*obsolete"):
            coverage(STEPS, pages.get)


class Rehearsal(unittest.TestCase):
    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.repo, text=True,
                                       stderr=subprocess.PIPE).strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        # Disposable clones have no .build directory. Use the test interpreter
        # for their launchers even when the caller has not activated the venv.
        env = patch.dict(os.environ, HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1",
                         PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
                         GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull)
        env.start()
        self.addCleanup(env.stop)
        self.repo = self.home / "release rehearsal"
        self.repo.mkdir()
        for item in ["build.sh", "build-image.lock", ".gitignore"]:
            shutil.copy2(ROOT / item, self.repo)
        for item in ["scripts", "procedures"]:
            shutil.copytree(ROOT / item, self.repo / item)
        self.git("init", "-q", "-b", BRANCH)
        self.identity("Dan")
        self.git("add", ".")
        core = self.repo / CORE
        core.mkdir(parents=True)
        self.git("init", "-q", cwd=core)
        self.identity("Core", core)
        self.git("update-index", "--add", "--cacheinfo", f"160000,{'a'*40},viewers/webcomponents", cwd=core)
        self.git("commit", "-qm", "viewer", cwd=core)
        for name in [CORE, "repos/causeway-antora"]:
            self.git("update-index", "--add", "--cacheinfo",
                     f"160000,{self.git('rev-parse', 'HEAD', cwd=core)},{name}")
        self.git("commit", "-qm", "fixture")

    def identity(self, who, cwd=None):
        self.git("config", "user.name", who, cwd=cwd)
        self.git("config", "user.email", "example@example.invalid", cwd=cwd)

    def cli(self, command, answers="", ok=True):
        result = subprocess.run(["./build.sh", "release", *command.split()], cwd=self.repo,
                                input=answers, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, command + result.stderr + result.stdout[:200])
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def status(self):
        return json.loads(self.cli("status --json"))

    def complete(self, step, outcome="failed"):
        answers = {"thread": THREAD, "vote": outcome + "\n" + THREAD,
                   "confirm": "", "commit": "c"*40, "issue": "CAUSEWAY-4124",
                   "staging": "1033"}
        evidence = answers[step["evidence"]]
        if step["optional"]:
            evidence = "y\nnot-applicable"
        self.cli("done " + step["id"], (evidence + "\n" if evidence else "") + "y\n")

    def test_handover_and_retry(self):
        self.cli("start", START)
        original = self.repo
        remote = self.home / "origin.git"
        self.git("init", "-q", "--bare", str(remote))
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "origin", BRANCH)
        clone = self.home / "second"
        self.git("clone", "-qb", BRANCH, str(remote), str(clone))
        before = self.status()
        self.repo = clone
        self.identity("Second")
        self.assertFalse((clone / CORE / ".git").exists())
        self.assertEqual(before, self.status())
        self.assertIn("preparation.software", self.cli("next"))
        self.assertIn("release-4.0.0-M3-RC1", self.cli("explain candidate.branch --json"))
        self.cli("explain unknown", ok=False)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "HEAD", cwd=original))
        self.complete(before["steps"][0])
        self.assertEqual(self.status()["steps"][0]["record"]["operator"], "Second")
        self.assertEqual(self.git("rev-parse", "origin/" + BRANCH), self.git("rev-parse", "HEAD", cwd=original))
        self.git("push", "origin", BRANCH)
        self.repo = original
        self.git("pull", "--ff-only", "origin", BRANCH)
        self.git("tag", "frozen-RC1")
        tag = self.git("rev-parse", "frozen-RC1")
        for step in before["steps"][1:]:
            if step["path"] != "passed":
                if step["id"] == "cleanup.result":
                    self.cli("candidate next", ok=False)
                    self.cli("done publish.result", ok=False)
                self.complete(step)
        self.assertIn("candidate next", self.cli("next"))
        old = self.git("rev-parse", "HEAD:releases/4.0.0-M3/RC1")
        self.cli("candidate next", "y\n")
        self.assertEqual(old, self.git("rev-parse", "HEAD:releases/4.0.0-M3/RC1"))
        self.assertEqual(tag, self.git("rev-parse", "frozen-RC1"))
        new = self.status()
        self.assertEqual(new["context"]["rc"], "RC2")
        for step in new["steps"]:
            self.assertEqual(step["record"] is None, step["scope"] == "candidate")
            if step["scope"] == "candidate" and step["path"] != "failed":
                self.complete(step, "passed")
        self.assertIn("Release complete", self.cli("next"))
        self.cli("candidate next", ok=False)
        self.cli("done cleanup.result", ok=False)

    def test_protected_state(self):
        self.cli("start", START.replace("RC1", "../"), False)
        self.cli("start", START[:-2] + "n\n", False)
        self.assertFalse((self.repo / "releases").exists())
        self.cli("start", START)
        self.cli("start", START, False)
        self.cli("done preparation.consensus", ok=False)
        (self.repo / "draft").write_text("staged")
        self.git("add", "draft")
        (self.repo / "draft").write_text("unstaged")
        for step in list(STEPS.values())[:4]:
            self.complete(step)
        self.assertEqual(self.git("show", ":draft"), "staged")
        self.assertEqual((self.repo / "draft").read_text(), "unstaged")
        self.assertEqual(self.git("diff", "--name-only", "HEAD~4", "HEAD"), "releases/4.0.0-M3/preparation.yaml")
        self.cli("done preparation.software", ok=False)
        error = self.cli("done preparation.consensus", THREAD + "?token=secret\ny\n", False)
        self.assertNotIn("secret", error)
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        head = self.git("rev-parse", "HEAD")
        self.assertIn("retry", self.cli("done preparation.consensus", THREAD + "\ny\n", False))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertEqual(self.status()["next"], "preparation.consensus")
        hook.unlink()
        self.cli("done preparation.consensus", THREAD + "\ny\n", False)
        self.git("restore", "--staged", "--worktree", "releases")
        self.complete(STEPS["preparation.consensus"])
        self.git("switch", "-qc", "main")
        self.cli("start", START, False)

    def test_explain_uses_candidate_after_pin_changes(self):
        self.cli("start", START)
        pins = self.status()["inputs"]
        self.git("update-index", "--cacheinfo", f"160000,{'b'*40},{CORE}")
        (self.repo / "build-image.lock").write_text("example/image@sha256:" + "b"*64)
        self.git("add", "build-image.lock")
        self.git("commit", "-qm", "move core pin and image")
        for key, flag in (("core", ""), ("viewer", "--viewer ")):
            info = json.loads(self.cli(f"explain candidate.verify-{key} --json"))
            instructions = info["steps"][0]["instructions"]
            self.assertEqual(pins["image"], info["inputs"]["image"])
            self.assertIn(pins["workspace"], instructions)
            self.assertIn(f"./build.sh verify {flag}--core {pins['core']}", instructions)

    def test_procedure_pin_and_invalid_record(self):
        self.cli("start", START)
        folder = self.repo / "releases/4.0.0-M3"
        (self.repo / "procedures/release/procedure.yaml").write_text("invalid")
        self.git("commit", "-qam", "later procedure")
        self.assertEqual(self.status()["next"], "preparation.software")
        (folder / "preparation.yaml").write_text("preparation.software: {mode: manual, token: secret}")
        self.git("commit", "-qam", "malformed history")
        self.assertNotIn("secret", self.cli("status --json", ok=False))

    def test_concurrent_and_unsafe_paths(self):
        previous = Path.cwd()
        try:
            os.chdir(self.repo)
            records = Records()
            self.git("commit", "--allow-empty", "-qm", "concurrent")
            with self.assertRaisesRegex(ValueError, "Workspace changed"):
                records.save({"release.yaml": {}}, "fixture")
        finally:
            os.chdir(previous)
        (self.repo / "releases").symlink_to(self.home)
        self.cli("start", START, False)
        self.assertFalse((self.home / "4.0.0-M3").exists())


if __name__ == "__main__":
    unittest.main()

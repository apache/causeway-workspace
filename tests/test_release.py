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
from procedure import CHAPTERS, GUIDE, coverage, procedure
from records import Records
import cli
import doctor

TEXT = (ROOT / "procedures/release/procedure.yaml").read_text()
STEPS = procedure(TEXT)
BRANCH = "release/4.0.0-M3"
START = "4.0.0-SNAPSHOT\nRC1\nCAUSEWAY-4123\ndanhaywood\ny\n"
THREAD = "https://lists.apache.org/thread/example"
CORE = "repos/causeway"


class EvidenceTest(unittest.TestCase):
    def check_pair(self, command, manifest, names, outputs):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / manifest).write_text(names)
            first, second = [directory / name for name in outputs]
            for file in (first, second):
                file.parent.mkdir(parents=True, exist_ok=True)
            first.write_text("complete")
            for value in (None, "", "complete"):
                if value is not None:
                    second.write_text(value)
                run = subprocess.run(["bash", "-c", 'source "$1"; ' + command,
                                      "check", ROOT / "scripts/release/evidence.sh"],
                                     cwd=temp, capture_output=True, text=True)
                self.assertEqual(run.returncode == 0, bool(value), run.stderr)
                if not value:
                    self.assertIn(str(outputs[1]), run.stderr)

    def test_partial_reports(self):
        for kind, files in (("rat", ("rat.xml", "rat.txt")),
                            ("licence", ("generated-resources/licenses.xml",) * 2)):
            self.check_pair("check_reports " + kind, "modules.txt", "pom.xml\nb/pom.xml\n",
                            ["target/" + files[0], "b/target/" + files[1]])

    def test_partial_sections(self):
        for suffix in ("adoc", "html"):
            self.check_pair("check_sections pages " + suffix, "sections.txt", "core\napplib\n",
                            ["pages/core." + suffix, "pages/applib." + suffix])


class ProcedureTest(unittest.TestCase):
    def test_release_help(self):
        def help_text(*args):
            return subprocess.check_output(["./build.sh", "release", *args, "--help"],
                                           cwd=ROOT, text=True, env=dict(os.environ, COLUMNS="80"))

        overview = help_text()
        self.assertIn("COMMAND", overview)
        self.assertIn("./build.sh release next", overview)
        for name, hint in {"check-guide": "--core-dir", "start": "RC1", "next": "--json",
                           "status": "--json", "explain": "STEP", "run": "candidate.verify-viewer", "try": "candidate.licences",
                           "approve": "candidate.deploy", "done": "preparation.signing",
                           "skip": "free-text", "recover": "retry", "candidate": "cleanup"}.items():
            with self.subTest(command=name):
                self.assertRegex(overview, rf"(?m)^ +{name} +[A-Z]")
                self.assertIn(hint, help_text(name))

    def test_status_pager(self):
        rows = [dict(step, state="ready", record=None) for step in STEPS.values()]
        context = dict(version="4.0.0-M3", rc="RC1", jira="CAUSEWAY-4123", manager="test")
        args = (context, rows, [], "preparation.software")
        with patch.dict(os.environ, TERM="xterm", COLUMNS="80", LINES="24"), \
                patch.object(cli.sys, "stdin") as stdin, patch.object(cli.sys, "stdout") as stdout, \
                patch.object(cli.subprocess, "run") as run:
            stdin.isatty.return_value = stdout.isatty.return_value = True
            run.return_value.returncode = 0
            cli.show_status(*args, False)
            self.assertEqual(run.call_args.args[0], ["less", "-F"])
            self.assertIn("47 steps", run.call_args.kwargs["input"])
            stdout.write.assert_not_called()
            run.reset_mock()
            cli.show_status(*args, True)
            with patch.dict(os.environ, LINES="100"):
                cli.show_status(*args, False)
            stdout.isatty.return_value = False
            cli.show_status(*args, False)
            run.assert_not_called()
            stdout.isatty.return_value = True
            run.side_effect = FileNotFoundError()
            cli.show_status(*args, False)
            self.assertEqual(stdout.write.call_count, 4)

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

    def test_legacy_optional_external_record(self):
        step = STEPS["publish.social"].copy()
        record = dict(operator="Dan", utc="2027-01-01T00:00:00+00:00", mode="manual",
                      outcome="skipped", reason="not-applicable")
        with self.assertRaises(ValueError):
            cli.validate_entry(step, record)
        del step["skippable"]
        cli.validate_entry(step, record)
        with self.assertRaises(ValueError):
            cli.require_skippable(step)

    def test_skip_metadata(self):
        for key, value in (("preparation.software", True), ("candidate.deploy", True),
                           ("vote.record-result", True), ("preparation.maven", "false")):
            data = yaml.safe_load(TEXT)
            next(s for s in data["steps"] if s["id"] == key)["skippable"] = value
            with self.assertRaisesRegex(ValueError, "invalid skip policy"):
                procedure(yaml.safe_dump(data))

    def test_branch_publication_requires_approval(self):
        branch = STEPS["candidate.branch"]
        self.assertIn("locally", branch["instructions"])
        self.assertIn("approval at candidate.push", branch["instructions"])
        self.assertEqual(STEPS["candidate.push"]["mode"], "external")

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
        viewer = core / "viewers/webcomponents"
        viewer.mkdir(parents=True)
        self.git("init", "-q", cwd=viewer)
        self.identity("Viewer", viewer)
        self.git("commit", "--allow-empty", "-qm", "fixture", cwd=viewer)
        sha = self.git("rev-parse", "HEAD", cwd=viewer)
        self.git("update-index", "--add", "--cacheinfo", f"160000,{sha},viewers/webcomponents", cwd=core)
        manifest = core / "scripts/ci/viewer-tests.list"
        manifest.parent.mkdir(parents=True)
        manifest.write_text("java demo\nnode browser\n")
        bundle = core / "build/ui-bundle.zip"
        bundle.parent.mkdir()
        bundle.write_text("fixture")
        self.git("add", "scripts", "build", cwd=core)
        self.git("commit", "-qm", "viewer", cwd=core)
        self.git("clone", "-q", str(core), "repos/causeway-antora")
        os.environ.update(GIT_CONFIG_COUNT="2", TMPDIR=tmp.name,
                          PATH=tmp.name + os.pathsep + os.environ["PATH"])
        for index, (repo, name) in enumerate([(core, "causeway"), (viewer, "causeway-viewer-webcomponents")]):
            os.environ[f"GIT_CONFIG_KEY_{index}"] = f"url.{repo.as_uri()}.insteadOf"
            os.environ[f"GIT_CONFIG_VALUE_{index}"] = f"https://github.com/apache/{name}.git"
        self.install_environment()
        self.report = dict(schema=1, platform="linux/amd64", ok=True,
                           tools={key: dict(ok=True, version="1.2.3", error=None) for key in doctor.TOOLS})
        os.environ["REPORT"] = json.dumps(self.report)
        docker = self.home / "docker"
        docker.write_text("""#!/bin/sh
case "$*" in
    info*) echo "${PLATFORM:-linux/amd64}" ;;
    "image inspect "*) [ "$RESULT" != missing ] ;;
    "run --rm --pull=never --network none "*" causeway-build v1 doctor")
        [ "$RESULT" != old ] || exit 2
        echo "$REPORT"
        [ "$RESULT" != nonzero ] ;;

    *--interface) echo 1 ;;
    *" check licences"|*" check website")
        cat >/dev/null
        for arg; do
            case "$arg" in
                type=bind,src=*,dst=/out) out=${arg#type=bind,src=}; out=${out%,dst=/out} ;;
            esac
        done
        case "$*" in
            *" check licences")
                printf 'rat.xml' > "$out/rat-files.txt"
                printf 'licenses.xml' > "$out/licence-files.txt"
                : > "$out/rat-errors.txt"
                [ "$RESULT" != headers ] || echo "Missing header" > "$out/rat-errors.txt"
                echo 'licenses to add to supplemental-models.xml:' > "$out/licences.txt"
                echo 'nothing to add' >> "$out/licences.txt"
                echo 'licenses to remove from supplemental-models.xml (are spurious):' >> "$out/licences.txt"
                [ "$RESULT" = missing-license ] || echo 'nothing to remove' >> "$out/licences.txt"
                echo 'Complete: licences' ;;
            *)
                mkdir -p "$out/site/docs/latest" "$out/site/refguide/latest/config/sections"
                echo about > "$out/site/docs/latest/about.html"
                [ "$RESULT" = no-pages ] || echo config > "$out/site/refguide/latest/config/sections/causeway.core.config.html"
                echo 'Complete: website' ;;
        esac
        [ "$RESULT" != fail ] ;;
    *" serve "*)
        case "$*" in
            *"127.0.0.1:5000:5000"*"dst=/site,readonly"*) echo 'Loopback preview' ;;
            *) exit 1 ;;
        esac ;;
    *)
        cat >/dev/null
        echo '[INFO] BUILD SUCCESS'
        if [ "$RESULT" != bootstrap ]; then
            for phase in dependency validate verify; do echo '[INFO] BUILD SUCCESS'; done
        fi
        case "$*" in
            *viewer)
                case "$RESULT" in
                    fail) exit 1 ;;
                    incomplete) echo 'Viewer tests confirmed for browser' ;;
                    wrong) echo 'Viewer wrong' ;;
                    *) echo 'Viewer tests confirmed for browser, demo' ;;
                esac ;;
        esac ;;
esac
""")
        docker.chmod(0o755)
        for name in [CORE, "repos/causeway-antora"]:
            self.git("update-index", "--add", "--cacheinfo",
                     f"160000,{self.git('rev-parse', 'HEAD', cwd=core)},{name}")
        self.git("commit", "-qm", "fixture")

    def install_environment(self):
        # Reuse installed dependencies without installing anything in a fixture.
        venv = self.repo / ".build/release-env"
        (venv / "bin").mkdir(parents=True)
        source = ROOT / ".build/release-env"
        shutil.copy(source / "pyvenv.cfg", venv)
        (venv / "bin/python").symlink_to((source / "bin/python").resolve())
        (venv / "lib").symlink_to(source / "lib")

    def diagnose(self, success):
        run = subprocess.run(["./build.sh", "doctor"], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if success else 1, run.stderr + run.stdout)
        self.assertNotIn("Traceback", run.stderr)
        self.assertNotIn("example@example.invalid", run.stdout)
        return run.stdout

    def test_status_table(self):
        self.through("preparation.software")
        head = self.git("rev-parse", "HEAD")
        with patch.dict(os.environ, COLUMNS="80", LINES="12"):
            text = self.cli("status")
            self.assertEqual(text, self.cli("status --no-pager"))
            self.assertEqual(self.status(), json.loads(self.cli("status --no-pager --json")))
            self.assertIn("47 steps · 1 complete · 1 ready · 24 blocked · 21 awaiting vote", text)
            self.assertRegex(text, r"preparation.software +complete +automated +linux/amd64")
            self.assertRegex(text, r"-> +preparation.signing +ready +manual")
            self.assertRegex(text, r"preparation.maven +blocked +manual +preparation.signing")
            self.assertNotIn("sha256:", text)
            self.assertNotIn("Recorded {", text)
            detail = self.cli("explain preparation.software")
            self.assertIn("Done by Dan", detail)
            self.assertIn("linux/amd64", detail)
            self.assertNotIn("sha256:", detail)
            self.assertNotIn("Recorded {", detail)
            blocked = self.cli("explain preparation.maven")
            self.assertIn("Waiting for", blocked)
            self.assertEqual(blocked.count("preparation.signing"), 1)
            self.assertNotIn("release done", blocked)
            self.assertTrue(all(len(line) < 80 for line in text.splitlines()))
            self.assertTrue(all(key in text for key in STEPS))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))

    def test_doctor(self):
        self.git("switch", "-qc", "main")
        image = self.git("show", "HEAD:build-image.lock")
        (self.repo / "build-image.lock").write_text("dirty")
        (self.repo / CORE / "draft").write_text("keep")
        before = self.git("status", "--porcelain")
        output = self.diagnose(True)
        for phrase in ("WARN", "Core", "Viewer", "Antora", image, "optional", "site preview"):
            self.assertIn(phrase, output)
        for result, hint in (("missing", "docker pull " + image), ("nonzero", "unsuccessfully"),
                             ("old", "v1 doctor")):
            with patch.dict(os.environ, RESULT=result):
                self.assertIn(hint, self.diagnose(False))
        with patch.dict(os.environ, PLATFORM="windows/amd64"):
            self.assertIn("SKIP", self.diagnose(False))
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertFalse((self.repo / "releases").exists())
        shutil.rmtree(self.repo / ".build")
        (self.repo / CORE / "viewers/webcomponents").rename(self.home / "absent")
        output = self.diagnose(False)
        for hint in ("./setup-release.sh", "init --no-publishing", "linux/amd64"):
            self.assertIn(hint, output)

    def test_doctor_invalid_lock(self):
        lock = self.repo / "build-image.lock"
        image = lock.read_text().strip()
        for value in (" " + image, image + " "):
            lock.write_text(value + "\n")
            self.git("commit", "-qam", "invalid digest")
            self.assertIn("Check build-image.lock", self.diagnose(False))
            self.assertIn("Invalid image digest", self.cli("start", START, False))

    def test_doctor_report(self):
        for bad in ("not json", "{}", '{"schema":1,"schema":1}',
                    json.dumps(dict(self.report, schema=True)), json.dumps(dict(self.report, ok=False)),
                    json.dumps(dict(self.report, platform="linux/arm64"))):
            with self.assertRaises(ValueError):
                doctor.validate(bad, "linux/amd64")
        for bad in (None, dict(ok=False, version="1.0", error="missing"),
                    dict(ok=True, version="secret", error=None)):
            self.report["tools"]["groovy"] = bad
            with patch.dict(os.environ, REPORT=json.dumps(self.report)):
                output = self.diagnose(False)
                self.assertIn("groovy", output)
                self.assertNotIn("secret", output)
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("docker", 1)):
            self.assertIsNone(doctor.read("docker", "info"))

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
        if step["mode"] == "automated":
            self.cli("run " + step["id"], "y\n")
            return
        if step["mode"] == "external":
            self.cli("approve " + step["id"], "y\n")
        answers = {"thread": THREAD, "vote": outcome + "\n" + THREAD,
                   "confirm": "", "commit": "c"*40, "issue": "4124",
                   "staging": "1033"}
        evidence = answers[step["evidence"]]
        if step["optional"] and step.get("skippable"):
            self.cli("skip " + step["id"], "not-applicable\ny\n")
            return
        if step["optional"] and "skippable" not in step:
            evidence = "y\nnot-applicable"
        self.cli("done " + step["id"], (evidence + "\n" if evidence else "") + "y\n")

    def through(self, last):
        self.cli("start", START)
        for key, step in STEPS.items():
            self.complete(step)
            if key == last:
                return
        self.fail(last)

    def test_guide_report(self):
        core = self.repo / CORE
        guide = core / GUIDE
        guide.mkdir(parents=True)
        for chapter in CHAPTERS:
            titles = [title for s in STEPS.values() if s["guide"] == chapter for title in s["sections"]]
            (guide / (chapter + ".adoc")).write_text("\n".join("== " + title for title in titles))
        self.git("add", GUIDE, cwd=core)
        self.git("commit", "-qm", "guide", cwd=core)
        self.git("add", CORE)
        self.git("commit", "-qm", "pin guide")
        head = self.git("rev-parse", "HEAD")
        output = self.cli("check-guide")
        self.assertIn(self.git("rev-parse", "HEAD", cwd=core), output)
        for chapter in CHAPTERS:
            steps = [s for s in STEPS.values() if s["guide"] == chapter]
            headings = {title for s in steps for title in s["sections"]}
            row = next(line for line in output.splitlines() if line.startswith(chapter + ".adoc"))
            self.assertEqual(row.split()[1:], [str(len(steps)), str(len(headings))])
        self.assertIn("No release steps were run", output)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertFalse((self.repo / "releases").exists())

    def test_checks_and_recovery(self):
        self.through("candidate.verify-core")
        key = "candidate.verify-viewer"
        self.assertIn("./build.sh release run " + key, self.cli("next"))
        self.cli("done " + key, "y\n", False)
        self.cli("run " + key, "n\n", False)
        self.assertFalse(self.status()["attempt"])
        for result in ("fail", "incomplete", "wrong", "bootstrap"):
            os.environ["RESULT"] = result
            self.assertIn("release recover " + key, self.cli("run " + key, "y\n", False))
            rows = {s["id"]: s for s in self.status()["steps"]}
            self.assertEqual(rows[key]["state"], "failed")
            self.assertEqual(rows["candidate.verify-core"]["state"], "complete")
            self.assertEqual(rows["candidate.deploy"]["state"], "blocked")
            self.cli("run " + key, "y\n", False)
            self.cli("recover " + key, "y\n")
        del os.environ["RESULT"]
        output = self.cli("run " + key, "y\n")
        self.assertIn("Full log", output)
        self.assertIn("Passed  candidate.verify-viewer", output)
        self.assertNotIn("[INFO] BUILD SUCCESS", output)
        self.assertNotIn("sha256:", output)
        # Restore the committed intent from before the result.
        self.git("restore", "--source=HEAD^", "--staged", "--worktree", "releases")
        self.git("commit", "-qm", "simulate interruption")
        self.assertIn("running", self.cli("next"))
        self.cli("run " + key, "y\n", False)
        self.cli("recover " + key, "y\n")
        self.complete(STEPS[key])
        self.cli("done vote.source", "y\n", False)
        self.cli("approve publish.result", "y\n", False)
        self.assertIn("./build.sh release approve candidate.deploy", self.cli("next"))
        self.assertIn("release approve candidate.deploy", self.cli("done", "y\n", False))
        self.assertIn("cannot be skipped", self.cli("skip", "unavailable\ny\n", False))
        self.cli("approve candidate.deploy", "n\n", False)
        self.cli("done candidate.deploy", "1033\ny\n", False)
        self.cli("approve candidate.deploy", "y\n")
        pending = self.cli("next")
        self.assertIn("./build.sh release recover candidate.deploy", pending)
        self.assertIn("./build.sh release done candidate.deploy", pending)
        self.assertNotIn("release approve", pending)
        self.cli("approve candidate.deploy", "y\n", False)
        self.assertIn("release done candidate.deploy", self.cli("run", "y\n", False))
        self.assertIn("candidate.deploy", self.cli("done", "1033\ny\n"))
        self.complete(STEPS["candidate.tag"])
        self.change_image()
        self.assertIn("Frozen", self.cli("candidate refresh", "y\n", False))

    def change_image(self):
        (self.repo / "build-image.lock").write_text("example/image@sha256:" + "b"*64)
        self.git("commit", "-qam", "move image")

    def old_procedure(self, schema):
        data = yaml.safe_load(TEXT)
        data["schema"] = schema
        for step in data["steps"]:
            if step["id"] in ("candidate.licences", "candidate.website"):
                step.update(mode="manual", operation="manual", skippable=True)
            if schema < 4:
                del step["skippable"]
        return data

    def legacy(self, schema):
        data = self.old_procedure(schema)
        steps = {s["id"]: s for s in data["steps"]}
        steps["preparation.software"].update(mode="manual", operation="manual", scope="release")
        steps["preparation.signing"]["requires"] = ["preparation.software"]
        steps["candidate.sources"]["requires"] = ["preparation.consensus"]
        if schema == 1:
            for step in data["steps"]:
                step.update(mode="manual", operation="manual")
        path = self.repo / "procedures/release/procedure.yaml"
        path.write_text(yaml.safe_dump(data))
        self.git("commit", "-qam", "prior procedure")
        self.cli("start", START)
        path.write_text(TEXT)
        self.git("commit", "-qam", "new procedure")
        self.cli("run preparation.software", "y\n", False)
        for step in data["steps"][:5]:
            self.complete(step)

    def test_manual_procedure(self):
        self.legacy(1)
        self.cli("run candidate.sources", "y\n", False)
        self.cli("done candidate.sources", "y\n")
        self.assertEqual(self.status()["next"], "candidate.licences")

    def test_schema_two(self):
        self.legacy(2)
        self.complete(STEPS["candidate.sources"])
        self.assertEqual(self.status()["next"], "candidate.licences")

    def test_changed_during_software_check(self):
        self.cli("start", START)
        docker = self.home / "docker"
        docker.write_text(docker.read_text().replace('echo "$REPORT"',
                          'git commit --allow-empty -qm concurrent\necho "$REPORT"'))
        self.cli("run preparation.software", "y\n", False)
        state = self.status()
        self.assertIsNone(state["steps"][0]["record"])
        self.assertEqual(state["attempt"]["state"], "running")
        self.assertIn("recover preparation.software", self.cli("next"))
        self.cli("done preparation.signing", "y\n", False)
        self.cli("recover preparation.software", "y\n")

    def test_before_start(self):
        head = self.git("rev-parse", "HEAD")
        for command in ("status", "next", "explain", "explain --json", "explain preparation.signing",
                        "run", "try candidate.sources", "done", "skip", "approve candidate.deploy", "recover preparation.software", "candidate next"):
            with self.subTest(command=command):
                self.assertIn("./build.sh release start", self.cli(command, ok=False))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertFalse((self.repo / "releases").exists())

    def test_pinned_skip_policy(self):
        path = self.repo / "procedures/release/procedure.yaml"
        path.write_text(TEXT.replace("skippable: true", "skippable: false", 1))
        self.git("commit", "-qam", "require signing")
        self.through("preparation.software")
        path.write_text(TEXT)
        self.git("commit", "-qam", "allow skipping signing in future releases")
        self.assertNotIn("release skip", self.cli("next"))
        self.assertIn("cannot be skipped", self.cli("skip", "unavailable\ny\n", False))

    def test_schema_three(self):
        data = self.old_procedure(3)
        path = self.repo / "procedures/release/procedure.yaml"
        path.write_text(yaml.safe_dump(data))
        self.git("commit", "-qam", "prior procedure")
        self.through("preparation.software")
        self.assertIn("cannot be skipped", self.cli("skip", "unavailable\ny\n", False))
        self.cli("done", "y\n")

    def test_skip_rejects_private_data_and_logs(self):
        self.through("preparation.software")
        samples = ("<password>fake-example</password>", "token=fake-example",
                   "-----BEGIN RSA PRIVATE KEY-----", "[INFO] fake-example")
        output = self.cli("skip", "\n".join(samples) + "\nRehearsal only\ny\n")
        self.assertEqual(output.count("non-empty reason"), len(samples))
        for sample in samples:
            self.assertNotIn(sample, output)
        self.assertEqual(self.status()["steps"][1]["record"]["reason"], "Rehearsal only")

    def test_skip(self):
        self.cli("start", START)
        reason = "Rehearsal: no signing key on Dan’s laptop #2"
        answers = reason + "\ny\n"
        self.assertIn("cannot be skipped", self.cli("skip", answers, False))
        self.cli("run", "y\n")
        head = self.git("rev-parse", "HEAD")
        self.assertIn("blocked", self.cli("skip preparation.docs", answers, False))
        self.assertIn("Cancelled", self.cli("skip", "  \nno\x1b[31m\nother\nn\n", False))
        self.assertIn("Cancelled", self.cli("skip", "unavailable\n\n", False))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertIn("Skip preparation.signing and commit locally", self.cli("skip", answers))
        status = self.status()
        row = status["steps"][1]
        self.assertEqual(row["state"], "skipped")
        self.assertEqual(row["record"]["reason"], reason)
        self.assertEqual(status["next"], "preparation.maven")
        self.assertIn("1 skipped", self.cli("status"))
        self.cli("skip preparation.signing", answers, False)
        retry = self.cli("skip preparation.maven", "  \nno\x1b[31m\n" + answers)
        self.assertEqual(retry.count("non-empty reason"), 2)
        self.assertIn("Reason: " + reason, retry)
        self.assertIn(reason, self.cli("explain preparation.maven"))
        self.assertEqual(self.status()["next"], "preparation.docs")

    def test_implicit_step(self):
        self.cli("start", START)
        head = self.git("rev-parse", "HEAD")
        self.assertEqual(self.cli("explain"), self.cli("explain preparation.software"))
        self.assertIn("release run preparation.software", self.cli("done", "y\n", False))
        self.assertIn("Cancelled", self.cli("run", "\n", False))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        software = self.cli("run", "y\n")
        self.assertIn("Run check preparation.software? [y/N]", software)
        self.assertIn("image tools checked", software)
        self.assertNotIn("sha256:", software)
        head = self.git("rev-parse", "HEAD")
        self.assertEqual(self.cli("explain --json"), self.cli("explain preparation.signing --json"))
        self.assertIn("release done preparation.signing", self.cli("run", "y\n", False))
        self.assertIn("Cancelled", self.cli("done", "\n", False))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertIn(f"Save the result for preparation.signing and commit locally to {BRANCH}? [y/N]",
                      self.cli("done", "y\n"))
        self.assertEqual(self.status()["next"], "preparation.maven")
        for command in ("approve", "recover"):
            self.assertIn("STEP", self.cli(command, ok=False))

    def test_software_gate(self):
        self.cli("start", START)
        key = "preparation.software"
        command = "run " + key
        self.cli(command, "\n", False)
        self.assertFalse(self.status()["attempt"])
        self.diagnose(True)
        self.cli("done " + key, "y\n", False)
        self.cli("done preparation.signing", "y\n", False)
        with patch.dict(os.environ, RESULT="missing"):
            self.cli(command, "y\n", False)
        self.assertEqual(self.status()["attempt"]["state"], "failed")
        self.assertEqual(self.cli("explain"), self.cli("explain " + key))
        self.assertIn("recovery", self.cli("run", "y\n", False))
        self.cli(command, "y\n", False)
        self.cli("done preparation.signing", "y\n", False)
        recovery = self.cli("recover " + key, "y\n")
        self.assertNotIn("external action", recovery)
        self.complete(STEPS[key])
        status = self.status()
        self.assertEqual(status["next"], "preparation.signing")
        record = status["steps"][0]["record"]
        self.assertEqual(record["result"], "linux/amd64")
        self.assertEqual(record["operation"], "doctor")
        for pin in ("image", "core", "viewer", "antora"):
            self.assertEqual(record["inputs"][pin], status["inputs"][pin])
        self.change_image()
        self.assertEqual(self.status()["steps"][0]["state"], "stale")
        self.assertIn("inputs changed", self.cli("explain", ok=False))
        self.assertIn("inputs changed", self.cli("done", "y\n", False))
        self.cli("done preparation.signing", "y\n", False)
        self.cli("candidate refresh", "y\n")
        self.cli("done preparation.signing", "y\n", False)
        self.complete(STEPS[key])
        self.assertEqual(self.status()["next"], "preparation.signing")

    def test_pinned_schema_four(self):
        old = procedure(yaml.safe_dump(self.old_procedure(4)))
        for key in ("candidate.licences", "candidate.website"):
            self.assertEqual(old[key]["mode"], "manual")
            self.assertEqual(STEPS[key]["mode"], "automated")

    def test_try(self):
        self.cli("start", START)
        self.assertIn("preparation.software first", self.cli("try candidate.sources", ok=False))
        self.cli("try preparation.software")
        self.assertEqual(self.status()["next"], "preparation.software")
        self.cli("run", "y\n")
        head = self.git("rev-parse", "HEAD")
        before = self.status()
        for name in ("candidate.sources", "candidate.licences", "candidate.website",
                     "candidate.verify-core", "candidate.verify-viewer", "candidate.licences"):
            self.assertIn("Trial passed", self.cli("try " + name))
        for name in ("candidate.deploy", "preparation.signing", "unknown"):
            self.cli("try " + name, ok=False)
        for name, failure in (("candidate.licences", "headers"), ("candidate.verify-viewer", "incomplete")):
            with patch.dict(os.environ, RESULT=failure):
                error = self.cli("try " + name, ok=False)
                self.assertIn("Trial failed", error)
                self.assertNotIn("release recover", error)
        self.assertEqual(before, self.status())
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.change_image()
        self.assertIn("inputs changed", self.cli("try candidate.licences", ok=False))

    def test_automated_skip(self):
        self.through("candidate.pom")
        self.assertIn("release skip candidate.website", self.cli("next"))
        self.cli("done candidate.website", "y\n", False)
        with patch.dict(os.environ, RESULT="no-pages"):
            self.cli("run", "y\n", False)
        self.assertNotIn("release skip", self.cli("next"))
        self.cli("skip candidate.website", "reason\ny\n", False)
        self.cli("try candidate.licences", ok=False)
        self.cli("recover candidate.website", "y\n")
        self.cli("skip", "Already reviewed\nn\n", False)
        self.assertEqual(self.status()["next"], "candidate.website")
        self.cli("skip", "Already reviewed\ny\n")
        status = self.status()
        row = next(r for r in status["steps"] if r["id"] == "candidate.website")
        self.assertEqual(row["state"], "skipped")
        self.assertEqual(row["record"]["reason"], "Already reviewed")
        self.assertNotIn("result", row["record"])
        self.assertEqual(status["next"], "candidate.branch")
        self.cli("preview", ok=False)
        self.cli("try candidate.website")
        self.assertEqual(status, self.status())

    def test_pinned_schema_five(self):
        data = yaml.safe_load(TEXT)
        data["schema"] = 5
        with self.assertRaisesRegex(ValueError, "invalid skip policy"):
            procedure(yaml.safe_dump(data))
        website = next(s for s in data["steps"] if s["id"] == "candidate.website")
        website["skippable"] = False
        old = procedure(yaml.safe_dump(data))
        with self.assertRaises(ValueError):
            cli.require_skippable(old["candidate.website"])

    def test_reports_and_preview(self):
        self.through("candidate.sources")
        self.cli("skip candidate.licences", ok=False)
        self.cli("done candidate.licences", ok=False)
        before = self.git("rev-parse", "HEAD")
        self.assertIn("Loopback preview", self.cli("preview --build"))
        self.assertEqual(before, self.git("rev-parse", "HEAD"))
        self.cli("preview", ok=False)
        for failure in ("headers", "missing-license", "fail"):
            with patch.dict(os.environ, RESULT=failure):
                self.assertIn("recover candidate.licences", self.cli("run", "y\n", False))
            self.cli("recover candidate.licences", "y\n")
        output = self.cli("run", "y\n")
        self.assertIn("RAT findings", output)
        self.assertIn("0 to add, 0 to remove", output)
        self.cli("done", "y\n")
        with patch.dict(os.environ, RESULT="no-pages"):
            self.assertIn("Missing preview page", self.cli("run", "y\n", False))
        self.cli("recover candidate.website", "y\n")
        self.cli("run", "y\n")
        self.assertIn("Loopback preview", self.cli("preview"))
        self.assertEqual(self.status()["next"], "candidate.branch")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_antora_refresh(self):
        self.through("candidate.website")
        ui = "repos/causeway-antora"
        self.git("update-index", "--cacheinfo", f"160000,{'b'*40},{ui}")
        self.git("commit", "-qm", "missing UI")
        self.cli("candidate refresh", "y\n", False)
        self.assertEqual(self.status()["changed"], ["antora"])
        self.identity("UI", self.repo / ui)
        self.git("commit", "--allow-empty", "-qm", "new UI", cwd=self.repo / ui)
        self.git("add", ui)
        self.git("commit", "-qm", "select UI")
        self.cli("candidate refresh", "y\n")
        self.assertEqual(self.status()["next"], "preparation.software")
        self.complete(STEPS["preparation.software"])
        self.assertEqual(self.status()["next"], "candidate.website")

    def test_drift(self):
        self.through("candidate.verify-viewer")
        self.change_image()
        self.assertIn("stale", self.cli("status"))
        self.assertIn("./build.sh release candidate refresh", self.cli("next"))
        self.cli("approve candidate.deploy", "y\n", False)
        self.cli("candidate refresh", "y\n")
        self.assertEqual(self.status()["next"], "preparation.software")
        self.complete(STEPS["preparation.software"])
        self.assertEqual(self.status()["next"], "candidate.licences")
        for key in ("candidate.licences", "candidate.pom", "candidate.website", "candidate.branch",
                    "candidate.versions", "candidate.verify-core", "candidate.verify-viewer"):
            self.complete(STEPS[key])
        self.git("commit", "--allow-empty", "-qm", "move", cwd=self.repo / CORE)
        self.git("add", CORE)
        self.git("commit", "-qm", "move core")
        states = {s["id"]: s["state"] for s in self.status()["steps"]}
        self.assertEqual(states["preparation.consensus"], "complete")
        for key in ("candidate.verify-core", "candidate.verify-viewer"):
            self.assertEqual(states[key], "stale")
        self.cli("candidate refresh", "y\n")
        self.assertEqual(self.status()["next"], "preparation.software")
        self.complete(STEPS["preparation.software"])
        self.assertEqual(self.status()["next"], "candidate.sources")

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
        self.install_environment()
        shutil.copytree(original / "repos", clone / "repos", dirs_exist_ok=True)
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
                    self.change_image()
                    self.cli("candidate next", ok=False)
                    self.cli("done publish.result", ok=False)
                if step["id"] == "vote.record-result":
                    self.assertIn("cannot be skipped", self.cli("skip", "unavailable\ny\n", False))
                self.complete(step)
        self.assertIn("candidate next", self.cli("next"))
        self.assertIn("candidate next", self.cli("explain", ok=False))
        old = self.git("rev-parse", "HEAD:releases/4.0.0-M3/RC1")
        self.cli("candidate next", "y\n")
        self.assertEqual(old, self.git("rev-parse", "HEAD:releases/4.0.0-M3/RC1"))
        self.assertEqual(tag, self.git("rev-parse", "frozen-RC1"))
        new = self.status()
        self.assertEqual(new["context"]["rc"], "RC2")
        self.assertEqual(new["next"], "preparation.software")
        self.cli("run candidate.sources", "y\n", False)
        for step in new["steps"]:
            self.assertEqual(step["record"] is None, step["scope"] == "candidate")
            if step["scope"] == "candidate" and step["path"] != "failed":
                self.complete(step, "passed")
        self.assertIn("Release complete", self.cli("next"))
        self.assertIn("Release complete", self.cli("explain", ok=False))
        self.cli("explain preparation.software")
        self.assertIn("Release complete", self.cli("done", "y\n", False))
        self.cli("candidate next", ok=False)
        self.cli("done cleanup.result", ok=False)

    def test_invalid_issue_numbers(self):
        for issue in ("0", "04123", "OTHER-4123", "4123x"):
            with self.subTest(issue=issue):
                error = self.cli("start", START.replace("CAUSEWAY-4123", issue), False)
                self.assertIn("Invalid issue", error)

    def test_start_defaults(self):
        self.cli("start", "\n\n\n", False)
        self.cli("start", "\n\nCAUSEWAY-4123\n\n", False)
        self.cli("start", "\n\nCAUSEWAY-4123\ndanhaywood\n\n", False)
        self.assertFalse((self.repo / "releases").exists())
        output = self.cli("start", "\n\n4123\ndanhaywood\ny\n")
        self.assertIn("CAUSEWAY-4123", output)
        self.assertEqual(self.status()["context"]["jira"], "CAUSEWAY-4123")
        self.assertIn("Next snapshot [4.0.0-SNAPSHOT]", output)
        self.assertIn("Candidate [RC1]", output)
        self.assertIn(f"Save release records and commit locally to {BRANCH}? [y/N]", output)
        commit = self.git("rev-parse", "--short", "HEAD")
        self.assertIn(f"Created local Git commit {commit} on {BRANCH}. Nothing was pushed.", output)
        for name in ("release.yaml", "preparation.yaml", "RC1/candidate.yaml", "RC1/progress.yaml"):
            self.assertIn(f"releases/4.0.0-M3/{name}", output)
        self.assertIn("./build.sh release next", output)
        view = self.cli("next")
        self.assertIn("Release 4.0.0-M3 RC1 · CAUSEWAY-4123 · danhaywood", view)
        self.assertIn("Required · Automated · Per candidate", view)
        self.assertIn("Committers' Guide\n  Software", view)
        self.assertIn("./build.sh release run preparation.software", view)
        self.assertIn("./build.sh release explain preparation.software", view)
        self.assertNotIn("procedure", view)
        self.assertNotIn("operation:", view)
        self.assertIn("Run the check", self.cli("explain preparation.software"))
        raw = self.cli("explain --yaml")
        self.assertIn("operation: doctor", raw)
        self.assertEqual(yaml.safe_load(raw), json.loads(self.cli("explain --json")))
        self.cli("explain --yaml --json", ok=False)
        details = json.loads(self.cli("next --json"))
        self.assertIn(details["steps"][0]["guide"], view)
        self.assertIn("image", details["inputs"])
        ctx = self.status()["context"]
        self.assertEqual((ctx["snapshot"], ctx["rc"]), ("4.0.0-SNAPSHOT", "RC1"))
        self.complete(STEPS["preparation.software"])
        result = self.cli("done preparation.signing", "y\n")
        self.assertIn(f"Save the result for preparation.signing and commit locally to {BRANCH}? [y/N]", result)
        self.cli("done preparation.maven", "y\n")
        self.cli("done preparation.docs", "y\n")
        self.cli("done preparation.consensus", "\n", False)
        self.assertEqual(self.status()["next"], "preparation.consensus")

    def test_major_snapshot(self):
        self.git("switch", "-qc", "release/5.2.1-M2")
        self.cli("start", "\n\nCAUSEWAY-4123\ndanhaywood\ny\n")
        self.assertEqual(self.status()["context"]["snapshot"], "5.0.0-SNAPSHOT")

    def test_start_overrides(self):
        self.git("switch", "-qc", "release/4.2.9")
        output = self.cli("start", "4.3.0-SNAPSHOT\nRC2\nCAUSEWAY-4123\ndanhaywood\ny\n")
        self.assertIn("Next snapshot [4.0.0-SNAPSHOT]", output)
        ctx = self.status()["context"]
        self.assertEqual((ctx["snapshot"], ctx["rc"]), ("4.3.0-SNAPSHOT", "RC2"))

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
        self.assertEqual(self.git("diff", "--name-only", "HEAD~3", "HEAD"), "releases/4.0.0-M3/preparation.yaml")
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

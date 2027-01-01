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

"""Read-only prerequisites shared by the launcher and the release runner.

Use only the standard library so a missing release environment is diagnosable.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

TOOLS = frozenset("""
    java javac maven node npm git python groovy pandoc jq antora-cli antora-site-generator
    asciidoctor-kroki serve dos2unix curl unzip svn gpg
""".split())
PLATFORMS = {"linux/amd64": "linux/amd64", "linux/x86_64": "linux/amd64",
             "linux/arm64": "linux/arm64", "linux/aarch64": "linux/arm64"}
CORE = "repos/causeway"
VIEWER = "viewers/webcomponents"
UI = "repos/causeway-antora"
ENV = Path(".build/release-env")


def read(*args, timeout=15):
    """Return only successful output. Never print subprocess errors or credentials."""
    try:
        return subprocess.check_output(args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       timeout=timeout, text=True).rstrip("\n")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def unique(items):
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("Duplicate report fields")
    return result


def validate(raw, platform):
    try:
        report = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise ValueError("Invalid image report. Check that the image supports v1 doctor.") from None
    if (not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1
            or report.get("platform") != platform or not isinstance(report.get("tools"), dict)):
        raise ValueError("Unexpected report schema or platform. Check the image and Docker platform.")
    bad = []
    versions = {}
    for name in sorted(TOOLS):
        tool = report["tools"].get(name)
        if (not isinstance(tool, dict) or tool.get("ok") is not True or "error" not in tool
                or tool["error"] is not None or not isinstance(tool.get("version"), str)
                or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,3}", tool["version"])):
            bad.append(name)
        else:
            versions[name] = tool["version"]
    if bad:
        raise ValueError("Check missing or failed image tools: " + ", ".join(bad))
    if report.get("ok") is not True:
        raise ValueError("Image checks failed. Inspect the pinned image.")
    return versions


class Diagnostics:
    def __init__(self):
        self.failed = False

    def check(self, ok, label, fix):
        print("  OK  " + label if ok else "  FAIL  " + label + " — " + fix)
        if not ok:
            self.failed = True
        return ok

    def host(self):
        print("Host")
        self.check(read("bash", "-c", '((BASH_VERSINFO[0] > 3 || (BASH_VERSINFO[0] == 3 && BASH_VERSINFO[1] >= 2)))')
                   is not None, "Bash", "Install Bash 3.2 or later.")
        git = read("git", "--version") or ""
        version = re.match(r"git version (\d+)\.(\d+)", git)
        self.check(version and tuple(map(int, version.groups())) >= (2, 23), "Git", "Install Git 2.23 or later.")
        self.check(all((read("git", "config", field) or "").strip() for field in ("user.name", "user.email")),
                   "Git identity", "Configure user.name and user.email.")
        self.check(read("python3", "-I", "-B", "-c",
                        "import sys, venv; sys.exit(sys.version_info < (3, 10))") is not None,
                   "Python and venv", "Install Python 3.10+ with venv.")
        self.check(not ENV.parent.is_symlink() and not ENV.is_symlink()
                   and read(str(ENV / "bin/python"), "-I", "-B", "-c",
                            "import os, pip, sys, yaml; sys.exit(not (sys.version_info >= (3, 10) "
                            "and sys.prefix != sys.base_prefix and os.path.samefile(sys.prefix, '.build/release-env') "
                            "and yaml.__version__.startswith('6.')))") is not None,
                   "Release environment, pip and PyYAML", "Run ./setup-release.sh.")

    def checkout(self, label, parent, revision, relative):
        path = Path(parent, relative)
        entry = read("git", "-C", parent, "ls-tree", revision, "--", relative) or ""
        pin = re.fullmatch(r"160000 commit ([a-f0-9]{40})\t" + re.escape(relative), entry)
        safe = not any(p.is_symlink() for p in (path, *path.parents, path / ".git"))
        if not self.check(pin and safe and (path / ".git").exists()
                          and read("git", "-C", str(path), "rev-parse", "--show-toplevel") == str(path.absolute())
                          and read("git", "-C", str(path), "cat-file", "-e", pin[1] + "^{commit}") is not None,
                          label, "Check the pinned object and path with ./build.sh status, then ./build.sh init --no-publishing."):
            return None
        actual = read("git", "-C", str(path), "rev-parse", "HEAD")
        dirty = read("git", "-C", str(path), "status", "--porcelain", "--ignore-submodules=all")
        if actual != pin[1] or dirty != "":
            print(f"  WARN  {label} differs from {pin[1][:12]} or has local changes. Inspect git -C {path} status.")
        return pin[1]

    def image(self, digest, *, summary=False):
        print("Build image")
        platform = PLATFORMS.get(read("docker", "info", "--format", "{{.OSType}}/{{.Architecture}}"))
        self.check(platform, platform or "Docker", "Start Linux Docker on amd64 or arm64.")
        valid = digest and re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}", digest)
        self.check(valid,
                   "Committed image", "Check build-image.lock in HEAD.")
        if not platform or not valid:
            print("  SKIP  Image checks require Docker and a valid digest.")
            return None
        if not summary:
            print(" ", digest)
        if read("docker", "image", "inspect", "--format", "{{.Id}}", digest) is None:
            self.check(False, "Image unavailable", "Run docker pull " + digest)
            return None
        try:
            result = subprocess.run(["docker", "run", "--rm", "--pull=never", "--network", "none",
                                     digest, "causeway-build", "v1", "doctor"], timeout=120,
                                    stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdout=subprocess.PIPE)
        except (OSError, subprocess.TimeoutExpired):
            self.check(False, "Image diagnostics", "Check Docker availability and retry.")
            return None
        try:
            versions = validate(result.stdout, platform)
            if result.returncode:
                raise ValueError("Image exited unsuccessfully. Inspect the pinned image.")
        except ValueError as error:
            self.check(False, "Image diagnostics", str(error))
            return None
        if summary:
            print(f"  OK  {len(versions)} image tools checked. Run ./build.sh doctor for versions.")
        else:
            for name, version in versions.items():
                print(f"  OK  {name:23} {version}")
        return platform

    def run(self, expected=None):
        self.host()
        print("Pinned checkouts")
        head = read("git", "rev-parse", "--verify", "HEAD")
        if not head:
            self.check(False, "Workspace", "Check Git and workspace history. Skipping source probes.")
            self.image(None)
            return None
        core = self.checkout("Core", ".", head, CORE)
        viewer = self.checkout("Viewer", CORE, core, VIEWER) if core else None
        if not core:
            print("  SKIP  Viewer needs the pinned Core commit.")
        antora = self.checkout("Antora", ".", head, UI)
        print("  Site clones are optional.")
        digest = read("git", "show", head + ":build-image.lock")
        selected = dict(core=core, viewer=viewer, antora=antora, image=digest)
        if expected and any(expected[key] != value for key, value in selected.items()):
            self.check(False, "Selected inputs", "Restore the candidate pins or review release status.")
            return None
        platform = self.image(digest, summary=expected is not None)
        self.check(read("git", "rev-parse", "HEAD") == head, "Workspace revision", "HEAD changed. Retry the check.")
        print("Check signing, Maven settings, publication access, licence reports and site preview separately.")
        return None if self.failed else platform


if __name__ == "__main__":
    sys.exit(0 if Diagnostics().run() else 1)

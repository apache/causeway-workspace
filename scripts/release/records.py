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

"""Workspace Git access and local release checkpoints."""
import fcntl
import os
from pathlib import Path
import re
import subprocess
import tempfile

import yaml

from procedure import GUIDE, coverage, load, procedure, require

PROCEDURE = "procedures/release"
CORE = "repos/causeway"


def git(*args, repo="."):
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    require(result.returncode == 0, f"Git {args[0]} failed in {repo}. Check history, identity and checkout.")
    return result.stdout.rstrip("\n")


def oid(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value), "Invalid Git object ID")
    return value


def pin(repo, commit, path):
    require(git("ls-tree", commit, "--", path, repo=repo).startswith("160000 commit "),
            f"Missing gitlink {path}")
    return oid(git("rev-parse", f"{commit}:{path}", repo=repo))


def inputs(head):
    core = pin(".", head, CORE)
    require(Path(CORE, ".git").exists(), "Initialise pinned core first with ./build.sh init --no-publishing")
    viewer = pin(CORE, core, "viewers/webcomponents")
    image = git("show", f"{head}:build-image.lock")
    require(re.fullmatch(r"[a-z0-9./:_-]+@sha256:[a-f0-9]{64}", image), "Invalid image digest")
    return dict(workspace=head, core=core, viewer=viewer,
                antora=pin(".", head, "repos/causeway-antora"), image=image)


def read_procedure(tree):
    return procedure(git("show", f"{oid(tree)}:procedure.yaml"))


def check_coverage(repo):
    core = pin(".", "HEAD", CORE)
    steps = procedure(Path(PROCEDURE, "procedure.yaml").read_text())
    counts = coverage(steps, lambda chapter: git("show", f"{core}:{GUIDE}/{chapter}.adoc", repo=repo))
    print(f"Committers' Guide at Core {core}")
    print(f"Checklist  {PROCEDURE}/procedure.yaml\n")
    print(f"{'Chapter':<32} {'Steps':>5}  {'Headings':>8}")
    for chapter, (step_count, headings) in counts.items():
        print(f"{chapter + '.adoc':<32} {step_count:>5}  {headings:>8}")
    total = sum(headings for _, headings in counts.values())
    print(f"\nChecked {len(steps)} steps across {len(counts)} chapters. All {total} headings match.")
    print("Only heading references were checked. No release steps were run.")


def branch():
    return git("symbolic-ref", "--short", "HEAD")


class Records:
    def __init__(self):
        require(Path(git("rev-parse", "--show-toplevel")).resolve() == Path.cwd(),
                "Run from the workspace root")
        self.branch = branch()
        match = re.fullmatch(r"release/([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?)", self.branch)
        require(match, "Use a release branch such as release/4.0.0-M3. For a new release, run ./build.sh release start there.")
        self.version = match[1]
        self.base = Path("releases", self.version)
        self.head = oid(git("rev-parse", "HEAD"))
        self.files = set(git("ls-tree", "-r", "--name-only", self.head, "--", str(self.base)).splitlines())

    def read(self, name):
        path = self.base / name
        require(str(path) in self.files, f"Missing committed {path}. Check the branch and release history.")
        return load(git("show", f"{self.head}:{path}"), name)

    def guard(self, paths):
        require(branch() == self.branch and git("rev-parse", "HEAD") == self.head,
                "Workspace changed. Inspect release status and retry.")
        require(not git("ls-files", "-u"), "Resolve index conflicts first")
        for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
            require(not Path(git("rev-parse", "--git-path", marker)).exists(), "Finish Git operation first")
        for path in paths:
            for node in (path, *path.parents):
                require(not node.is_symlink(), f"Unsafe release path {node}")
            if str(path) in self.files:
                require(path.is_file() and git("hash-object", "--no-filters", str(path)) ==
                        git("rev-parse", f"{self.head}:{path}"), f"Preserve changes in {path} first")
            else:
                require(not path.exists(), f"Preserve existing {path} first")
        require(not git("status", "--porcelain", "--untracked-files=all", "--", str(self.base)),
                f"Preserve pending edits in {self.base} before retrying")

    def save(self, updates, summary):
        paths = {self.base / key: yaml.safe_dump(value, sort_keys=False).encode()
                 for key, value in updates.items()}
        lock = Path(git("rev-parse", "--git-path", "causeway-release.lock"))
        with lock.open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.guard(paths)
            names = list(map(str, paths))
            try:
                for path, content in paths.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
                        out.write(content)
                    os.replace(out.name, path)
                git("add", "--", *names)
                require(branch() == self.branch and git("rev-parse", "HEAD") == self.head,
                        "Branch changed while recording")
                git("commit", "--only", "-m", summary, "--", *names)
            except (ValueError, OSError) as error:
                raise ValueError(f"{error} Started at {self.head}. Inspect git status and release status. "
                                 f"Preserve pending files under {self.base}, then restore only those paths "
                                 "to HEAD before retrying.") from error
        print(f"Created local Git commit {git('rev-parse', '--short', 'HEAD')} on {self.branch}. Nothing was pushed.")
        for name in names:
            print(f"  {name}")

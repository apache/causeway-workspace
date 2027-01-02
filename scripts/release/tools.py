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

"""Run fixed release checks in the cached builder on disposable Git archives."""
from pathlib import Path
import subprocess
import time
import tempfile

from procedure import require
from records import CORE, oid

ROOT = Path(".build/release-checks")
HOME_PAGE = "docs/latest/about.html"
CONFIG_PAGE = "refguide/latest/config/sections/causeway.core.config.html"
RESULTS = {"licences": "licences-clean", "website": "preview-generated"}


def output_directory(operation, head):
    require(not ROOT.is_symlink() and not ROOT.parent.is_symlink(), "Unsafe release output directory")
    return ROOT / f"{operation}-{oid(head)}"


def archive(stream, pins, website):
    parts = [(CORE, "core", []),
             (CORE + "/viewers/webcomponents", "viewer", ["--prefix=viewers/webcomponents/"])]
    if website:
        parts.append(("repos/causeway-antora", "antora", []))
    for repo, name, flags in parts:
        args = ["git", "-C", repo, "archive", "--format=tar", *flags, oid(pins[name])]
        if name == "antora":
            args.append("build/ui-bundle.zip")
        require(subprocess.run(args, stdout=stream).returncode == 0, f"Could not archive {name}")
    stream.seek(0)


def validate_site(site):
    require(not site.is_symlink(), "Unsafe preview directory")
    for page in (HOME_PAGE, CONFIG_PAGE):
        file = site / page
        require(file.resolve().is_relative_to(site.resolve()) and file.is_file() and file.stat().st_size,
                f"Missing preview page {page}")


def validate_licences(out):
    for name in ("rat-files.txt", "licence-files.txt", "rat-errors.txt", "licences.txt"):
        require((out / name).is_file() and not (out / name).is_symlink(), f"Missing or unsafe report {name}")
    for name in ("rat-files.txt", "licence-files.txt"):
        reports = (out / name).read_text().splitlines()
        require(reports, f"No reports in {name}")
        print(f"  {name:<20} {len(reports)} reports")
    errors = (out / "rat-errors.txt").read_text().splitlines()
    report = (out / "licences.txt").read_text().splitlines()
    require("licenses to add to supplemental-models.xml:" in report and
            "licenses to remove from supplemental-models.xml (are spurious):" in report,
            "Incomplete Groovy licence report")
    print(f"  RAT findings         {len(errors)}")
    additions = report.index("licenses to add to supplemental-models.xml:")
    removals = report.index("licenses to remove from supplemental-models.xml (are spurious):")
    required = [line for line in report[additions + 1:removals] if line.strip()]
    stale = [line for line in report[removals + 1:] if line.strip()]
    require(required and stale, "Incomplete Groovy licence report")
    if required == ["nothing to add"]:
        required = []
    if stale == ["nothing to remove"]:
        stale = []
    print(f"  Supplemental model   {len(required)} to add, {len(stale)} to remove")
    require(not errors and not required and not stale,
            f"Review {out}/rat-errors.txt and licences.txt. Fix findings before retrying.")


def generate(operation, pins, head, progress, *, standalone=False):
    out = output_directory(operation, head)
    if standalone:
        out = ROOT / f"try-{operation}-{time.time_ns()}"
    out.mkdir(parents=True, mode=0o700)
    script = "".join(Path(__file__).with_name(name).read_text() for name in ("evidence.sh", "prepare.sh"))
    cmd = ["docker", "run", "--rm", "-i", "--pull=never", "--cpus=4", "--mount",
           f"type=bind,src={out.absolute()},dst=/out", pins["image"], "bash", "-c", script, "check", operation]
    print(f"  Full log    {out}/run.log", flush=True)
    errors = 0
    complete = False
    last_flush = 0
    with tempfile.TemporaryFile() as stream, (out / "run.log").open("x") as log:
        archive(stream, pins, operation == "website")
        with subprocess.Popen(cmd, stdin=stream, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace") as process:
            for raw in process.stdout:
                log.write(raw)
                line = raw.strip()
                if line.startswith("Stage: ") or time.monotonic() - last_flush >= 2:
                    log.flush()
                    last_flush = time.monotonic()
                progress.show(line)
                errors += line.startswith('{"level":"error"')
                complete |= line == f"Complete: {operation}"
            require(process.wait() == 0 and complete, f"Check failed. See {out}/run.log")
    if operation == "website":
        validate_site(out / "site")
        if errors:
            print(f"  Warning     Antora logged {errors} errors. Review {out}/run.log before publication.")
        if standalone:
            serve(pins, out)
        else:
            print("  Preview     ./build.sh release preview")
    else:
        validate_licences(out)
    return RESULTS[operation]


def serve(pins, out):
    site = out / "site"
    require(not out.is_symlink(), "Unsafe preview directory")
    validate_site(site)
    print(f"Open http://127.0.0.1:5000/{HOME_PAGE} and press Ctrl-C to stop.", flush=True)
    cmd = ["docker", "run", "--rm", "--pull=never", "-p", "127.0.0.1:5000:5000",
           "--mount", f"type=bind,src={site.absolute()},dst=/site,readonly",
           pins["image"], "serve", "-S", "-p", "5000", "/site"]
    try:
        require(subprocess.run(cmd).returncode == 0, "Preview server failed. Check port 5000 and Docker.")
    except KeyboardInterrupt:
        print("Preview stopped.")

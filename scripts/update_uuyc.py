#!/usr/bin/env python3
"""Check upstream NetEase UU Remote (uuyc) releases and update OBS spec/changes."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

INSTALL_SCRIPT_URL = "https://uuyc.163.com/install.sh"
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "curl/7.88.1"
DEB_FILENAME_RE = re.compile(
    r"nrd-uuyc_([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)-([0-9]+)_amd64\.deb"
)
RELEASE_URL_RE = re.compile(
    r"""^\s*RELEASE_PACKAGE_URL=['"]([^'"]+)['"]\s*$""",
    re.MULTILINE,
)


def parse_version(version: str, deb_release: str = "0") -> tuple[tuple[int, ...], int]:
    parts = tuple(int(p) for p in re.findall(r"\d+", version))
    rel = int(deb_release) if deb_release.isdigit() else 0
    return parts, rel


def http_get_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_redirect_location(url: str, timeout: int = 30) -> str | None:
    """Resolve the 3xx redirect Location without following it."""
    opener = urllib.request.build_opener(_NoRedirectHandler)
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method=method)
        try:
            with opener.open(req, timeout=timeout) as resp:
                return resp.headers.get("Location")
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                return exc.headers.get("Location")
            if exc.code == 405 and method == "HEAD":
                continue
            raise
    return None


def url_exists(url: str, timeout: int = 20) -> bool:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return False
        if exc.code == 405:
            get_req = urllib.request.Request(
                url,
                method="GET",
                headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"},
            )
            with urllib.request.urlopen(get_req, timeout=timeout) as resp:
                return 200 <= resp.status < 300
        raise


def inspect_deb_version(url: str, timeout: int = 300) -> tuple[str, str]:
    """Fallback: download .deb to a temp dir and read Package/Architecture/Version."""
    with tempfile.TemporaryDirectory(prefix="uuyc-check-") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        deb_path = tmp / "uuyc.deb"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp, deb_path.open("wb") as fh:
            while chunk := resp.read(1024 * 1024):
                fh.write(chunk)

        subprocess.run(["ar", "x", str(deb_path)], cwd=tmp, check=True)
        control_archives = list(tmp.glob("control.tar.*"))
        if not control_archives:
            raise RuntimeError("Missing control.tar.* inside downloaded uuyc .deb")
        ctrl_dir = tmp / "control"
        ctrl_dir.mkdir()
        subprocess.run(["tar", "-xf", str(control_archives[0]), "-C", str(ctrl_dir)], check=True)
        control_text = (ctrl_dir / "control").read_text(encoding="utf-8", errors="replace")

    fields: dict[str, str] = {}
    for line in control_text.splitlines():
        if ":" in line and not line[0].isspace():
            key, val = line.split(":", 1)
            fields[key.strip()] = val.strip()

    if fields.get("Package") != "uuyc":
        raise RuntimeError(f"Unexpected deb Package: {fields.get('Package')!r}")
    if fields.get("Architecture") != "amd64":
        raise RuntimeError(f"Unexpected deb Architecture: {fields.get('Architecture')!r}")
    raw_ver = fields.get("Version", "")
    match = re.fullmatch(r"([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)-([0-9]+)", raw_ver)
    if not match:
        raise RuntimeError(f"Unexpected deb Version format: {raw_ver!r}")
    return match.group(1), match.group(2)


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    if not ver_match:
        raise RuntimeError(f"Failed to parse Version in {spec_path}")
    rel_match = re.search(r"^%global\s+deb_release\s+(\S+)\s*$", text, re.MULTILINE)
    deb_release = rel_match.group(1) if rel_match else "1"
    return ver_match.group(1), deb_release, text


def build_changes_entry(
    new_version: str,
    new_deb_release: str,
    maintainer: str,
) -> str:
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Thu Dec 24 12:41:17 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
        f"- Update to v{new_version}-{new_deb_release} (official upstream .deb release).",
        "",
    ]
    return "\n".join(lines) + "\n"


def write_github_output(values: dict[str, str]) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a", encoding="utf-8") as fh:
        for key, val in values.items():
            fh.write(f"{key}={val}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update NetEase UU Remote (uuyc) OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/uuyc"),
        help="Path to the uuyc package directory",
    )
    parser.add_argument(
        "--maintainer",
        default=os.environ.get("OBS_MAINTAINER", MAINTAINER),
        help="Maintainer string for .changes header",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print proposed changes without modifying files",
    )
    parser.add_argument(
        "--simulate-current-version",
        default=None,
        help="Override current version (e.g. 4.48.6.41668 or 4.48.6.41668-1) for dry-run testing",
    )
    args = parser.parse_args()

    spec_path = args.pkg_dir / "uuyc.spec"
    changes_path = args.pkg_dir / "uuyc.changes"

    cur_version, cur_deb_release, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        if "-" in args.simulate_current_version:
            cur_version, cur_deb_release = args.simulate_current_version.split("-", 1)
        else:
            cur_version = args.simulate_current_version

    script_text = http_get_text(INSTALL_SCRIPT_URL).replace("\r\n", "\n")
    url_match = RELEASE_URL_RE.search(script_text)
    if not url_match:
        raise RuntimeError(f"Failed to parse RELEASE_PACKAGE_URL from {INSTALL_SCRIPT_URL}")
    release_url = url_match.group(1)
    if not re.fullmatch(r"https://[A-Za-z0-9][A-Za-z0-9.-]*(?::[0-9]+)?/[^\s#\\]+", release_url):
        raise RuntimeError(f"Invalid RELEASE_PACKAGE_URL parsed from install.sh: {release_url!r}")

    location = fetch_redirect_location(release_url)
    new_version = ""
    new_deb_release = ""
    if location:
        ver_match = DEB_FILENAME_RE.search(location)
        if ver_match:
            new_version, new_deb_release = ver_match.group(1), ver_match.group(2)

    if not new_version:
        new_version, new_deb_release = inspect_deb_version(release_url)

    full_cur = f"{cur_version}-{cur_deb_release}"
    full_new = f"{new_version}-{new_deb_release}"

    if parse_version(new_version, new_deb_release) <= parse_version(cur_version, cur_deb_release):
        print(f"uuyc is already up to date at v{full_cur} (upstream: v{full_new}).")
        write_github_output({"updated": "false", "version": full_cur})
        return 0

    check_url = location or release_url
    if not url_exists(check_url):
        print(f"Skipping v{full_new}: {check_url} is not reachable yet.", file=sys.stderr)
        write_github_output({"updated": "false", "version": full_cur})
        return 0

    print(f"Found new release: v{full_cur} -> v{full_new} ({release_url})")

    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_ver != 1:
        raise RuntimeError("Failed to update Version in uuyc.spec")

    new_spec_text, n_rel = re.subn(
        r"^(%global\s+deb_release\s+)\S+(\s*)$",
        rf"\g<1>{new_deb_release}\g<2>",
        new_spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_rel != 1:
        raise RuntimeError("Failed to update deb_release in uuyc.spec")

    expected_source0 = f"{release_url}#/nrd-uuyc_%{{version}}-%{{deb_release}}_amd64.deb"
    new_spec_text, n_src = re.subn(
        r"^(Source0:\s*)\S+(\s*)$",
        rf"\g<1>{expected_source0}\g<2>",
        new_spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_src != 1:
        raise RuntimeError("Failed to update Source0 in uuyc.spec")

    changes_header = build_changes_entry(new_version, new_deb_release, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed uuyc.changes entry ===")
        print(changes_header)
        return 0

    spec_path.write_text(new_spec_text, encoding="utf-8")
    existing_changes = changes_path.read_text(encoding="utf-8") if changes_path.exists() else ""
    changes_path.write_text(changes_header + existing_changes, encoding="utf-8")

    write_github_output({"updated": "true", "version": full_new})
    print(f"Updated {spec_path} and {changes_path} to v{full_new}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

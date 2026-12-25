#!/usr/bin/env python3
"""Check upstream LCEDA Pro releases and update OBS spec/changes files."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

CLIENT_VERSION_URL = "https://prodocs.lceda.cn/cn/faq/client-version/"
ZIP_URL_TMPL = "https://image.lceda.cn/files/lceda-pro-linux-x64-{version}.zip"
ZIP_LINK_RE = re.compile(
    r"https://image\.lceda\.cn/files/lceda-pro-linux-x64-([0-9]+(?:\.[0-9]+)+)\.zip"
)
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "opensusepkg-lceda-pro-updater/1.0"


def parse_version(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in re.findall(r"\d+", version))


def http_get_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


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


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    if not ver_match:
        raise RuntimeError(f"Failed to parse Version in {spec_path}")
    return ver_match.group(1), text


def extract_versions(page_html: str) -> list[str]:
    seen: dict[tuple[int, ...], str] = {}
    for ver in ZIP_LINK_RE.findall(page_html):
        key = parse_version(ver)
        if key not in seen:
            seen[key] = ver
    return [seen[k] for k in sorted(seen.keys(), reverse=True)]


def find_latest_available_version(versions: list[str], current_version: str) -> str | None:
    cur_tuple = parse_version(current_version)
    for ver in versions[:10]:
        if parse_version(ver) <= cur_tuple:
            return None
        zip_url = ZIP_URL_TMPL.format(version=ver)
        if url_exists(zip_url):
            return ver
        print(
            f"Skipping v{ver}: linux-x64 zip archive not reachable yet ({zip_url}).",
            file=sys.stderr,
        )
    return None


def build_changes_entry(new_version: str, maintainer: str) -> str:
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Fri Dec 25 11:57:00 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
        f"- Update to v{new_version} (official upstream Linux x64 ZIP release).",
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
    parser = argparse.ArgumentParser(description="Update LCEDA Pro OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/lceda-pro"),
        help="Path to the lceda-pro package directory",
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
        help="Override current version (e.g. 3.2.215) for local dry-run testing",
    )
    args = parser.parse_args()

    spec_path = args.pkg_dir / "lceda-pro.spec"
    changes_path = args.pkg_dir / "lceda-pro.changes"

    cur_version, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        cur_version = args.simulate_current_version

    page_html = http_get_text(CLIENT_VERSION_URL)
    versions = extract_versions(page_html)
    if not versions:
        raise RuntimeError(f"No lceda-pro-linux-x64 ZIP links found on {CLIENT_VERSION_URL}")

    new_version = find_latest_available_version(versions, cur_version)
    if new_version is None:
        print(f"lceda-pro is already up to date at v{cur_version} (upstream: v{versions[0]}).")
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    print(
        f"Found new release: v{cur_version} -> v{new_version} "
        f"({ZIP_URL_TMPL.format(version=new_version)})"
    )

    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_ver != 1:
        raise RuntimeError("Failed to update Version in lceda-pro.spec")

    changes_header = build_changes_entry(new_version, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed lceda-pro.changes entry ===")
        print(changes_header)
        return 0

    spec_path.write_text(new_spec_text, encoding="utf-8")
    existing_changes = changes_path.read_text(encoding="utf-8") if changes_path.exists() else ""
    changes_path.write_text(changes_header + existing_changes, encoding="utf-8")

    write_github_output({"updated": "true", "version": new_version})
    print(f"Updated {spec_path} and {changes_path} to v{new_version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

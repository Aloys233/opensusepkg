#!/usr/bin/env python3
"""Check upstream Antigravity releases and update OBS spec/changes files."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import sys
import textwrap
import urllib.error
import urllib.request

RELEASES_URL = "https://antigravity-hub-auto-updater-974169037036.us-central1.run.app/releases"
TARBALL_URL_TMPL = (
    "https://storage.googleapis.com/antigravity-public/antigravity-hub/"
    "{version}-{build_id}/linux-x64/Antigravity.tar.gz"
)
CHANGELOG_URL = "https://antigravity.google/docs/changelog"
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "opensusepkg-antigravity-updater/1.0"


def parse_version(version: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts)


def http_get_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def tarball_exists(version: str, build_id: str, timeout: int = 20) -> bool:
    url = TARBALL_URL_TMPL.format(version=version, build_id=build_id)
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return False
        raise


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    bid_match = re.search(r"^%global\s+build_id\s+(\S+)\s*$", text, re.MULTILINE)
    if not ver_match or not bid_match:
        raise RuntimeError(f"Failed to parse Version/build_id in {spec_path}")
    return ver_match.group(1), bid_match.group(1), text


def find_latest_available_release(
    releases: list[dict[str, str]],
    current_version: str,
    current_build_id: str,
) -> tuple[str, str] | None:
    cur_tuple = parse_version(current_version)
    for entry in releases[:10]:
        version = str(entry.get("version", "")).strip()
        build_id = str(entry.get("execution_id", "")).strip()
        if not version or not build_id:
            continue
        ver_tuple = parse_version(version)
        if ver_tuple < cur_tuple:
            return None
        if version == current_version and build_id == current_build_id:
            return None
        if tarball_exists(version, build_id):
            return version, build_id
        print(
            f"Skipping {version} ({build_id}): linux-x64 tarball not available yet.",
            file=sys.stderr,
        )
    return None


def strip_html(raw: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(re.sub(r"\s+", " ", cleaned)).strip()


def parse_changelog_entries(page_html: str) -> dict[str, dict[str, object]]:
    """Extract release notes keyed by version from antigravity.google/docs/changelog."""
    entries: dict[str, dict[str, object]] = {}
    article_pattern = re.compile(
        r'<article[^>]*id="rel-hub-([^"]+)"[^>]*>(.*?)</article>',
        re.DOTALL,
    )
    detail_pattern = re.compile(
        r'data-item-title="([^"]+)"[^>]*>(.*?)</details>',
        re.DOTALL,
    )

    for match in article_pattern.finditer(page_html):
        version = match.group(1).strip()
        body = match.group(2)

        sections: dict[str, list[str]] = {}
        for det in detail_pattern.finditer(body):
            title = html.unescape(det.group(1)).strip()
            items = [strip_html(li) for li in re.findall(r"<li[^>]*>(.*?)</li>", det.group(2), re.DOTALL)]
            items = [item for item in items if item]
            if items:
                sections[title] = items

        rem = re.sub(r"<details.*?</details>", "", body, flags=re.DOTALL)
        paragraphs = [strip_html(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", rem, re.DOTALL)]
        paragraphs = [p for p in paragraphs if p]

        entries[version] = {
            "sections": sections,
            "summary": paragraphs[0] if paragraphs else "",
        }
    return entries


def wrap_bullet(text: str, first_prefix: str, next_prefix: str, width: int = 72) -> list[str]:
    return textwrap.wrap(
        text,
        width=width,
        initial_indent=first_prefix,
        subsequent_indent=next_prefix,
        break_long_words=False,
        break_on_hyphens=False,
    )


def build_changes_entry(
    old_version: str,
    new_version: str,
    releases: list[dict[str, str]],
    maintainer: str,
) -> str:
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Mon Nov 30 12:09:56 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
    ]

    old_tuple = parse_version(old_version)
    new_tuple = parse_version(new_version)

    changelog_map: dict[str, dict[str, object]] = {}
    try:
        page_html = http_get_text(CHANGELOG_URL)
        changelog_map = parse_changelog_entries(page_html)
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: failed to fetch changelog page: {exc}", file=sys.stderr)

    latest_info = changelog_map.get(new_version)
    latest_sections = latest_info.get("sections", {}) if isinstance(latest_info, dict) else {}

    if latest_sections:
        lines.append(f"- Update to v{new_version}:")
        for section_name, items in latest_sections.items():
            lines.append(f"  * {section_name}:")
            for item in items:
                lines.extend(wrap_bullet(item, "    - ", "      "))
    elif isinstance(latest_info, dict) and latest_info.get("summary"):
        lines.append(f"- Update to v{new_version}:")
        lines.extend(wrap_bullet(str(latest_info["summary"]), "  * ", "    "))
    else:
        lines.append(f"- Update to v{new_version}.")

    intermediate_versions: list[str] = []
    for entry in releases:
        ver = str(entry.get("version", "")).strip()
        if not ver:
            continue
        vt = parse_version(ver)
        if old_tuple < vt < new_tuple and ver not in intermediate_versions:
            intermediate_versions.append(ver)

    intermediate_lines: list[str] = []
    for ver in intermediate_versions:
        info = changelog_map.get(ver)
        if not isinstance(info, dict):
            continue
        summary = str(info.get("summary", "")).strip()
        if summary:
            intermediate_lines.extend(wrap_bullet(f"v{ver}: {summary}", "  * ", "    "))
        else:
            sections = info.get("sections", {})
            if isinstance(sections, dict):
                first_items = [item for items in sections.values() for item in items]
                if first_items:
                    intermediate_lines.extend(
                        wrap_bullet(f"v{ver}: {first_items[0]}", "  * ", "    ")
                    )

    if intermediate_lines:
        lines.append(f"- Intermediate releases since v{old_version}:")
        lines.extend(intermediate_lines)

    lines.append("")
    return "\n".join(lines) + "\n"


def write_github_output(values: dict[str, str]) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a", encoding="utf-8") as fh:
        for key, val in values.items():
            fh.write(f"{key}={val}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update Antigravity OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/antigravity"),
        help="Path to the antigravity package directory",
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
        help="Override current version for local dry-run testing",
    )
    args = parser.parse_args()

    spec_path = args.pkg_dir / "antigravity.spec"
    changes_path = args.pkg_dir / "antigravity.changes"

    cur_version, cur_build_id, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        cur_version = args.simulate_current_version
        cur_build_id = "0"

    releases = json.loads(http_get_text(RELEASES_URL))
    if not isinstance(releases, list) or not releases:
        raise RuntimeError("Upstream releases API returned an empty or invalid list")

    found = find_latest_available_release(releases, cur_version, cur_build_id)
    if found is None:
        print(f"antigravity is already up to date at v{cur_version} ({cur_build_id}).")
        write_github_output({"updated": "false", "version": cur_version, "build_id": cur_build_id})
        return 0

    new_version, new_build_id = found
    print(f"Found new release: v{cur_version} ({cur_build_id}) -> v{new_version} ({new_build_id})")

    new_spec_text, n_bid = re.subn(
        r"^(%global\s+build_id\s+)\S+(\s*)$",
        rf"\g<1>{new_build_id}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        new_spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_bid != 1 or n_ver != 1:
        raise RuntimeError("Failed to update Version or build_id in antigravity.spec")

    changes_header = build_changes_entry(cur_version, new_version, releases, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed antigravity.changes entry ===")
        print(changes_header)
        return 0

    spec_path.write_text(new_spec_text, encoding="utf-8")
    existing_changes = changes_path.read_text(encoding="utf-8") if changes_path.exists() else ""
    changes_path.write_text(changes_header + existing_changes, encoding="utf-8")

    write_github_output({"updated": "true", "version": new_version, "build_id": new_build_id})
    print(f"Updated {spec_path} and {changes_path} to v{new_version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

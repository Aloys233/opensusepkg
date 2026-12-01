#!/usr/bin/env python3
"""Check upstream Termius APT releases and update OBS spec/changes files."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import pathlib
import re
import sys
import textwrap
import urllib.error
import urllib.request

APT_REPO_BASE = "https://deb.termius.com"
APT_PACKAGES_URL = f"{APT_REPO_BASE}/dists/squeeze/main/binary-amd64/Packages"
CHANGELOG_URL = "https://docs.termius.com/changelog"
TARGET_PACKAGE = "termius-app"
TARGET_ARCH = "amd64"
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "opensusepkg-termius-updater/1.0"

# Leading emoji/variation-selector prefixes commonly used on docs.termius.com/changelog
LEADING_DECORATION_RE = re.compile(r"^[\s\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200D•·\-–—*]+")


def parse_version(version: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts)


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
        raise


def parse_apt_packages(raw: str) -> list[dict[str, str]]:
    """Parse Debian Packages index stanzas into a list of field dicts."""
    stanzas: list[dict[str, str]] = []
    current: dict[str, str] = {}
    last_key: str | None = None

    for line in raw.splitlines():
        if not line.strip():
            if current:
                stanzas.append(current)
                current = {}
                last_key = None
            continue
        if line[0].isspace() and last_key is not None:
            current[last_key] = f"{current[last_key]}\n{line.strip()}"
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            last_key = key.strip()
            current[last_key] = val.strip()

    if current:
        stanzas.append(current)
    return stanzas


def find_latest_apt_release(packages_text: str) -> dict[str, str]:
    candidates = [
        pkg
        for pkg in parse_apt_packages(packages_text)
        if pkg.get("Package") == TARGET_PACKAGE and pkg.get("Architecture") == TARGET_ARCH
    ]
    if not candidates:
        raise RuntimeError(
            f"No {TARGET_PACKAGE} ({TARGET_ARCH}) entry found in {APT_PACKAGES_URL}"
        )
    candidates.sort(key=lambda p: parse_version(p.get("Version", "")), reverse=True)
    return candidates[0]


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    if not ver_match:
        raise RuntimeError(f"Failed to parse Version in {spec_path}")
    return ver_match.group(1), text


def clean_item_text(raw: str) -> str:
    cleaned = html.unescape(re.sub(r"\s+", " ", raw)).strip()
    cleaned = LEADING_DECORATION_RE.sub("", cleaned).strip()
    return cleaned


def parse_changelog_entries(page_html: str) -> dict[str, list[str]]:
    """Extract release note bullet lists keyed by version from docs.termius.com/changelog."""
    # Remove inline SVG icons so hash/external-link icons do not pollute extracted text.
    body = re.sub(r"<svg\b[^>]*>.*?</svg>", "", page_html, flags=re.DOTALL)

    heading_pattern = re.compile(
        r'<h2\b[^>]*\bid="id-[^"]*"[^>]*>(.*?)</h2>',
        re.DOTALL,
    )
    matches = list(heading_pattern.finditer(body))
    entries: dict[str, list[str]] = {}

    for idx, match in enumerate(matches):
        heading_text = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
        versions = re.findall(r"\d+\.\d+(?:\.\d+)*", heading_text)
        if not versions:
            continue

        section_start = match.end()
        section_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        section_html = body[section_start:section_end]

        # Stop before the next <time> marker or end of main content container.
        next_time = re.search(r"<time\b", section_html)
        if next_time:
            section_html = section_html[: next_time.start()]
        next_footer = re.search(r"<(?:footer|aside|nav)\b", section_html)
        if next_footer:
            section_html = section_html[: next_footer.start()]

        # Convert GitBook paragraph/line breaks into newline delimiters.
        normalized = re.sub(r'<span[^>]*class="[^"]*basis-full[^"]*"[^>]*>\s*</span>', "\n", section_html)
        normalized = re.sub(r"<br\s*/?>", "\n", normalized, flags=re.IGNORECASE)
        normalized = re.sub(r"</(?:p|li|div|h3|h4)>", "\n", normalized, flags=re.IGNORECASE)
        plain = re.sub(r"<[^>]+>", "", normalized)

        items: list[str] = []
        seen: set[str] = set()
        for raw_line in plain.splitlines():
            item = clean_item_text(raw_line)
            if not item or item in seen:
                continue
            seen.add(item)
            items.append(item)

        if items:
            for ver in versions:
                entries.setdefault(ver, items)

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
    maintainer: str,
) -> str:
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Tue Dec  1 09:20:00 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
    ]

    old_tuple = parse_version(old_version)
    new_tuple = parse_version(new_version)

    changelog_map: dict[str, list[str]] = {}
    try:
        page_html = http_get_text(CHANGELOG_URL)
        changelog_map = parse_changelog_entries(page_html)
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: failed to fetch changelog page: {exc}", file=sys.stderr)

    latest_items = changelog_map.get(new_version, [])
    if latest_items:
        lines.append(f"- Update to v{new_version}:")
        for item in latest_items:
            lines.extend(wrap_bullet(item, "  * ", "    "))
    else:
        lines.append(f"- Update to v{new_version}.")

    intermediate_versions = sorted(
        (
            ver
            for ver in changelog_map
            if old_tuple < parse_version(ver) < new_tuple
        ),
        key=parse_version,
        reverse=True,
    )
    if intermediate_versions:
        lines.append(f"- Intermediate releases since v{old_version}:")
        for ver in intermediate_versions:
            summary = " ".join(changelog_map[ver])
            lines.extend(wrap_bullet(f"v{ver}: {summary}", "  * ", "    "))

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
    parser = argparse.ArgumentParser(description="Update Termius OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/termius"),
        help="Path to the termius package directory",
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

    spec_path = args.pkg_dir / "termius.spec"
    changes_path = args.pkg_dir / "termius.changes"

    cur_version, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        cur_version = args.simulate_current_version

    packages_text = http_get_text(APT_PACKAGES_URL)
    latest = find_latest_apt_release(packages_text)
    new_version = latest.get("Version", "").strip()
    filename = latest.get("Filename", "").strip().lstrip("/")
    if not new_version or not filename:
        raise RuntimeError(f"Incomplete APT metadata for {TARGET_PACKAGE}: {latest}")

    if parse_version(new_version) <= parse_version(cur_version):
        print(f"termius is already up to date at v{cur_version} (upstream: v{new_version}).")
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    deb_url = f"{APT_REPO_BASE}/{filename}"
    if not url_exists(deb_url):
        print(f"Skipping v{new_version}: {deb_url} is not reachable yet.", file=sys.stderr)
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    print(f"Found new release: v{cur_version} -> v{new_version} ({deb_url})")

    expected_filename = f"pool/main/t/termius-app/termius-app_{new_version}_amd64.deb"
    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_ver != 1:
        raise RuntimeError("Failed to update Version in termius.spec")

    if filename != expected_filename:
        source_url = deb_url.replace(new_version, "%{version}")
        new_spec_text, n_src = re.subn(
            r"^(Source0:\s*)\S+(\s*)$",
            rf"\g<1>{source_url}\g<2>",
            new_spec_text,
            count=1,
            flags=re.MULTILINE,
        )
        if n_src != 1:
            raise RuntimeError("Failed to update Source0 in termius.spec")

    changes_header = build_changes_entry(cur_version, new_version, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed termius.changes entry ===")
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

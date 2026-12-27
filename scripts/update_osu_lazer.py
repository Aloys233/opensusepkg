#!/usr/bin/env python3
"""Check upstream osu!(lazer) GitHub releases and update OBS spec/changes files."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
import textwrap
import urllib.error
import urllib.request

GITHUB_REPO = "ppy/osu"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=50"
TAG_SUFFIX = "-lazer"
ASSET_NAME = "osu.AppImage"
CHANGELOG_URL_TMPL = "https://osu.ppy.sh/home/changelog/lazer/{version}"
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "opensusepkg-osu-lazer-updater/1.0"
MAX_ITEMS_PER_RELEASE = 20


def parse_version(version: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts)


def normalize_tag_version(tag: str) -> str | None:
    clean = tag.strip().lstrip("vV")
    if not clean.endswith(TAG_SUFFIX):
        return None
    version = clean[: -len(TAG_SUFFIX)]
    if not version or not re.fullmatch(r"\d+(?:\.\d+)+", version):
        return None
    return version


def build_headers(*, accept_json: bool = False) -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT}
    if accept_json:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return headers


def http_get_json(url: str, timeout: int = 30) -> object:
    req = urllib.request.Request(url, headers=build_headers(accept_json=True))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def url_exists(url: str, timeout: int = 20) -> bool:
    req = urllib.request.Request(url, method="HEAD", headers=build_headers())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return False
        if exc.code == 405:
            get_headers = build_headers()
            get_headers["Range"] = "bytes=0-0"
            get_req = urllib.request.Request(url, method="GET", headers=get_headers)
            with urllib.request.urlopen(get_req, timeout=timeout) as resp:
                return 200 <= resp.status < 300
        raise


def find_appimage_asset(release: dict[str, object]) -> dict[str, object] | None:
    assets = release.get("assets")
    if not isinstance(assets, list):
        return None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        if str(asset.get("name", "")) == ASSET_NAME:
            return asset
    return None


def collect_stable_releases(releases_data: object) -> list[dict[str, object]]:
    if not isinstance(releases_data, list):
        raise RuntimeError(f"Unexpected GitHub releases response from {RELEASES_API_URL}")
    stable: list[dict[str, object]] = []
    for rel in releases_data:
        if not isinstance(rel, dict):
            continue
        if rel.get("draft") or rel.get("prerelease"):
            continue
        tag = str(rel.get("tag_name", "")).strip()
        version = normalize_tag_version(tag)
        if not version:
            continue
        stable.append(rel)
    stable.sort(
        key=lambda r: parse_version(normalize_tag_version(str(r.get("tag_name", ""))) or ""),
        reverse=True,
    )
    return stable


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    if not ver_match:
        raise RuntimeError(f"Failed to parse Version in {spec_path}")
    return ver_match.group(1), text


def clean_markdown_text(raw: str) -> str:
    # Compact GitHub auto-generated PR suffixes: "by @user in https://.../pull/123" -> "(#123)"
    text = re.sub(
        r"\s+by\s+@[\w.-]+\s+in\s+https://github\.com/ppy/osu/pull/(\d+)",
        r" (#\1)",
        raw,
    )
    # Compact "[Title by author · Pull Request #123 · ppy/osu](<url>)" style links
    text = re.sub(
        r"\[([^\]]+?)\s+by\s+[^·]+·\s*Pull Request #(\d+)\s*·\s*ppy/osu\]\([^)]+\)",
        r"\1 (#\2)",
        text,
    )
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_release_body(body: str) -> list[tuple[str | None, list[str]]]:
    """Parse GitHub release markdown into ordered (section_heading, items) tuples."""
    sections: list[tuple[str | None, list[str]]] = []
    current_heading: str | None = None
    current_items: list[str] = []

    def flush() -> None:
        nonlocal current_items
        if current_items:
            sections.append((current_heading, current_items))
            current_items = []

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading_match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if heading_match:
            flush()
            heading = clean_markdown_text(heading_match.group(1)).rstrip(":")
            if heading.lower() == "new contributors":
                current_heading = None
                break
            current_heading = heading
            continue
        bullet_match = re.match(r"^[-*+]\s+(.+?)\s*$", line)
        if bullet_match:
            item = clean_markdown_text(bullet_match.group(1))
            if item:
                current_items.append(item)
            continue
        plain = clean_markdown_text(line)
        if plain and not plain.lower().startswith("full changelog"):
            current_items.append(plain)

    flush()
    return sections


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
    latest_release: dict[str, object],
    all_releases: list[dict[str, object]],
    maintainer: str,
) -> str:
    new_version = normalize_tag_version(str(latest_release.get("tag_name", "")))
    assert new_version is not None
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Tue Dec  1 09:20:00 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
    ]

    sections = parse_release_body(str(latest_release.get("body") or ""))
    flat_items = [item for _, items in sections for item in items]
    if flat_items:
        lines.append(f"- Update to v{new_version}:")
        shown = flat_items[:MAX_ITEMS_PER_RELEASE]
        for item in shown:
            lines.extend(wrap_bullet(item, "  * ", "    "))
        remaining = len(flat_items) - len(shown)
        if remaining > 0:
            lines.append(f"  * ... (+{remaining} more changes)")
        lines.extend(
            wrap_bullet(
                f"Upstream changelog: {CHANGELOG_URL_TMPL.format(version=new_version)}",
                "  * ",
                "    ",
            )
        )
    else:
        lines.append(f"- Update to v{new_version}.")
        lines.extend(
            wrap_bullet(
                f"Upstream changelog: {CHANGELOG_URL_TMPL.format(version=new_version)}",
                "  * ",
                "    ",
            )
        )

    old_tuple = parse_version(old_version)
    new_tuple = parse_version(new_version)
    intermediate = [
        rel
        for rel in all_releases
        if old_tuple
        < parse_version(normalize_tag_version(str(rel.get("tag_name", ""))) or "")
        < new_tuple
    ]
    if intermediate:
        lines.append(f"- Intermediate releases since v{old_version}:")
        for rel in intermediate:
            ver = normalize_tag_version(str(rel.get("tag_name", "")))
            assert ver is not None
            rel_sections = parse_release_body(str(rel.get("body") or ""))
            rel_items = [item for _, items in rel_sections for item in items]
            if rel_items:
                summary = "; ".join(rel_items[:3])
                if len(rel_items) > 3:
                    summary = f"{summary} (+{len(rel_items) - 3} more)"
                lines.extend(wrap_bullet(f"v{ver}: {summary}", "  * ", "    "))
            else:
                lines.append(f"  * v{ver}")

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
    parser = argparse.ArgumentParser(description="Update osu-lazer OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/osu-lazer"),
        help="Path to the osu-lazer package directory",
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

    spec_path = args.pkg_dir / "osu-lazer.spec"
    changes_path = args.pkg_dir / "osu-lazer.changes"

    cur_version, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        cur_version = args.simulate_current_version

    releases_data = http_get_json(RELEASES_API_URL)
    stable_releases = collect_stable_releases(releases_data)
    if not stable_releases:
        raise RuntimeError(f"No stable *{TAG_SUFFIX} releases found for {GITHUB_REPO}")

    latest = stable_releases[0]
    new_version = normalize_tag_version(str(latest.get("tag_name", "")))
    assert new_version is not None
    if parse_version(new_version) <= parse_version(cur_version):
        print(f"osu-lazer is already up to date at v{cur_version} (upstream: v{new_version}).")
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    asset = find_appimage_asset(latest)
    if not asset:
        print(
            f"Skipping v{new_version}: {ASSET_NAME} asset is not published yet.",
            file=sys.stderr,
        )
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    download_url = str(asset.get("browser_download_url", "")).strip()
    if not download_url or not url_exists(download_url):
        print(f"Skipping v{new_version}: {download_url} is not reachable yet.", file=sys.stderr)
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    print(f"Found new release: v{cur_version} -> v{new_version} ({download_url})")

    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_ver != 1:
        raise RuntimeError("Failed to update Version in osu-lazer.spec")

    expected_url = (
        f"https://github.com/{GITHUB_REPO}/releases/download/"
        f"{new_version}{TAG_SUFFIX}/{ASSET_NAME}"
    )
    if download_url != expected_url:
        source_url = download_url.replace(new_version, "%{version}")
        new_spec_text, n_src = re.subn(
            r"^(Source0:\s*)\S+(\s*)$",
            rf"\g<1>{source_url}\g<2>",
            new_spec_text,
            count=1,
            flags=re.MULTILINE,
        )
        if n_src != 1:
            raise RuntimeError("Failed to update Source0 in osu-lazer.spec")

    changes_header = build_changes_entry(cur_version, latest, stable_releases, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed osu-lazer.changes entry ===")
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

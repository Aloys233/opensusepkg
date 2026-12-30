#!/usr/bin/env python3
"""Check upstream AdsPower Global releases and update OBS spec/changes files."""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

DOWNLOAD_PAGE_URL = "https://www.adspower.net/download"
DEB_LINK_RE = re.compile(
    r"(https://version[^\"'\s<>\\]*\.adspower\.net/software/linux-x64-global/"
    r"([0-9]+(?:\.[0-9]+)+)/AdsPower-Global-\2-x64\.deb)"
)
MAINTAINER = "aloys <aloys23@proton.me>"
USER_AGENT = "opensusepkg-adspower-global-updater/1.0"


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


def verify_deb_embedded_browser(deb_url: str, timeout: int = 300) -> tuple[bool, str]:
    """Download candidate .deb and verify app.asar's embedded chrome.zip is intact."""
    with tempfile.TemporaryDirectory(prefix="adspower-verify-") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        deb_path = tmp / "adspower.deb"
        req = urllib.request.Request(deb_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp, deb_path.open("wb") as fh:
            while chunk := resp.read(1024 * 1024):
                fh.write(chunk)

        subprocess.run(["ar", "x", str(deb_path)], cwd=tmp, check=True)
        data_archives = list(tmp.glob("data.tar.*"))
        if not data_archives:
            return False, "missing data.tar.* inside .deb"

        # Extract only app.asar to inspect embedded chrome.zip quickly
        asar_rel = "./opt/AdsPower Global/resources/app.asar"
        proc = subprocess.run(
            ["tar", "-xf", str(data_archives[0]), asar_rel],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            # Retry without leading "./" in case upstream tar strips it
            asar_rel = "opt/AdsPower Global/resources/app.asar"
            proc = subprocess.run(
                ["tar", "-xf", str(data_archives[0]), asar_rel],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                return False, f"failed to extract app.asar: {proc.stderr.strip()}"

        asar_path = tmp / "opt/AdsPower Global/resources/app.asar"
        if not asar_path.is_file():
            return False, "app.asar not found after extraction"

        try:
            with asar_path.open("rb") as fh:
                hdr = fh.read(16)
                pickle_size = struct.unpack("<I", hdr[4:8])[0]
                json_len = struct.unpack("<I", hdr[12:16])[0]
                meta = json.loads(fh.read(json_len).decode("utf-8"))
                base_off = 8 + pickle_size
                entry = (
                    meta["files"]["dist"]["files"]["static"]["files"]["browser"]
                    ["files"]["linux"]["files"]["chrome.zip"]
                )
                off = base_off + int(entry["offset"])
                size = int(entry["size"])
                fh.seek(off + max(0, size - 65536))
                tail = fh.read(min(size, 65536))
                if b"PK\x05\x06" not in tail:
                    return False, f"embedded chrome.zip ({size} bytes) is truncated (missing EOCD)"
                fh.seek(off)
                with zipfile.ZipFile(io.BytesIO(fh.read(size)), "r") as zf:
                    names = set(zf.namelist())
                    if "SunBrowser" not in names:
                        return False, "embedded chrome.zip missing SunBrowser entry"
        except (KeyError, ValueError, zipfile.BadZipFile, OSError) as exc:
            return False, f"embedded chrome.zip validation error: {exc}"

    return True, "ok"


def read_current_spec(spec_path: pathlib.Path) -> tuple[str, str]:
    text = spec_path.read_text(encoding="utf-8")
    ver_match = re.search(r"^Version:\s*(\S+)\s*$", text, re.MULTILINE)
    if not ver_match:
        raise RuntimeError(f"Failed to parse Version in {spec_path}")
    return ver_match.group(1), text


def extract_releases(page_html: str) -> list[tuple[str, str]]:
    """Return unique (version, url) pairs sorted from newest to oldest."""
    seen: dict[tuple[int, ...], tuple[str, str]] = {}
    for url, ver in DEB_LINK_RE.findall(page_html):
        key = parse_version(ver)
        if key not in seen:
            seen[key] = (ver, url)
    return [seen[k] for k in sorted(seen.keys(), reverse=True)]


def find_latest_available_release(
    releases: list[tuple[str, str]],
    current_version: str,
    *,
    skip_verify: bool = False,
) -> tuple[str, str] | None:
    cur_tuple = parse_version(current_version)
    for ver, deb_url in releases[:10]:
        if parse_version(ver) <= cur_tuple:
            return None
        if not url_exists(deb_url):
            print(
                f"Skipping v{ver}: linux-x64 .deb archive not reachable yet ({deb_url}).",
                file=sys.stderr,
            )
            continue
        if not skip_verify:
            ok, reason = verify_deb_embedded_browser(deb_url)
            if not ok:
                print(
                    f"Skipping v{ver}: {reason} ({deb_url}).",
                    file=sys.stderr,
                )
                continue
        return ver, deb_url
    return None


def build_changes_entry(new_version: str, maintainer: str) -> str:
    now_utc = dt.datetime.now(dt.timezone.utc)
    # Match openSUSE `osc vc` timestamp format: e.g. "Wed Dec 30 02:24:18 UTC 2026"
    day_str = f"{now_utc.day:2d}"
    timestamp = now_utc.strftime(f"%a %b {day_str} %H:%M:%S UTC %Y")

    lines = [
        "-" * 67,
        f"{timestamp} - {maintainer}",
        "",
        f"- Update to v{new_version} (official upstream Linux x64 .deb release).",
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
    parser = argparse.ArgumentParser(description="Update AdsPower Global OBS package files.")
    parser.add_argument(
        "--pkg-dir",
        type=pathlib.Path,
        default=pathlib.Path("packages/adspower-global"),
        help="Path to the adspower-global package directory",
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
        help="Override current version (e.g. 8.9.23) for local dry-run testing",
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip downloading and verifying the embedded chrome.zip inside candidate .deb",
    )
    args = parser.parse_args()

    spec_path = args.pkg_dir / "adspower-global.spec"
    changes_path = args.pkg_dir / "adspower-global.changes"

    cur_version, spec_text = read_current_spec(spec_path)
    if args.simulate_current_version:
        cur_version = args.simulate_current_version

    page_html = http_get_text(DOWNLOAD_PAGE_URL)
    releases = extract_releases(page_html)
    if not releases:
        raise RuntimeError(f"No AdsPower-Global linux-x64 .deb links found on {DOWNLOAD_PAGE_URL}")

    latest = find_latest_available_release(
        releases,
        cur_version,
        skip_verify=args.skip_verify,
    )
    if latest is None:
        print(
            f"adspower-global is already up to date at v{cur_version} "
            f"(latest upstream listed: v{releases[0][0]})."
        )
        write_github_output({"updated": "false", "version": cur_version})
        return 0

    new_version, download_url = latest
    print(f"Found new release: v{cur_version} -> v{new_version} ({download_url})")

    new_spec_text, n_ver = re.subn(
        r"^(Version:\s*)\S+(\s*)$",
        rf"\g<1>{new_version}\g<2>",
        spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_ver != 1:
        raise RuntimeError("Failed to update Version in adspower-global.spec")

    source_url = download_url.replace(new_version, "%{version}")
    new_spec_text, n_src = re.subn(
        r"^(Source0:\s*)\S+(\s*)$",
        rf"\g<1>{source_url}\g<2>",
        new_spec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if n_src != 1:
        raise RuntimeError("Failed to update Source0 in adspower-global.spec")

    changes_header = build_changes_entry(new_version, args.maintainer)

    if args.dry_run:
        print("=== DRY RUN: Proposed adspower-global.changes entry ===")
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

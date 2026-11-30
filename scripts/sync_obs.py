#!/usr/bin/env python3
"""Sync local OBS package directories to openSUSE Build Service via its REST API."""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_API_URL = "https://api.opensuse.org"
DEFAULT_PROJECT = "home:Aloys23"
USER_AGENT = "opensusepkg-obs-sync/1.0"


class OBSClient:
    def __init__(self, api_url: str, username: str, password: str) -> None:
        self.api_url = api_url.rstrip("/")
        self.username = username
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self._auth_header = f"Basic {token}"

    def request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        data: bytes | None = None,
        content_type: str | None = None,
        timeout: int = 120,
    ) -> bytes:
        quoted_path = "/".join(urllib.parse.quote(seg, safe=":@~._-") for seg in path.split("/"))
        url = f"{self.api_url}/{quoted_path.lstrip('/')}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {
            "Authorization": self._auth_header,
            "User-Agent": USER_AGENT,
        }
        if content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"OBS API {method} {path} failed ({exc.code}): {body}") from exc

    def ensure_package(self, project: str, package: str) -> None:
        try:
            self.request("GET", f"source/{project}/{package}/_meta")
            return
        except RuntimeError as exc:
            if "(404)" not in str(exc):
                raise
        meta = (
            f'<package name="{package}" project="{project}">'
            "<title/>"
            "<description/>"
            "</package>\n"
        ).encode("utf-8")
        self.request("PUT", f"source/{project}/{package}/_meta", data=meta, content_type="application/xml")
        print(f"Created OBS package {project}/{package}.")

    def get_remote_files(self, project: str, package: str) -> dict[str, str]:
        raw = self.request("GET", f"source/{project}/{package}")
        root = ET.fromstring(raw)
        remote: dict[str, str] = {}
        for entry in root.findall("entry"):
            name = entry.get("name")
            md5 = entry.get("md5")
            if not name or not md5:
                continue
            if name.startswith("_service:") or name.startswith("_service_"):
                continue
            remote[name] = md5
        return remote

    def commit_filelist(
        self,
        project: str,
        package: str,
        filelist_xml: bytes,
        comment: str,
        *,
        with_validate: bool = False,
    ) -> ET.Element:
        query = {
            "cmd": "commitfilelist",
            "user": self.username,
            "comment": comment,
        }
        if with_validate:
            query["withvalidate"] = "1"
        raw = self.request(
            "POST",
            f"source/{project}/{package}",
            query=query,
            data=filelist_xml,
            content_type="application/xml",
        )
        return ET.fromstring(raw)

    def upload_file(self, project: str, package: str, filename: str, filepath: pathlib.Path) -> None:
        data = filepath.read_bytes()
        self.request(
            "PUT",
            f"source/{project}/{package}/{filename}",
            query={"rev": "repository"},
            data=data,
            content_type="application/octet-stream",
        )


def compute_hashes(filepath: pathlib.Path) -> tuple[str, str]:
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with filepath.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            md5.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha256.hexdigest()


def collect_local_files(pkg_dir: pathlib.Path) -> dict[str, tuple[pathlib.Path, str, str]]:
    files: dict[str, tuple[pathlib.Path, str, str]] = {}
    for item in sorted(pkg_dir.iterdir()):
        if not item.is_file():
            continue
        name = item.name
        if name.startswith(".") or name.startswith("_service:") or name.startswith("_service_"):
            continue
        md5_hex, sha256_hex = compute_hashes(item)
        files[name] = (item, md5_hex, sha256_hex)
    return files


def build_directory_xml(
    local_files: dict[str, tuple[pathlib.Path, str, str]],
    include_sha256: set[str] | None = None,
) -> bytes:
    root = ET.Element("directory")
    for name, (_, md5_hex, sha256_hex) in sorted(local_files.items()):
        attrs = {"name": name, "md5": md5_hex}
        if include_sha256 and name in include_sha256:
            attrs["hash"] = f"sha256:{sha256_hex}"
        ET.SubElement(root, "entry", attrs)
    return ET.tostring(root, encoding="utf-8")


def sync_package(
    client: OBSClient,
    project: str,
    package: str,
    pkg_dir: pathlib.Path,
    comment: str,
) -> bool:
    if not pkg_dir.is_dir():
        raise RuntimeError(f"Package directory does not exist: {pkg_dir}")

    client.ensure_package(project, package)
    local_files = collect_local_files(pkg_dir)
    if not local_files:
        raise RuntimeError(f"No files found in {pkg_dir}")

    remote_files = client.get_remote_files(project, package)
    local_md5_map = {name: md5_hex for name, (_, md5_hex, _) in local_files.items()}
    if local_md5_map == remote_files:
        print(f"{project}/{package}: already up to date on OBS (no changes to commit).")
        return False

    changed = [n for n, m in local_md5_map.items() if remote_files.get(n) != m]
    deleted = [n for n in remote_files if n not in local_md5_map]
    print(f"{project}/{package}: changed={changed}, deleted={deleted}")

    filelist_xml = build_directory_xml(local_files)
    resp = client.commit_filelist(project, package, filelist_xml, comment, with_validate=True)

    # Mirror osc's sha256 validation retry when server requests stronger hashes.
    hash_entries = [e.get("name") for e in resp.findall("entry") if e.get("hash") is not None and e.get("name")]
    if resp.get("error") and hash_entries:
        filelist_xml = build_directory_xml(local_files, include_sha256=set(hash_entries))
        resp = client.commit_filelist(project, package, filelist_xml, comment)

    tries = 3
    while resp.get("error") == "missing" and tries > 0:
        missing = [e.get("name") for e in resp.findall("entry") if e.get("name")]
        if not missing:
            break
        for name in missing:
            if name not in local_files:
                raise RuntimeError(f"OBS reported unexpected missing file: {name}")
            print(f"  Uploading {name}...")
            client.upload_file(project, package, name, local_files[name][0])
        tries -= 1
        resp = client.commit_filelist(project, package, filelist_xml, comment)

    if resp.get("error"):
        raise RuntimeError(f"OBS commitfilelist failed: {ET.tostring(resp, encoding='unicode')}")

    rev = resp.get("rev", "unknown")
    print(f"{project}/{package}: committed revision {rev}.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync packages/ to OBS via REST API.")
    parser.add_argument(
        "--packages-root",
        type=pathlib.Path,
        default=pathlib.Path("packages"),
        help="Root directory containing OBS package subdirectories",
    )
    parser.add_argument(
        "--package",
        default="",
        help="Specific package name to sync (empty syncs all subdirectories under packages/)",
    )
    parser.add_argument(
        "--project",
        default=os.environ.get("OBS_PROJECT", DEFAULT_PROJECT),
        help="Target OBS project name",
    )
    parser.add_argument(
        "--api-url",
        default=os.environ.get("OBS_API_URL", DEFAULT_API_URL),
        help="OBS API URL",
    )
    parser.add_argument(
        "--comment",
        default="",
        help="OBS commit message",
    )
    args = parser.parse_args()

    obs_user = os.environ.get("OBS_USER", "").strip()
    obs_pass = os.environ.get("OBS_PASSWORD", "").strip()
    if not obs_user or not obs_pass:
        print(
            "Error: OBS_USER and OBS_PASSWORD environment variables must be set.",
            file=sys.stderr,
        )
        return 1

    comment = args.comment.strip() or os.environ.get("OBS_COMMIT_MESSAGE", "").strip() or "Sync from GitHub"
    client = OBSClient(args.api_url, obs_user, obs_pass)

    if args.package:
        packages = [args.package]
    else:
        packages = sorted(
            p.name for p in args.packages_root.iterdir() if p.is_dir() and not p.name.startswith(".")
        )

    for pkg in packages:
        sync_package(client, args.project, pkg, args.packages_root / pkg, comment)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#
# spec file for package adspower-global
#
# Copyright (c) 2026 SUSE LLC and contributors
#
# All modifications and additions to the file contributed by third parties
# remain the property of their copyright owners, unless otherwise agreed
# upon. The license for this file, and modifications and additions to the
# file, is the same license as for the pristine package itself (unless the
# license for the pristine package is not an Open Source License, in which
# case the license is the MIT License). An "Open Source License" is a
# license that conforms to the Open Source Definition (Version 1.9)
# published by the Open Source Initiative.

# Please submit bugfixes or comments via https://bugs.opensuse.org/
#

# Upstream download page: https://www.adspower.net/download

# Prebuilt Electron app: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# Prebuilt Electron binaries and bundled native Node addons (koffi, sharp/libvips)
# under /opt/adspower-global ship private shared libraries (e.g. libffmpeg.so,
# libEGL.so, libGLESv2.so, libvulkan.so.1, libvk_swiftshader.so, libvips-cpp.so)
# loaded via $ORIGIN RPATH/RUNPATH. Exclude them from system-wide RPM Provides
# and filter private symbols from automatic Requires.
%global __provides_exclude_from ^/opt/adspower-global/
%global __requires_exclude %{?__requires_exclude:%{__requires_exclude}|}^ld-linux.*\(GLIBC_PRIVATE\)|^libffmpeg\.so|^libvips-cpp\.so|^libvips-cpx\.so

Name:           adspower-global
Version:        8.11.17
Release:        0
Summary:        Antidetect browser for multi-account management
License:        Proprietary
Group:          Productivity/Networking/Web/Browsers
URL:            https://www.adspower.net/
Source0:        https://version-v2.adspower.net/software/linux-x64-global/%{version}/AdsPower-Global-%{version}-x64.deb
Source1:        sharp-vips-bridge.c

ExclusiveArch:  x86_64
Provides:       adspower = %{version}

BuildRequires:  binutils
BuildRequires:  gcc
BuildRequires:  python3-base
BuildRequires:  tar
BuildRequires:  xz

# chrome-sandbox carries the setuid bit, so permissions must verify/fix it up
PreReq:         permissions
# Upstream minimum glibc observed in bundled ELF binaries
Requires:       glibc >= 2.33
# dlopen'd / runtime dependencies invisible to automatic ELF scanning
Requires:       Mesa-libGL1
Requires:       ca-certificates
Requires:       ca-certificates-mozilla
Requires:       libX11-xcb1
Requires:       libXss1
Requires:       libXtst6
Requires:       libnotify4
Requires:       libsecret-1.so.0()(64bit)
Requires:       libuuid.so.1()(64bit)
Requires:       libxcb-dri3-0
Requires:       libxshmfence1
Requires:       xdg-utils
Recommends:     libayatana-appindicator3.so.1()(64bit)

%description
AdsPower Global is an antidetect browser designed for managing multiple online
accounts with isolated browser profiles, customizable browser fingerprints,
proxy configuration, RPA automation, and a Local API for headless and scripted
workflows.

%prep
%setup -q -c -T
ar x %{SOURCE0}
mkdir -p control payload
tar -xf control.tar.* -C control
# Validate upstream deb metadata
grep -qx 'Package: adspower-global' control/control
grep -qx 'Architecture: amd64' control/control
tar --no-same-owner --no-same-permissions -xf data.tar.* -C payload

# Verify the embedded browser archive inside app.asar is an intact ZIP
# (upstream v8.12.17 shipped a truncated chrome.zip lacking its central directory).
python3 - <<'PY' "payload/opt/AdsPower Global/resources/app.asar"
import io, json, struct, sys, zipfile

path = sys.argv[1]
with open(path, "rb") as fh:
    hdr = fh.read(16)
    pickle_size = struct.unpack("<I", hdr[4:8])[0]
    json_len = struct.unpack("<I", hdr[12:16])[0]
    meta = json.loads(fh.read(json_len).decode("utf-8"))
    base_off = 8 + pickle_size
    entry = meta["files"]["dist"]["files"]["static"]["files"]["browser"]["files"]["linux"]["files"]["chrome.zip"]
    off = base_off + int(entry["offset"])
    size = int(entry["size"])
    fh.seek(off + max(0, size - 65536))
    tail = fh.read(min(size, 65536))
    if b"PK\x05\x06" not in tail:
        raise SystemExit(f"Embedded chrome.zip in {path} is truncated/corrupt (missing EOCD)")
    fh.seek(off)
    with zipfile.ZipFile(io.BytesIO(fh.read(size)), "r") as zf:
        names = set(zf.namelist())
        if "SunBrowser" not in names:
            raise SystemExit("Embedded chrome.zip does not contain SunBrowser")
PY

%build
# Prepare sharp's bundled libvips-cpp.so.* (which may live in app.asar.unpacked
# or still packed inside app.asar depending on the upstream release), rename its
# SONAME to libvips-cpx.so.*, and compile sharp-vips-bridge.c as a transparent
# libvips-cpp.so.* proxy linking libvips-cpx.so.* via $ORIGIN.
mkdir -p vips-bridge
UNPACKED_VIPS_DIR="payload/opt/AdsPower Global/resources/app.asar.unpacked/node_modules/@img/sharp-libvips-linux-x64/lib"
VIPS_SRC="$(ls "${UNPACKED_VIPS_DIR}"/libvips-cpp.so.* 2>/dev/null | head -n 1 || true)"
if [ -n "${VIPS_SRC}" ]; then
    cp -p "${VIPS_SRC}" "vips-bridge/$(basename "${VIPS_SRC}")"
else
    python3 - <<'PY' "payload/opt/AdsPower Global/resources/app.asar" "vips-bridge"
import json, os, struct, sys

asar_path, out_dir = sys.argv[1], sys.argv[2]
with open(asar_path, "rb") as fh:
    hdr = fh.read(16)
    pickle_sz = struct.unpack("<I", hdr[4:8])[0]
    json_len = struct.unpack("<I", hdr[12:16])[0]
    meta = json.loads(fh.read(json_len).decode("utf-8"))
    base_off = 8 + pickle_sz
    lib_files = (
        meta["files"]["node_modules"]["files"]["@img"]
        ["files"]["sharp-libvips-linux-x64"]["files"]["lib"]["files"]
    )
    found = False
    for name, entry in lib_files.items():
        if name.startswith("libvips-cpp.so."):
            fh.seek(base_off + int(entry["offset"]))
            out_path = os.path.join(out_dir, name)
            with open(out_path, "wb") as out:
                out.write(fh.read(int(entry["size"])))
            found = True
    if not found:
        raise SystemExit("Failed to locate libvips-cpp.so.* in app.asar")
PY
fi

ORIG_SO="$(ls vips-bridge/libvips-cpp.so.* | head -n 1)"
ORIG_NAME="$(basename "${ORIG_SO}")"
REAL_NAME="${ORIG_NAME/libvips-cpp.so./libvips-cpx.so.}"
mv "${ORIG_SO}" "vips-bridge/${REAL_NAME}"

# Patch DT_SONAME of the real libvips library (equal-length libvips-cpp -> libvips-cpx)
python3 - <<'PY' "vips-bridge/${REAL_NAME}" "${ORIG_NAME}" "${REAL_NAME}"
import struct, sys

path, old_soname, new_soname = sys.argv[1], sys.argv[2], sys.argv[3]
assert len(old_soname) == len(new_soname)
data = bytearray(open(path, "rb").read())
e_shoff = struct.unpack_from("<Q", data, 40)[0]
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)

def read_shdr(i):
    return struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize)

shstr_off = read_shdr(e_shstrndx)[4]
def get_str(tbl_off, idx):
    return data[tbl_off + idx:data.index(b"\x00", tbl_off + idx)].decode("utf-8")

sections = {get_str(shstr_off, read_shdr(i)[0]): read_shdr(i) for i in range(e_shnum)}
dyn_off, dyn_sz = sections[".dynamic"][4], sections[".dynamic"][5]
dynstr_off = sections[".dynstr"][4]

soname_idx = None
for off in range(dyn_off, dyn_off + dyn_sz, 16):
    tag, val = struct.unpack_from("<qQ", data, off)
    if tag == 14:  # DT_SONAME
        soname_idx = val
        break
if soname_idx is None:
    raise SystemExit("DT_SONAME not found in real libvips library")
actual = get_str(dynstr_off, soname_idx)
if actual != old_soname:
    raise SystemExit(f"Unexpected DT_SONAME {actual!r} != {old_soname!r}")
pos = dynstr_off + soname_idx
data[pos:pos + len(old_soname)] = new_soname.encode("ascii")
open(path, "wb").write(data)
PY

gcc -shared -fPIC -O2 \
    -DLIBVIPS_REAL_NAME="\"${REAL_NAME}\"" \
    -Wl,-soname,"${ORIG_NAME}" \
    -Wl,-rpath,'$ORIGIN' \
    -Wl,--no-as-needed \
    -o "vips-bridge/${ORIG_NAME}" %{SOURCE1} \
    "vips-bridge/${REAL_NAME}" -ldl -lpthread

%install
mkdir -p \
    %{buildroot}/opt/adspower-global \
    %{buildroot}%{_bindir} \
    %{buildroot}%{_datadir}/applications \
    licenses

# Collect upstream license documents into a clean directory for %%license
for lic in LICENSE.electron.txt LICENSES.chromium.html; do
    if [ -f "payload/opt/AdsPower Global/${lic}" ]; then
        cp -a "payload/opt/AdsPower Global/${lic}" "licenses/${lic}"
    fi
done

# Install Electron application payload into a space-free /opt path
cp -a "payload/opt/AdsPower Global/." %{buildroot}/opt/adspower-global/

# Remove duplicate top-level license copies (installed under %%{_licensedir}/%%{name})
rm -f %{buildroot}/opt/adspower-global/LICENSE.electron.txt
rm -f %{buildroot}/opt/adspower-global/LICENSES.chromium.html

# Drop non-Linux-glibc-x64 prebuilt native addons bundled by koffi and sharp
# to avoid cross-architecture / musl RPM dependency pollution and rpmlint errors.
KOFFI_DIR="%{buildroot}/opt/adspower-global/resources/app.asar.unpacked/node_modules/koffi/build/koffi"
if [ -d "${KOFFI_DIR}" ]; then
    find "${KOFFI_DIR}" -mindepth 1 -maxdepth 1 -type d ! -name 'linux_x64' -exec rm -rf {} +
fi
rm -rf %{buildroot}/opt/adspower-global/resources/app.asar.unpacked/node_modules/@img/sharp*linuxmusl*

# Install the libvips-cpp.so.* bridge + renamed libvips-cpx.so.* and retarget
# sharp-linux-x64.node's 6 undefined GLib/GObject symbols (g_* -> v_*) so they
# resolve cleanly via sharp's bundled libvips instead of host libgobject-2.0.so.0.
VIPS_TARGET_DIR="%{buildroot}/opt/adspower-global/resources/app.asar.unpacked/node_modules/@img/sharp-libvips-linux-x64/lib"
mkdir -p "${VIPS_TARGET_DIR}"
rm -f "${VIPS_TARGET_DIR}"/libvips-cpp.so.* "${VIPS_TARGET_DIR}"/libvips-cpx.so.*
install -Dm0755 vips-bridge/libvips-cpx.so.* "${VIPS_TARGET_DIR}/"
install -Dm0755 vips-bridge/libvips-cpp.so.* "${VIPS_TARGET_DIR}/"

SHARP_NODE="%{buildroot}/opt/adspower-global/resources/app.asar.unpacked/node_modules/@img/sharp-linux-x64/lib/sharp-linux-x64.node"
python3 - <<'PY' "${SHARP_NODE}"
import struct, sys

path = sys.argv[1]
data = bytearray(open(path, "rb").read())

e_shoff = struct.unpack_from("<Q", data, 40)[0]
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)

def read_shdr(i):
    return struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize)

shstr_off = read_shdr(e_shstrndx)[4]
def get_str(tbl_off, idx):
    return data[tbl_off + idx:data.index(b"\x00", tbl_off + idx)].decode("utf-8")

sections = {get_str(shstr_off, read_shdr(i)[0]): read_shdr(i) for i in range(e_shnum)}
dynstr_off = sections[".dynstr"][4]
dynsym_off, dynsym_sz, dynsym_entsize = sections[".dynsym"][4], sections[".dynsym"][5], sections[".dynsym"][9]

targets = {
    "g_free",
    "g_malloc",
    "g_object_ref",
    "g_object_unref",
    "g_log_set_handler",
    "g_signal_connect_data",
}

all_syms = []
for off in range(dynsym_off, dynsym_off + dynsym_sz, dynsym_entsize):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, off)
    all_syms.append((get_str(dynstr_off, st_name), st_name, st_shndx))

patched = set()
for name, st_name, st_shndx in all_syms:
    if name in targets:
        if st_shndx != 0:
            raise SystemExit(f"Expected undefined symbol for {name}, got shndx={st_shndx}")
        pos0 = dynstr_off + st_name
        for oname, ost_name, _ in all_syms:
            if oname == name:
                continue
            ostart = dynstr_off + ost_name
            oend = ostart + len(oname)
            if ostart <= pos0 < oend:
                raise SystemExit(f"Byte-0 overlap in .dynstr between {name} and {oname}")
        if data[pos0:pos0 + 1] != b"g":
            raise SystemExit(f"Unexpected leading byte for {name}")
        data[pos0:pos0 + 1] = b"v"
        patched.add(name)

if patched != targets:
    raise SystemExit(f"Symbol patch mismatch: patched={sorted(patched)}, expected={sorted(targets)}")

open(path, "wb").write(data)
PY

# Normalize permissions (upstream .deb ships world-writable 0777/0666 modes)
find %{buildroot}/opt/adspower-global -type d -exec chmod 0755 {} +
find %{buildroot}/opt/adspower-global -type f -exec chmod 0644 {} +
find %{buildroot}/opt/adspower-global -type f \( -name '*.so*' -o -name '*.node' \) -exec chmod 0755 {} +
chmod 0755 %{buildroot}/opt/adspower-global/adspower_global
chmod 0755 %{buildroot}/opt/adspower-global/chrome_crashpad_handler
# Chromium sandbox helper must be setuid root (openSUSE standard)
chmod 4755 %{buildroot}/opt/adspower-global/chrome-sandbox

# Expose both upstream (adspower_global) and kebab-case (adspower-global) CLI links
ln -s /opt/adspower-global/adspower_global %{buildroot}%{_bindir}/adspower_global
ln -s /opt/adspower-global/adspower_global %{buildroot}%{_bindir}/adspower-global

# Desktop integration entry
install -Dm0644 payload/usr/share/applications/adspower_global.desktop \
    %{buildroot}%{_datadir}/applications/adspower_global.desktop
sed -i 's|^Exec=.*|Exec=/opt/adspower-global/adspower_global %U|' \
    %{buildroot}%{_datadir}/applications/adspower_global.desktop
sed -i 's|^Comment=AdsPower Global$|Comment=Antidetect browser for multi-account management|' \
    %{buildroot}%{_datadir}/applications/adspower_global.desktop
sed -i 's|^Categories=.*|Categories=Network;WebBrowser;|' \
    %{buildroot}%{_datadir}/applications/adspower_global.desktop

# Multi-resolution hicolor application icons
for size in 16x16 32x32 48x48 64x64 128x128 256x256 512x512 1024x1024; do
    if [ -f "payload/usr/share/icons/hicolor/${size}/apps/adspower_global.png" ]; then
        install -Dm0644 "payload/usr/share/icons/hicolor/${size}/apps/adspower_global.png" \
            "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/adspower_global.png"
    fi
done

%post
%set_permissions /opt/adspower-global/chrome-sandbox

%verifyscript
%verify_permissions -e /opt/adspower-global/chrome-sandbox

%files
%license licenses/*
/opt/adspower-global
%{_bindir}/adspower_global
%{_bindir}/adspower-global
%{_datadir}/applications/adspower_global.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%{_datadir}/icons/hicolor/*/apps/adspower_global.png

%changelog

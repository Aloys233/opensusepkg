#
# spec file for package termius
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

# Upstream APT index: https://deb.termius.com/dists/squeeze/main/binary-amd64/Packages

# Prebuilt Electron app: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# Prebuilt Electron binaries and native Node addons under /opt/Termius bundle
# private shared libraries (e.g. libvulkan.so.1, libffmpeg.so, OpenSSL 1.1,
# libcbor 0.8, libfido2, libssh2) loaded via $ORIGIN RPATH/RUNPATH.
# Exclude them from system-wide RPM Provides and automatic Requires.
%global __provides_exclude_from ^/opt/Termius/
%global __requires_exclude %{?__requires_exclude:%{__requires_exclude}|}^ld-linux.*\(GLIBC_PRIVATE\)|^libffmpeg\.so|^libcbor\.so\.0\.8|^libcrypto\.so\.1\.1|^libssl\.so\.1\.1|^libfido2\.so\.1|^libssh2\.so\.1

Name:           termius
Version:        10.4.1
Release:        0
Summary:        Cross-platform SSH, SFTP, and Mosh client
License:        Proprietary
URL:            https://termius.com/
Source0:        https://deb.termius.com/pool/main/t/termius-app/termius-app_%{version}_amd64.deb

ExclusiveArch:  x86_64
Provides:       termius-app = %{version}

BuildRequires:  binutils
BuildRequires:  tar
BuildRequires:  xz

# chrome-sandbox carries the setuid bit, so permissions must fix it up
PreReq:         permissions
# Upstream minimum glibc observed in termius-app binary
Requires:       glibc >= 2.25
# dlopen'd / runtime dependencies invisible to automatic ELF scanning
Requires:       Mesa-libGL1
Requires:       libX11-xcb1
Requires:       libXss1
Requires:       libXtst6
Requires:       libnotify4
Requires:       libxcb-dri3-0
Requires:       libxshmfence1
Requires:       xdg-utils

%description
Termius is a modern SSH, SFTP, Mosh, and Telnet client built for productivity.
It lets you organize hosts into groups and vaults, sync configurations across
devices, transfer files over SFTP, use port forwarding and snippets, and work
efficiently with multi-tab terminal sessions.

%prep
%setup -q -c -T
ar x %{SOURCE0}
tar -xf data.tar.*

%build
# prebuilt application repackaged from official upstream .deb

%install
mkdir -p %{buildroot}/opt/Termius %{buildroot}%{_bindir}
cp -a opt/Termius/. %{buildroot}/opt/Termius/

# Drop non-x86_64 native binaries bundled in minidump-parser to avoid
# cross-architecture RPM dependency pollution and rpmlint errors.
rm -f %{buildroot}/opt/Termius/resources/app.asar.unpacked/node_modules/@termius/minidump-parser/target/minidump-parser.darwin-*.node
rm -f %{buildroot}/opt/Termius/resources/app.asar.unpacked/node_modules/@termius/minidump-parser/target/minidump-parser.win32-*.node
rm -f %{buildroot}/opt/Termius/resources/app.asar.unpacked/node_modules/@termius/minidump-parser/target/minidump-parser.linux-arm64-*.node
# Drop detached .debug sidecars shipped alongside bundled native addons.
find %{buildroot}/opt/Termius -name '*.debug' -delete

ln -s /opt/Termius/termius-app %{buildroot}%{_bindir}/termius
ln -s /opt/Termius/termius-app %{buildroot}%{_bindir}/termius-app

# Chromium sandbox helper must be setuid root
chmod 4755 %{buildroot}/opt/Termius/chrome-sandbox
chmod 0755 %{buildroot}/opt/Termius/*.so*

# Desktop entry (normalize Categories for freedesktop/openSUSE validation)
install -Dm0644 usr/share/applications/termius-app.desktop %{buildroot}%{_datadir}/applications/termius-app.desktop
sed -i 's|^Categories=.*|Categories=Network;RemoteAccess;|' %{buildroot}%{_datadir}/applications/termius-app.desktop

# Multi-resolution hicolor icons from upstream .deb
for size in 16x16 24x24 32x32 48x48 64x64 128x128 256x256 512x512; do
    install -Dm0644 "usr/share/icons/hicolor/${size}/apps/termius-app.png" \
        "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/termius-app.png"
done

%post
%set_permissions /opt/Termius/chrome-sandbox

%verifyscript
%verify_permissions -e /opt/Termius/chrome-sandbox

%files
%license opt/Termius/LICENSE.electron.txt opt/Termius/LICENSES.chromium.html
/opt/Termius
%{_bindir}/termius
%{_bindir}/termius-app
%{_datadir}/applications/termius-app.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%{_datadir}/icons/hicolor/*/apps/termius-app.png

%changelog

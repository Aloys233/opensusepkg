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
%global __requires_exclude %{?__requires_exclude:%{__requires_exclude}|}^ld-linux.*\(GLIBC_PRIVATE\)|^libffmpeg\.so|^libvips-cpp\.so

Name:           adspower-global
Version:        8.12.17
Release:        0
Summary:        Antidetect browser for multi-account management
License:        Proprietary
Group:          Productivity/Networking/Web/Browsers
URL:            https://www.adspower.net/
Source0:        https://version-v2.adspower.net/software/linux-x64-global/%{version}/AdsPower-Global-%{version}-x64.deb

ExclusiveArch:  x86_64
Provides:       adspower = %{version}

BuildRequires:  binutils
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

%build
# Prebuilt application repackaged from official upstream Linux x64 .deb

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

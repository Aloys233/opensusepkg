#
# spec file for package lceda-pro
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

# Upstream client release history: https://prodocs.lceda.cn/cn/faq/client-version/

# Prebuilt Electron app: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# Prebuilt Electron binaries and bundled sqlite3 native addon under
# /opt/lceda-pro ship private shared libraries (e.g. libvulkan.so.1,
# libffmpeg.so, libEGL.so, libGLESv2.so, libvk_swiftshader.so) loaded via
# $ORIGIN RPATH/RUNPATH. Exclude them from system-wide RPM Provides and filter
# private symbols from automatic Requires.
%global __provides_exclude_from ^/opt/lceda-pro/
%global __requires_exclude %{?__requires_exclude:%{__requires_exclude}|}^ld-linux.*\(GLIBC_PRIVATE\)|^libffmpeg\.so

Name:           lceda-pro
Version:        4.1.128
Release:        0
Summary:        LCEDA Pro (嘉立创EDA专业版) PCB and schematic design desktop client
License:        Proprietary
URL:            https://pro.lceda.cn/
Source0:        https://image.lceda.cn/files/lceda-pro-linux-x64-%{version}.zip

ExclusiveArch:  x86_64
Provides:       jlceda-pro = %{version}

BuildRequires:  unzip

# chrome-sandbox carries the setuid bit, so permissions must verify/fix it up
PreReq:         permissions
# Upstream Electron runtime minimums
Requires:       glibc >= 2.28
Requires:       libstdc++6 >= 8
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
LCEDA Pro (嘉立创EDA专业版) is a full-featured electronic design automation
(EDA) desktop client for schematic capture, multi-layer PCB layout, circuit
simulation, 3D enclosure/panel design, and built-in CLI/MCP automation.

%prep
%setup -q -c

%build
# Prebuilt application repackaged from official upstream Linux x64 ZIP

%install
mkdir -p \
    %{buildroot}/opt/lceda-pro \
    %{buildroot}%{_bindir} \
    %{buildroot}%{_datadir}/applications \
    %{buildroot}%{_datadir}/mime/packages \
    licenses

# Collect upstream license documents into a clean directory for %%license
for lic in LCEDA-Distribution-License.txt LICENSE LICENSES.chromium.html; do
    if [ -f "lceda-pro/${lic}" ]; then
        cp -a "lceda-pro/${lic}" "licenses/${lic}"
    fi
done
for eula in lceda-pro/*EULA*.pdf; do
    if [ -f "${eula}" ]; then
        cp -a "${eula}" "licenses/LCEDA-EULA.pdf"
        break
    fi
done

# Install Electron application payload
cp -a lceda-pro/. %{buildroot}/opt/lceda-pro/

# Remove packaging-only templates, duplicated icon sources, and top-level
# license copies (installed under %%{_licensedir}/%%{name})
rm -rf %{buildroot}/opt/lceda-pro/icon
rm -f %{buildroot}/opt/lceda-pro/lceda-pro.dkt
rm -f %{buildroot}/opt/lceda-pro/LCEDA-Distribution-License.txt
rm -f %{buildroot}/opt/lceda-pro/LICENSE
rm -f %{buildroot}/opt/lceda-pro/LICENSES.chromium.html
rm -f %{buildroot}/opt/lceda-pro/*.pdf

# Normalize file permissions cleanly instead of upstream install.sh's chmod 777
find %{buildroot}/opt/lceda-pro -type d -exec chmod 0755 {} +
find %{buildroot}/opt/lceda-pro -type f -exec chmod 0644 {} +
find %{buildroot}/opt/lceda-pro -type f \( -name '*.so*' -o -name '*.node' \) -exec chmod 0755 {} +
chmod 0755 %{buildroot}/opt/lceda-pro/lceda-pro
chmod 0755 %{buildroot}/opt/lceda-pro/chrome_crashpad_handler
# Chromium sandbox helper must be setuid root (openSUSE standard)
chmod 4755 %{buildroot}/opt/lceda-pro/chrome-sandbox

# Direct symlink preserves built-in CLI (`lceda-pro --help`) and MCP server modes
ln -s /opt/lceda-pro/lceda-pro %{buildroot}%{_bindir}/lceda-pro

# Desktop entry: filename MUST be jlceda-pro.desktop to match the Wayland
# app_id (jlceda-pro) reported by the window on GNOME/KDE Plasma.
install -Dm0644 lceda-pro/lceda-pro.dkt %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i 's/\r$//' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i 's|^Exec=.*|Exec=lceda-pro --gtk-version=3 %f|' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i 's|^Icon=.*|Icon=lceda-pro|' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i 's|^Name\[en_US\]=.*|Name[en_US]=LCEDA Pro|' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i '/^Keywords=/ { /;$/! s/$/;/ }' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop
sed -i -e '$a\' %{buildroot}%{_datadir}/applications/jlceda-pro.desktop

# Shared MIME definitions for .eprj/.eprj2/.eprj3/.epro/.epro2 project files
install -Dm0644 lceda-pro.xml %{buildroot}%{_datadir}/mime/packages/lceda-pro.xml
sed -i 's/\r$//' %{buildroot}%{_datadir}/mime/packages/lceda-pro.xml

# Multi-resolution hicolor application icons and MIME-type icon symlinks
for size in 16x16 24x24 32x32 48x48 64x64 96x96 128x128 256x256 512x512; do
    if [ -f "lceda-pro/icon/icon_${size}.png" ]; then
        install -Dm0644 "lceda-pro/icon/icon_${size}.png" \
            "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/lceda-pro.png"
        mkdir -p "%{buildroot}%{_datadir}/icons/hicolor/${size}/mimetypes"
        for mime_icon in application-eprj application-eprj2 application-eprj3 application-epro application-epro2; do
            ln -s "../apps/lceda-pro.png" \
                "%{buildroot}%{_datadir}/icons/hicolor/${size}/mimetypes/${mime_icon}.png"
        done
    fi
done

%post
%set_permissions /opt/lceda-pro/chrome-sandbox

%verifyscript
%verify_permissions -e /opt/lceda-pro/chrome-sandbox

%files
%license licenses/*
/opt/lceda-pro
%{_bindir}/lceda-pro
%{_datadir}/applications/jlceda-pro.desktop
%dir %{_datadir}/mime
%dir %{_datadir}/mime/packages
%{_datadir}/mime/packages/lceda-pro.xml
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%dir %{_datadir}/icons/hicolor/*/mimetypes
%{_datadir}/icons/hicolor/*/apps/lceda-pro.png
%{_datadir}/icons/hicolor/*/mimetypes/application-eprj*.png
%{_datadir}/icons/hicolor/*/mimetypes/application-epro*.png

%changelog

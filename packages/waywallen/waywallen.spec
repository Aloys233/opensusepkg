#
# spec file for package waywallen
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

# Upstream GitHub releases: https://github.com/waywallen/waywallen/releases

# Prebuilt AppImage payload: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# The upstream AppImage bundles private shared libraries (Qt 6, FFmpeg, ICU,
# libjxl, libxml2, OpenSSL, libstdc++, etc.) and unused QML plugins under
# /opt/waywallen. Exclude /opt/waywallen from automatic RPM Provides/Requires
# generation and declare the real external system libraries explicitly below.
%global __provides_exclude_from ^/opt/waywallen/
%global __requires_exclude_from ^/opt/waywallen/

Name:           waywallen
Version:        0.6.3
Release:        0
Summary:        Dynamic wallpaper manager for Linux desktops
License:        MIT
URL:            https://github.com/waywallen/waywallen
Source0:        https://github.com/waywallen/waywallen/releases/download/v%{version}/waywallen-%{version}-x86_64.AppImage
Source1:        LICENSE

ExclusiveArch:  x86_64

# Upstream minimum glibc observed in bundled ELF binaries
Requires:       glibc >= 2.28
# External system shared libraries required by the AppImage runtime payload
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libGLX.so.0()(64bit)
Requires:       libICE.so.6()(64bit)
Requires:       libOpenGL.so.0()(64bit)
Requires:       libSM.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libdrm.so.2()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libgbm.so.1()(64bit)
Requires:       libharfbuzz.so.0()(64bit)
Requires:       libvulkan.so.1()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libz.so.1()(64bit)
# Desktop integration helpers
Requires:       hicolor-icon-theme
Requires:       xdg-utils

%description
Waywallen is a dynamic wallpaper solution for Linux desktops with local media
libraries, plugin-based discovery, and per-display controls. It supports
static images, videos, glTF models, playlists, multi-monitor canvases, and
includes bundled layer-shell and X11 display clients.

%prep
%setup -q -c -T
cp -p %{SOURCE0} waywallen.AppImage
chmod 0755 waywallen.AppImage
./waywallen.AppImage --appimage-extract >/dev/null
rm -f waywallen.AppImage
cp -p %{SOURCE1} LICENSE

%build
# Prebuilt application repackaged from official upstream AppImage

%install
mkdir -p %{buildroot}/opt/waywallen %{buildroot}%{_bindir}
cp -a squashfs-root/. %{buildroot}/opt/waywallen/

# Remove AppImage top-level symlinks and stray development headers/pkgconfig
rm -f %{buildroot}/opt/waywallen/org.waywallen.waywallen.desktop
rm -f %{buildroot}/opt/waywallen/org.waywallen.waywallen.svg
rm -rf %{buildroot}/opt/waywallen/usr/include
rm -rf %{buildroot}/opt/waywallen/usr/lib/pkgconfig

# Upstream squashfs directories extract with 0700 permissions; normalize so all
# users can read/execute the installed payload and shared libraries.
chmod -R a+rX %{buildroot}/opt/waywallen
find %{buildroot}/opt/waywallen/usr/lib -maxdepth 1 -name '*.so*' -exec chmod 0755 {} +

# Wrapper scripts replicating AppRun environment setup
cat > %{buildroot}%{_bindir}/waywallen <<'EOF'
#!/bin/sh
HERE="/opt/waywallen"
export LD_LIBRARY_PATH="$HERE/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QT_PLUGIN_PATH="$HERE/usr/plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
export QML2_IMPORT_PATH="$HERE/usr/qml${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}"
export QML_IMPORT_PATH="$QML2_IMPORT_PATH"
exec "$HERE/usr/bin/waywallen" "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/waywallen

cat > %{buildroot}%{_bindir}/waywallen-switch <<'EOF'
#!/bin/sh
HERE="/opt/waywallen"
export LD_LIBRARY_PATH="$HERE/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QT_PLUGIN_PATH="$HERE/usr/plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
export QML2_IMPORT_PATH="$HERE/usr/qml${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}"
export QML_IMPORT_PATH="$QML2_IMPORT_PATH"
exec "$HERE/usr/bin/waywallen-switch" "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/waywallen-switch

# Desktop integration files
install -Dm0644 squashfs-root/usr/share/applications/org.waywallen.waywallen.desktop \
    %{buildroot}%{_datadir}/applications/org.waywallen.waywallen.desktop
install -Dm0644 squashfs-root/usr/share/icons/hicolor/scalable/apps/org.waywallen.waywallen.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.waywallen.waywallen.svg
install -Dm0644 squashfs-root/usr/share/metainfo/org.waywallen.waywallen.metainfo.xml \
    %{buildroot}%{_datadir}/metainfo/org.waywallen.waywallen.metainfo.xml

%files
%license LICENSE
/opt/waywallen
%{_bindir}/waywallen
%{_bindir}/waywallen-switch
%{_datadir}/applications/org.waywallen.waywallen.desktop
%dir %{_datadir}/metainfo
%{_datadir}/metainfo/org.waywallen.waywallen.metainfo.xml
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_datadir}/icons/hicolor/scalable/apps/org.waywallen.waywallen.svg

%changelog

#
# spec file for package osu-lazer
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

# Upstream GitHub releases: https://github.com/ppy/osu/releases

# Prebuilt AppImage payload: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# The upstream AppImage bundles a self-contained .NET 10 runtime and private
# native libraries (SDL2/SDL3, BASS, FFmpeg, CoreCLR, Realm, SQLite, Veldrid)
# under /opt/osu-lazer. CoreCLR's optional libcoreclrtraceptprovider.so also
# links against legacy liblttng-ust.so.0. Exclude /opt/osu-lazer from automatic
# RPM Provides/Requires generation and declare real runtime dependencies below.
%global __provides_exclude_from ^/opt/osu-lazer/
%global __requires_exclude_from ^/opt/osu-lazer/

Name:           osu-lazer
Version:        2026.1223.1
Release:        0
Summary:        Free-to-win rhythm game (osu!lazer)
License:        MIT AND CC-BY-NC-4.0 AND SUSE-NonFree
Group:          Amusements/Games/Other
URL:            https://osu.ppy.sh/
Source0:        https://github.com/ppy/osu/releases/download/%{version}-lazer/osu.AppImage
Source1:        %{name}.xml
Source2:        LICENSE

ExclusiveArch:  x86_64
Provides:       osu = %{version}
Provides:       osu-lazer-bin = %{version}

# Upstream minimum glibc observed in bundled ELF binaries
Requires:       glibc >= 2.34
Requires:       libgcc_s.so.1()(64bit)
Requires:       libstdc++.so.6()(64bit)
# .NET runtime dlopen'd system libraries (globalization, crypto, compression)
Requires:       libcrypto.so.3()(64bit)
Requires:       libicu
Requires:       libssl.so.3()(64bit)
Requires:       libz.so.1()(64bit)
# Graphics, windowing, audio, input and desktop integration (dlopen'd by SDL/BASS)
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libXcursor.so.1()(64bit)
Requires:       libXext.so.6()(64bit)
Requires:       libXfixes.so.3()(64bit)
Requires:       libXi.so.6()(64bit)
Requires:       libXrandr.so.2()(64bit)
Requires:       libasound.so.2()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libudev.so.1()(64bit)
Requires:       libvulkan.so.1()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       shared-mime-info
Requires:       xdg-utils
Recommends:     libpulse.so.0()(64bit)

%description
osu! is a free-to-win rhythm game where rhythm is just a *click* away!
This package repackages the official upstream osu!(lazer) AppImage for
score submission and multiplayer on Linux.

%prep
%setup -q -c -T
cp -p %{SOURCE0} osu.AppImage
chmod 0755 osu.AppImage
./osu.AppImage --appimage-extract >/dev/null
rm -f osu.AppImage
cp -p %{SOURCE2} LICENSE

%build
# Prebuilt application repackaged from official upstream AppImage

%install
mkdir -p \
    %{buildroot}/opt/osu-lazer \
    %{buildroot}%{_bindir} \
    %{buildroot}%{_datadir}/applications \
    %{buildroot}%{_datadir}/mime/packages

# Install self-contained .NET payload
cp -a squashfs-root/usr/bin/. %{buildroot}/opt/osu-lazer/

# Normalize extracted file permissions
find %{buildroot}/opt/osu-lazer -type d -exec chmod 0755 {} +
find %{buildroot}/opt/osu-lazer -type f -exec chmod 0644 {} +
find %{buildroot}/opt/osu-lazer -type f -name '*.so*' -exec chmod 0755 {} +
chmod 0755 "%{buildroot}/opt/osu-lazer/osu!"
if [ -f %{buildroot}/opt/osu-lazer/UpdateNix ]; then
    chmod 0755 %{buildroot}/opt/osu-lazer/UpdateNix
fi

# Launcher wrapper disables in-place AppImage self-updating so updates are
# managed cleanly by zypper/OBS.
cat > "%{buildroot}%{_bindir}/osu!" <<'EOF'
#!/bin/sh
export OSU_EXTERNAL_UPDATE_PROVIDER=1
exec "/opt/osu-lazer/osu!" "$@"
EOF
chmod 0755 "%{buildroot}%{_bindir}/osu!"
ln -s "osu!" %{buildroot}%{_bindir}/osu-lazer

# Desktop integration entry
install -Dm0644 "squashfs-root/osu!.desktop" "%{buildroot}%{_datadir}/applications/osu!.desktop"
sed -i '/^X-AppImage-Version=/d' "%{buildroot}%{_datadir}/applications/osu!.desktop"

# Shared MIME definitions for .osz/.osk/.osu/.osb/.osr files
install -Dm0644 %{SOURCE1} %{buildroot}%{_datadir}/mime/packages/%{name}.xml

# Multi-resolution hicolor application icons
for size in 64x64 128x128 256x256 512x512 1024x1024; do
    if [ -f "squashfs-root/usr/share/icons/hicolor/${size}/apps/osu.png" ]; then
        install -Dm0644 "squashfs-root/usr/share/icons/hicolor/${size}/apps/osu.png" \
            "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/osu.png"
    fi
done

%files
%license LICENSE
/opt/osu-lazer
%{_bindir}/osu!
%{_bindir}/osu-lazer
%{_datadir}/applications/osu!.desktop
%dir %{_datadir}/mime
%dir %{_datadir}/mime/packages
%{_datadir}/mime/packages/%{name}.xml
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%{_datadir}/icons/hicolor/*/apps/osu.png

%changelog

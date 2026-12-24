#
# spec file for package uuyc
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

# Upstream install script: https://uuyc.163.com/install.sh
# Upstream package version format: <version>-<deb_release>
%global deb_release 1

# Prebuilt proprietary application: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# Upstream bundles private shared libraries (Qt 5, OpenSSL 1.1, libcurl,
# libstdc++, ICU 60, PipeWire, FUSE 3, protobuf, fmt, etc.) under /opt/uuyc/lib
# loaded via $ORIGIN RPATH/RUNPATH. Exclude /opt/uuyc from automatic RPM
# Provides/Requires generation and declare real external system dependencies
# explicitly below.
%global __provides_exclude_from ^/opt/uuyc/
%global __requires_exclude_from ^/opt/uuyc/

Name:           uuyc
Version:        4.50.0.7156
Release:        0
Summary:        NetEase UU Remote (网易UU远程) remote desktop client and host service
License:        Proprietary
URL:            https://uuyc.163.com/
Source0:        https://api.nrd.nie.163.com/api/v1/release/dl/8?channel=gwqd#/nrd-uuyc_%{version}-%{deb_release}_amd64.deb
Source1:        uuyc-tmpfiles.conf

ExclusiveArch:  x86_64

BuildRequires:  ImageMagick
BuildRequires:  binutils
BuildRequires:  python3-base
BuildRequires:  systemd-rpm-macros
BuildRequires:  tar
BuildRequires:  zstd

# fusermount3 carries the setuid bit, so permissions must verify/fix it up
PreReq:         permissions
%{?systemd_requires}

# Upstream minimum glibc observed in bundled ELF binaries
Requires:       glibc >= 2.27
# Runtime tools and desktop integration helpers
Requires:       bubblewrap
Requires:       ca-certificates
Requires:       ca-certificates-mozilla
Requires:       curl
Requires:       fontconfig
Requires:       glib2-tools
Requires:       python3
Requires:       xdg-utils
Requires:       xkeyboard-config
# External system shared libraries required by /opt/uuyc binaries and plugins
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libGLX.so.0()(64bit)
Requires:       libICE.so.6()(64bit)
Requires:       libSM.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libXRes.so.1()(64bit)
Requires:       libXext.so.6()(64bit)
Requires:       libXfixes.so.3()(64bit)
Requires:       libXi.so.6()(64bit)
Requires:       libXrandr.so.2()(64bit)
Requires:       libXrender.so.1()(64bit)
Requires:       libXtst.so.6()(64bit)
Requires:       libatomic.so.1()(64bit)
Requires:       libcairo.so.2()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libdrm.so.2()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libgio-2.0.so.0()(64bit)
Requires:       libglib-2.0.so.0()(64bit)
Requires:       libgobject-2.0.so.0()(64bit)
Requires:       libgthread-2.0.so.0()(64bit)
Requires:       libjpeg.so.8()(64bit)
Requires:       liblzma.so.5()(64bit)
Requires:       libpng16.so.16()(64bit)
Requires:       libpulse.so.0()(64bit)
Requires:       libudev.so.1()(64bit)
Requires:       libvulkan.so.1()(64bit)
Requires:       libwebkit2gtk-4.1.so.0()(64bit)
Requires:       libxcb-composite.so.0()(64bit)
Requires:       libxcb-damage.so.0()(64bit)
Requires:       libxcb-glx.so.0()(64bit)
Requires:       libxcb-icccm.so.4()(64bit)
Requires:       libxcb-image.so.0()(64bit)
Requires:       libxcb-keysyms.so.1()(64bit)
Requires:       libxcb-randr.so.0()(64bit)
Requires:       libxcb-render-util.so.0()(64bit)
Requires:       libxcb-render.so.0()(64bit)
Requires:       libxcb-shape.so.0()(64bit)
Requires:       libxcb-shm.so.0()(64bit)
Requires:       libxcb-sync.so.1()(64bit)
Requires:       libxcb-util.so.1()(64bit)
Requires:       libxcb-xfixes.so.0()(64bit)
Requires:       libxcb-xinerama.so.0()(64bit)
Requires:       libxcb-xkb.so.1()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libzstd.so.1()(64bit)
# Optional hardware acceleration / audio backends loaded via dlopen
Recommends:     libasound.so.2()(64bit)
Recommends:     libva.so.2()(64bit)

%description
NetEase UU Remote (网易UU远程) is a low-latency remote desktop client and
host service for Linux. It provides remote control, file transfer, terminal
access, and Wayland/X11 desktop integration via the uuyc GUI client, CLI,
and systemd host supervisor service.

%prep
%setup -q -c -T
ar x %{SOURCE0}
mkdir -p control payload
tar -xf control.tar.* -C control
# Validate upstream deb metadata (mirroring official install.sh checks)
grep -qx 'Package: uuyc' control/control
grep -qx 'Architecture: amd64' control/control
tar --no-same-owner --no-same-permissions -xf data.tar.* -C payload

%build
# Prebuilt application repackaged from official upstream .deb

%install
mkdir -p \
    %{buildroot}/opt/uuyc \
    %{buildroot}%{_bindir} \
    %{buildroot}%{_prefix}/lib/uuyc \
    %{buildroot}%{_unitdir} \
    %{buildroot}%{_userunitdir} \
    %{buildroot}%{_tmpfilesdir} \
    %{buildroot}%{_datadir}/applications \
    %{buildroot}%{_datadir}/icons/hicolor/256x256/apps

cp -a payload/opt/uuyc/. %{buildroot}/opt/uuyc/
cp -a payload/usr/lib/uuyc/. %{buildroot}%{_prefix}/lib/uuyc/

# Normalize permissions on bundled shared libraries and helpers
find %{buildroot}/opt/uuyc/lib -type f -name '*.so*' -exec chmod 0755 {} +
find %{buildroot}/opt/uuyc/plugins -type f -name '*.so*' -exec chmod 0755 {} +
# FUSE3 mount helper requires setuid root as shipped upstream
chmod 4755 %{buildroot}/opt/uuyc/libexec/fusermount3
# Invoked explicitly via /usr/bin/python3; lacks a shebang line
chmod 0644 %{buildroot}%{_prefix}/lib/uuyc/gnome_drag_monitor.py

# Adapt GNOME drag-monitor helper from Debian dpkg-query to openSUSE rpm
python3 - <<'PY' %{buildroot}%{_prefix}/lib/uuyc/gnome_drag_monitor.py
import pathlib, sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old_query = '["/usr/bin/dpkg-query", "-W", "-f=${Version}", "gnome-shell"]'
new_query = '["/usr/bin/rpm", "-q", "--qf", "%%{VERSION}", "gnome-shell"]'
if old_query not in text:
    raise SystemExit("Failed to find dpkg-query call in gnome_drag_monitor.py")
text = text.replace(old_query, new_query, 1)
text = text.replace('(?:-[0-9A-Za-z.+~:]+)?$', '(?:[-+~][0-9A-Za-z.+~:]+)?$')
path.write_text(text, encoding="utf-8")
PY

# Systemd system & user units (install under %%{_unitdir} / %%{_userunitdir})
install -Dm0644 payload/lib/systemd/system/uuyc.service %{buildroot}%{_unitdir}/uuyc.service
install -Dm0644 payload/lib/systemd/system/uuyc.socket %{buildroot}%{_unitdir}/uuyc.socket
install -Dm0644 payload/usr/lib/systemd/user/uuyc-upgrade-progress@.service \
    %{buildroot}%{_userunitdir}/uuyc-upgrade-progress@.service
sed -i 's/\r$//' \
    %{buildroot}%{_unitdir}/uuyc.service \
    %{buildroot}%{_unitdir}/uuyc.socket \
    %{buildroot}%{_userunitdir}/uuyc-upgrade-progress@.service

# Point bundled libcurl/OpenSSL at openSUSE CA bundle and bundled terminfo
sed -i '/^Environment=SPA_PLUGIN_DIR=/a\
Environment=TERMINFO_DIRS=/opt/uuyc/share/terminfo\
Environment=SSL_CERT_FILE=/etc/ssl/ca-bundle.pem\
Environment=SSL_CERT_DIR=/etc/ssl/certs\
Environment=CURL_CA_BUNDLE=/etc/ssl/ca-bundle.pem' %{buildroot}%{_unitdir}/uuyc.service

# Propagate openSUSE CA paths and Wayland xcb fallback in desktop session launcher
python3 - <<'PY' %{buildroot}%{_prefix}/lib/uuyc/uuyc-gui-session-start
import pathlib, sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
anchor = "    --setenv=QT_QPA_PLATFORMTHEME=xdgdesktopportal\n"
replacement = (
    "    --setenv=QT_QPA_PLATFORMTHEME=xdgdesktopportal \\\n"
    "    --setenv=QT_QPA_PLATFORM=xcb \\\n"
    "    --setenv=TERMINFO_DIRS=/opt/uuyc/share/terminfo \\\n"
    "    --setenv=SSL_CERT_FILE=/etc/ssl/ca-bundle.pem \\\n"
    "    --setenv=SSL_CERT_DIR=/etc/ssl/certs \\\n"
    "    --setenv=CURL_CA_BUNDLE=/etc/ssl/ca-bundle.pem\n"
)
if anchor not in text:
    raise SystemExit("Failed to locate --setenv anchor in uuyc-gui-session-start")
path.write_text(text.replace(anchor, replacement, 1), encoding="utf-8")
PY

# tmpfiles.d rules for /var/lib/Netease/uuyc and /opt/uuyc/log/*
install -Dm0644 %{SOURCE1} %{buildroot}%{_tmpfilesdir}/uuyc.conf

# Client and CLI wrapper scripts (with openSUSE CA paths & Wayland xcb fallback)
cat > %{buildroot}%{_bindir}/uuyc <<'EOF'
#!/bin/sh
unset LD_LIBRARY_PATH
export QT_PLUGIN_PATH=/opt/uuyc/plugins
export QT_QPA_PLATFORMTHEME="${QT_QPA_PLATFORMTHEME:-xdgdesktopportal}"
export PIPEWIRE_MODULE_DIR=/opt/uuyc/lib/pipewire-0.3
export PIPEWIRE_CONFIG_PREFIX=/opt/uuyc/share/pipewire
export SPA_PLUGIN_DIR=/opt/uuyc/lib/spa-0.2
export TERMINFO_DIRS=/opt/uuyc/share/terminfo
export SSL_CERT_FILE="${SSL_CERT_FILE:-/etc/ssl/ca-bundle.pem}"
export SSL_CERT_DIR="${SSL_CERT_DIR:-/etc/ssl/certs}"
export CURL_CA_BUNDLE="${CURL_CA_BUNDLE:-/etc/ssl/ca-bundle.pem}"
# Bundled Qt5 does not ship a wayland QPA plugin; fall back to xcb (XWayland).
case "${QT_QPA_PLATFORM:-}" in
    ""|wayland*) export QT_QPA_PLATFORM="xcb" ;;
esac
if { [ -z "${QT_IM_MODULE:-}" ] || [ "${QT_IM_MODULE:-}" = "xim" ]; } \
   && pgrep -u "$(id -u)" -x ibus-daemon >/dev/null 2>&1; then
    export QT_IM_MODULE=ibus
fi
cd /opt/uuyc/bin || exit 1
exec ./uuyc "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/uuyc

cat > %{buildroot}%{_bindir}/uuyc-cli <<'EOF'
#!/bin/sh
unset LD_LIBRARY_PATH
export TERMINFO_DIRS=/opt/uuyc/share/terminfo
export SSL_CERT_FILE="${SSL_CERT_FILE:-/etc/ssl/ca-bundle.pem}"
export SSL_CERT_DIR="${SSL_CERT_DIR:-/etc/ssl/certs}"
export CURL_CA_BUNDLE="${CURL_CA_BUNDLE:-/etc/ssl/ca-bundle.pem}"
cd /opt/uuyc/bin || exit 1
exec ./uuyc-cli "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/uuyc-cli

# Keep original .ico and generate multi-resolution hicolor PNG icons
install -Dm0644 payload/usr/share/icons/hicolor/256x256/apps/uuyc.ico \
    %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/uuyc.ico
IM_CMD="$(command -v magick || command -v convert)"
"${IM_CMD}" "payload/usr/share/icons/hicolor/256x256/apps/uuyc.ico[0]" \
    "%{buildroot}%{_datadir}/icons/hicolor/256x256/apps/uuyc.png"
for size in 16 24 32 48 64 128; do
    mkdir -p "%{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps"
    "${IM_CMD}" "%{buildroot}%{_datadir}/icons/hicolor/256x256/apps/uuyc.png" \
        -resize "${size}x${size}" \
        "%{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/uuyc.png"
done

# Desktop entry (use themed icon name so Plasma/GNOME pick PNG cleanly)
install -Dm0644 payload/usr/share/applications/uuyc.desktop \
    %{buildroot}%{_datadir}/applications/uuyc.desktop
sed -i 's|^Icon=.*|Icon=uuyc|' %{buildroot}%{_datadir}/applications/uuyc.desktop

%pre
%service_add_pre uuyc.socket uuyc.service

%post
%set_permissions /opt/uuyc/libexec/fusermount3
%tmpfiles_create %{_tmpfilesdir}/uuyc.conf
if [ -x /usr/bin/systemd-tmpfiles ]; then
    /usr/bin/systemd-tmpfiles --create %{_tmpfilesdir}/uuyc.conf >/dev/null 2>&1 || :
fi
/usr/bin/python3 /usr/lib/uuyc/gnome_drag_monitor.py install >/dev/null 2>&1 || :
if [ -x /usr/lib/uuyc/webview-apparmor ]; then
    /usr/lib/uuyc/webview-apparmor configure >/dev/null 2>&1 || :
fi
%service_add_post uuyc.socket uuyc.service
# Enable and start the supervisor socket/service on initial install so the
# desktop client works out of the box (upgrades preserve admin choice).
if [ "$1" -eq 1 ] && [ -d /run/systemd/system ]; then
    systemctl enable --now uuyc.socket uuyc.service >/dev/null 2>&1 || :
fi

%preun
%service_del_preun uuyc.socket uuyc.service
if [ "$1" -eq 0 ]; then
    /usr/bin/python3 /usr/lib/uuyc/gnome_drag_monitor.py remove >/dev/null 2>&1 || :
    if [ -x /usr/lib/uuyc/webview-apparmor ]; then
        /usr/lib/uuyc/webview-apparmor remove >/dev/null 2>&1 || :
    fi
fi

%postun
%service_del_postun uuyc.socket uuyc.service

%verifyscript
%verify_permissions -e /opt/uuyc/libexec/fusermount3

%files
%license payload/opt/uuyc/bin/licenses.txt payload/opt/uuyc/bin/QtLGPL3License.txt
/opt/uuyc
%{_bindir}/uuyc
%{_bindir}/uuyc-cli
%{_prefix}/lib/uuyc
%{_unitdir}/uuyc.service
%{_unitdir}/uuyc.socket
%{_userunitdir}/uuyc-upgrade-progress@.service
%{_tmpfilesdir}/uuyc.conf
%{_datadir}/applications/uuyc.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%{_datadir}/icons/hicolor/256x256/apps/uuyc.ico
%{_datadir}/icons/hicolor/*/apps/uuyc.png

%changelog

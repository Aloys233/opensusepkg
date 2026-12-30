#
# spec file for package mailx-desktop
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

# Upstream GitHub releases: https://github.com/GuqierMcl/MailX/releases

# Prebuilt upstream binaries: redistribute unmodified per upstream TRADEMARKS.md,
# never strip or generate debuginfo from them.
%global debug_package %{nil}
%global __strip /bin/true

Name:           mailx-desktop
Version:        0.9.15
Release:        0
Summary:        Local-first, AI-native desktop email client
License:        Apache-2.0
Group:          Productivity/Networking/Email/Clients
URL:            https://mailxapp.com/
Source0:        https://github.com/GuqierMcl/MailX/releases/download/v%{version}/MailX_%{version}_linux-x64.rpm
Source1:        LICENSE
Source2:        NOTICE

ExclusiveArch:  x86_64
# Match upstream Tauri RPM package name without conflicting with POSIX mailx
Provides:       mail-x = %{version}

BuildRequires:  cpio

# Runtime helpers and TLS trust store not captured by ELF dependency scanning
Requires:       ca-certificates
Requires:       ca-certificates-mozilla
Requires:       xdg-utils
# Optional system tray indicator library loaded via dlopen by Tauri
Recommends:     libayatana-appindicator3.so.1()(64bit)

%description
MailX is a local-first, AI-native desktop email client built on a Rust core
and the system WebKitGTK WebView. It unifies multiple IMAP, SMTP, and POP3
mailboxes into one interface with local full-text search, built-in AI
assistance, in-place translation, OpenPGP support, and a bundled local MCP
server (mailx-mcp).

This package repackages the unmodified official upstream Linux x64 release
for openSUSE (named mailx-desktop to avoid conflicting with the system mailx
command-line package).

%prep
%setup -q -c -T
rpm2cpio %{SOURCE0} | cpio -idmu --quiet
cp -p %{SOURCE1} LICENSE
cp -p %{SOURCE2} NOTICE

%build
# Prebuilt application repackaged from official upstream Linux x64 RPM

%install
# Install main Tauri desktop binary and colocated MCP sidecar binary
install -Dm0755 usr/bin/mailx-desktop %{buildroot}%{_bindir}/mailx-desktop
install -Dm0755 usr/bin/mailx-mcp %{buildroot}%{_bindir}/mailx-mcp

# Desktop integration entry (preserve StartupWMClass=mailx-desktop and mailto: handler)
install -Dm0644 usr/share/applications/MailX.desktop \
    %{buildroot}%{_datadir}/applications/MailX.desktop
sed -i 's|^Categories=Office;$|Categories=Network;Email;|' \
    %{buildroot}%{_datadir}/applications/MailX.desktop

# Multi-resolution hicolor icons
for size in 32x32 128x128 512x512; do
    if [ -f "usr/share/icons/hicolor/${size}/apps/mailx-desktop.png" ]; then
        install -Dm0644 "usr/share/icons/hicolor/${size}/apps/mailx-desktop.png" \
            "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/mailx-desktop.png"
    fi
done
# Upstream Tauri bundler places the 256x256 PNG under 256x256@2; install it in
# the standard 256x256 hicolor directory while tolerating a future upstream fix.
if [ -f "usr/share/icons/hicolor/256x256/apps/mailx-desktop.png" ]; then
    install -Dm0644 "usr/share/icons/hicolor/256x256/apps/mailx-desktop.png" \
        "%{buildroot}%{_datadir}/icons/hicolor/256x256/apps/mailx-desktop.png"
elif [ -f "usr/share/icons/hicolor/256x256@2/apps/mailx-desktop.png" ]; then
    install -Dm0644 "usr/share/icons/hicolor/256x256@2/apps/mailx-desktop.png" \
        "%{buildroot}%{_datadir}/icons/hicolor/256x256/apps/mailx-desktop.png"
fi

%files
%license LICENSE NOTICE
%{_bindir}/mailx-desktop
%{_bindir}/mailx-mcp
%{_datadir}/applications/MailX.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/*
%dir %{_datadir}/icons/hicolor/*/apps
%{_datadir}/icons/hicolor/*/apps/mailx-desktop.png

%changelog

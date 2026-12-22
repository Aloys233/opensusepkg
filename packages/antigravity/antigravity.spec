#
# spec file for package antigravity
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

# Upstream release ids: https://antigravity-hub-auto-updater-974169037036.us-central1.run.app/releases
%global build_id 5263520628080640

# Prebuilt, signed Electron app: never strip or generate debuginfo from it.
%global debug_package %{nil}
%global __strip /bin/true

# Prebuilt Electron binaries reference ld.so's GLIBC_PRIVATE symbols (which
# glibc never provides) and bundled private libs under /opt/antigravity
# (which must not be advertised as system-wide Provides, e.g. libvulkan.so.1).
%global __provides_exclude_from ^/opt/antigravity/
%global __requires_exclude %{?__requires_exclude:%{__requires_exclude}|}^ld-linux.*\(GLIBC_PRIVATE\)|^libffmpeg\.so

Name:           antigravity
Version:        2.43.0
Release:        0
Summary:        Experience liftoff with the next-gen agent platform
License:        Proprietary
URL:            https://antigravity.google/
Source0:        https://storage.googleapis.com/antigravity-public/antigravity-hub/%{version}-%{build_id}/linux-x64/Antigravity.tar.gz
Source1:        antigravity.png

ExclusiveArch:  x86_64
Provides:       antigravity-app = %{version}

# chrome-sandbox carries the setuid bit, so permissions must fix it up
PreReq:         permissions
# Upstream minimums: glibc 2.28, GLIBCXX 3.4.25 (GCC 8.1)
Requires:       glibc >= 2.28
Requires:       libstdc++6 >= 8
# dlopen'd at runtime, invisible to automatic dependency generation
Requires:       Mesa-libGL1
Requires:       libX11-xcb1
Requires:       libxcb-dri3-0
Requires:       libxshmfence1
Requires:       xdg-utils

%description
Your command center to manage multiple local agents in parallel. Group
conversations into Projects, operate across multiple workspaces, and
automate routine tasks with scheduled messages.

%prep
%autosetup -n Antigravity-x64

%build
# prebuilt application, nothing to build

%install
mkdir -p %{buildroot}/opt/antigravity %{buildroot}%{_bindir}
cp -a . %{buildroot}/opt/antigravity/
ln -s /opt/antigravity/antigravity-app %{buildroot}%{_bindir}/antigravity
ln -s /opt/antigravity/antigravity-app %{buildroot}%{_bindir}/antigravity-app
# Chromium sandbox helper must be setuid root, as shipped in upstream deb/rpm
chmod 4755 %{buildroot}/opt/antigravity/chrome-sandbox
chmod 0755 %{buildroot}/opt/antigravity/*.so*

install -Dm0644 %{SOURCE1} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/antigravity.png
mkdir -p %{buildroot}%{_datadir}/applications
cat > %{buildroot}%{_datadir}/applications/antigravity-app.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Antigravity
GenericName=AI Development Environment
Comment=Experience liftoff with the next-gen agent platform
Exec=antigravity-app %F
Icon=antigravity
Terminal=false
StartupNotify=true
StartupWMClass=Antigravity
Categories=Development;IDE;
Keywords=antigravity;ai;agent;ide;
EOF

%post
%set_permissions /opt/antigravity/chrome-sandbox

%verifyscript
%verify_permissions -e /opt/antigravity/chrome-sandbox

%files
%license LICENSE.electron.txt LICENSES.chromium.html
/opt/antigravity
%{_bindir}/antigravity
%{_bindir}/antigravity-app
%{_datadir}/applications/antigravity-app.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/512x512
%dir %{_datadir}/icons/hicolor/512x512/apps
%{_datadir}/icons/hicolor/512x512/apps/antigravity.png

%changelog

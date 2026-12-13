#
# spec file for package waywallen-display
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

# Upstream GitHub releases: https://github.com/waywallen/waywallen-display/releases

# Prebuilt upstream binaries/plugins: never strip or generate debuginfo.
%global debug_package %{nil}
%global __strip /bin/true

# Keep embedded QML and GObject/GI helper libraries private to their extension
# directories so they are not advertised as system-wide RPM Provides.
%global __provides_exclude_from ^%{_datadir}/(plasma/wallpapers|gnome-shell/extensions)/

Name:           waywallen-display
Version:        0.4.10
Release:        0
Summary:        Desktop shell display backends for Waywallen
License:        MIT
URL:            https://github.com/waywallen/waywallen-display
Source0:        https://github.com/waywallen/waywallen-display/releases/download/v%{version}/waywallen-kde-%{version}-x86_64.zip
Source1:        https://github.com/waywallen/waywallen-display/releases/download/v%{version}/waywallen-gnome-%{version}-x86_64.zip
Source2:        https://github.com/waywallen/waywallen-display/releases/download/v%{version}/waywallen-layer-shell-%{version}-x86_64.tar.gz
Source3:        https://github.com/waywallen/waywallen-display/releases/download/v%{version}/waywallen-x11-%{version}-x86_64.tar.gz
Source4:        LICENSE

ExclusiveArch:  x86_64

BuildRequires:  tar
BuildRequires:  unzip

%description
Desktop integration backends for the Waywallen dynamic wallpaper daemon,
enabling zero-copy GPU frame sharing via DMA-BUF across KDE Plasma 6,
GNOME Shell, Wayland layer-shell compositors, and X11 desktops.

%package -n waywallen-kde
Summary:        KDE Plasma 6 wallpaper plugin for Waywallen
Enhances:       waywallen
Supplements:    (waywallen and plasma6-workspace)

%description -n waywallen-kde
KDE Plasma 6 wallpaper plugin (org.waywallen.kde) with embedded Qt 6 QML
display bridge for rendering Waywallen dynamic wallpapers inside Plasma.

%package -n waywallen-gnome
Summary:        GNOME Shell extension for Waywallen
Enhances:       waywallen
Supplements:    (waywallen and gnome-shell)

%description -n waywallen-gnome
GNOME Shell 48-51 extension (org.waywallen.gnome@waywallen.io) with embedded
GTK 4 / GObject display helper for rendering Waywallen dynamic wallpapers on
GNOME.

%package -n waywallen-layer-shell
Summary:        Wayland layer-shell display client for Waywallen
Enhances:       waywallen

%description -n waywallen-layer-shell
Standalone Wayland zwlr_layer_shell_v1 display client for Waywallen on
compositors such as Hyprland, Sway, Niri, Wayfire, and COSMIC.

%package -n waywallen-x11
Summary:        X11 display client for Waywallen
Enhances:       waywallen

%description -n waywallen-x11
Standalone X11 display client for Waywallen on X11 desktops such as MATE,
Cinnamon, and Xfce.

%prep
%setup -q -c -T
mkdir -p kde gnome layer-shell x11
unzip -q %{SOURCE0} -d kde
unzip -q %{SOURCE1} -d gnome
tar -xzf %{SOURCE2} -C layer-shell
tar -xzf %{SOURCE3} -C x11
cp -p %{SOURCE4} LICENSE

%build
# Prebuilt binaries and extensions repackaged from official upstream releases

%install
# KDE Plasma 6 wallpaper plugin
install -d %{buildroot}%{_datadir}/plasma/wallpapers/org.waywallen.kde
cp -a kde/org.waywallen.kde/. %{buildroot}%{_datadir}/plasma/wallpapers/org.waywallen.kde/
find %{buildroot}%{_datadir}/plasma/wallpapers/org.waywallen.kde -type d -exec chmod 0755 {} +
find %{buildroot}%{_datadir}/plasma/wallpapers/org.waywallen.kde -type f -exec chmod 0644 {} +
find %{buildroot}%{_datadir}/plasma/wallpapers/org.waywallen.kde -name '*.so*' -exec chmod 0755 {} +

# GNOME Shell extension
install -d %{buildroot}%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io
cp -a gnome/. %{buildroot}%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io/
find %{buildroot}%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io -type d -exec chmod 0755 {} +
find %{buildroot}%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io -type f -exec chmod 0644 {} +
find %{buildroot}%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io -name '*.so*' -exec chmod 0755 {} +

# Wayland layer-shell client and locale catalogs
ls_dir="$(echo layer-shell/waywallen-layer-shell-*)"
install -Dm0755 "${ls_dir}/waywallen-layer-shell" %{buildroot}%{_bindir}/waywallen-layer-shell
if [ -d "${ls_dir}/share/locale" ]; then
    install -d %{buildroot}%{_datadir}/locale
    cp -a "${ls_dir}/share/locale/." %{buildroot}%{_datadir}/locale/
    find %{buildroot}%{_datadir}/locale -type d -exec chmod 0755 {} +
    find %{buildroot}%{_datadir}/locale -type f -exec chmod 0644 {} +
fi
%find_lang waywallen-layer-shell

# X11 client
x11_dir="$(echo x11/waywallen-x11-*)"
install -Dm0755 "${x11_dir}/waywallen-x11" %{buildroot}%{_bindir}/waywallen-x11

%files -n waywallen-kde
%license LICENSE
%dir %{_datadir}/plasma
%dir %{_datadir}/plasma/wallpapers
%{_datadir}/plasma/wallpapers/org.waywallen.kde

%files -n waywallen-gnome
%license LICENSE
%dir %{_datadir}/gnome-shell
%dir %{_datadir}/gnome-shell/extensions
%{_datadir}/gnome-shell/extensions/org.waywallen.gnome@waywallen.io

%files -n waywallen-layer-shell -f waywallen-layer-shell.lang
%license LICENSE
%{_bindir}/waywallen-layer-shell

%files -n waywallen-x11
%license LICENSE
%{_bindir}/waywallen-x11

%changelog

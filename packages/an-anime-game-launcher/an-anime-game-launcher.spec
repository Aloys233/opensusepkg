#
# spec file for package an-anime-game-launcher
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

# Upstream GitHub releases: https://github.com/an-anime-team/an-anime-game-launcher/releases

Name:           an-anime-game-launcher
Version:        3.19.8
Release:        0
Summary:        Anime game launcher with telemetry disabled and auto-patching
License:        GPL-3.0-only
Group:          Amusements/Games/Other
URL:            https://github.com/an-anime-team/an-anime-game-launcher
Source0:        https://github.com/an-anime-team/an-anime-game-launcher/archive/refs/tags/%{version}.tar.gz
Source1:        vendor.tar.zst
Source2:        %{name}.desktop
Source3:        icon.png

BuildRequires:  cargo
BuildRequires:  cargo-packaging
BuildRequires:  cmake
BuildRequires:  desktop-file-utils
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  git
BuildRequires:  glib2-devel
BuildRequires:  gtk4-devel
BuildRequires:  hicolor-icon-theme
BuildRequires:  libadwaita-devel
BuildRequires:  libbz2-devel
BuildRequires:  lzma-devel
BuildRequires:  openssl-devel
BuildRequires:  pkgconfig
BuildRequires:  protobuf-devel
BuildRequires:  rust
BuildRequires:  update-desktop-files

# External tools used at runtime to download, unpack and patch game data
Requires:       bzip2
Requires:       cabextract
Requires:       curl
Requires:       tar
Requires:       unzip
Requires:       xdelta3

%description
A launcher for a specific anime game with telemetry disabled, auto-patching,
Discord RPC integration and time tracking.

%prep
%autosetup -a1

%build
%{cargo_build}

%install
%{cargo_install}

install -Dm0644 %{SOURCE3} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/anime-game-launcher.png
install -Dm0644 %{SOURCE2} %{buildroot}%{_datadir}/applications/%{name}.desktop

%files
%license LICENSE
%{_bindir}/anime-game-launcher
%{_datadir}/applications/%{name}.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/512x512
%dir %{_datadir}/icons/hicolor/512x512/apps
%{_datadir}/icons/hicolor/512x512/apps/anime-game-launcher.png

%changelog

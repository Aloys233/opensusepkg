# opensusepkg

Automated openSUSE Build Service (OBS) packaging repository for `home:Aloys23`.

## Packages

### `adspower-global`
- OBS project: [`home:Aloys23/adspower-global`](https://build.opensuse.org/package/show/home:Aloys23/adspower-global)
- Upstream source: official AdsPower Global download page (`https://www.adspower.net/download`), repackaged from the official Linux `x64` `.deb` archive
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `antigravity`
- OBS project: [`home:Aloys23/antigravity`](https://build.opensuse.org/package/show/home:Aloys23/antigravity)
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `an-anime-game-launcher`
- OBS project: [`home:Aloys23/an-anime-game-launcher`](https://build.opensuse.org/package/show/home:Aloys23/an-anime-game-launcher)
- Upstream source: official GitHub Releases (`https://github.com/an-anime-team/an-anime-game-launcher`), repackaged from the prebuilt upstream `anime-game-launcher` binary
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `lceda-pro`
- OBS project: [`home:Aloys23/lceda-pro`](https://build.opensuse.org/package/show/home:Aloys23/lceda-pro)
- Upstream source: official LCEDA Pro client releases (`https://prodocs.lceda.cn/cn/faq/client-version/`), repackaged from the official Linux `x64` `.zip` archive
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `mailx-desktop`
- OBS project: [`home:Aloys23/mailx-desktop`](https://build.opensuse.org/package/show/home:Aloys23/mailx-desktop)
- Upstream source: official GitHub Releases (`https://github.com/GuqierMcl/MailX/releases`), repackaged from the official Linux `x64` `.rpm` release (named `mailx-desktop` to avoid conflicting with the system `mailx` package)
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `osu-lazer`
- OBS project: [`home:Aloys23/osu-lazer`](https://build.opensuse.org/package/show/home:Aloys23/osu-lazer)
- Upstream source: official GitHub Releases (`https://github.com/ppy/osu/releases`), repackaged from the official `osu.AppImage` (`*-lazer` stable releases)
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `termius`
- OBS project: [`home:Aloys23/termius`](https://build.opensuse.org/package/show/home:Aloys23/termius)
- Upstream source: official Termius APT repository (`https://deb.termius.com`), repackaged from `.deb`
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `uuyc`
- OBS project: [`home:Aloys23/uuyc`](https://build.opensuse.org/package/show/home:Aloys23/uuyc)
- Upstream source: official NetEase UU Remote installer (`https://uuyc.163.com/install.sh`), repackaged from `.deb`
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `waywallen`
- OBS project: [`home:Aloys23/waywallen`](https://build.opensuse.org/package/show/home:Aloys23/waywallen)
- Upstream source: official GitHub Releases (`https://github.com/waywallen/waywallen/releases`), repackaged from `.AppImage`
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

### `waywallen-display`
- OBS project: [`home:Aloys23/waywallen-display`](https://build.opensuse.org/package/show/home:Aloys23/waywallen-display)
- Upstream source: official GitHub Releases (`https://github.com/waywallen/waywallen-display/releases`), repackaged into `waywallen-kde`, `waywallen-gnome`, `waywallen-layer-shell`, and `waywallen-x11`
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

Install on openSUSE Tumbleweed:
```bash
sudo zypper addrepo https://download.opensuse.org/repositories/home:Aloys23/openSUSE_Tumbleweed/home:Aloys23.repo
sudo zypper refresh
sudo zypper install adspower-global an-anime-game-launcher antigravity lceda-pro mailx-desktop osu-lazer termius uuyc waywallen
```
> On KDE Plasma 6 and GNOME Shell, installing `waywallen` automatically pulls in `waywallen-kde` or `waywallen-gnome` via RPM `Supplements` (or install `waywallen-kde`, `waywallen-gnome`, `waywallen-layer-shell`, `waywallen-x11` individually).

For Slowroll / Leap 16.0 / Leap 16.1, replace `openSUSE_Tumbleweed` with `openSUSE_Slowroll`, `16.0`, or `16.1`.

## Automation

- **`.github/workflows/check-adspower-global.yml`**: Runs every 6 hours (and via manual dispatch) to check the official AdsPower Global download page (`https://www.adspower.net/download`), verify the `linux-x64` `.deb` archive is reachable, commit updated `adspower-global.spec` / `adspower-global.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-an-anime-game-launcher.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream An Anime Game Launcher GitHub releases (`https://api.github.com/repos/an-anime-team/an-anime-game-launcher/releases`), verify the prebuilt release binary exists, format release notes into `an-anime-game-launcher.changes`, commit updated `an-anime-game-launcher.spec` / `an-anime-game-launcher.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-antigravity.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream Antigravity releases, verify the `linux-x64` tarball exists, scrape release notes from the official changelog, commit updated `antigravity.spec` / `antigravity.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-lceda-pro.yml`**: Runs every 6 hours (and via manual dispatch) to check the official LCEDA Pro client version history (`https://prodocs.lceda.cn/cn/faq/client-version/`), verify the `linux-x64` `.zip` archive is reachable, commit updated `lceda-pro.spec` / `lceda-pro.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-mailx-desktop.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream MailX GitHub releases (`https://api.github.com/repos/GuqierMcl/MailX/releases`), verify the `linux-x64` `.rpm` asset exists, format release notes into `mailx-desktop.changes`, commit updated `mailx-desktop.spec` / `mailx-desktop.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-osu-lazer.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream osu!(lazer) GitHub releases (`https://api.github.com/repos/ppy/osu/releases`), verify the stable `*-lazer` `osu.AppImage` asset exists, format release notes into `osu-lazer.changes`, commit updated `osu-lazer.spec` / `osu-lazer.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-termius.yml`**: Runs every 6 hours (and via manual dispatch) to check the official Termius APT index (`https://deb.termius.com/dists/squeeze/main/binary-amd64/Packages`), verify the versioned `.deb` archive exists, scrape release notes from `https://docs.termius.com/changelog`, commit updated `termius.spec` / `termius.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-uuyc.yml`**: Runs every 6 hours (and via manual dispatch) to check the official NetEase UU Remote install script (`https://uuyc.163.com/install.sh`) and release redirect target, verify the upstream `.deb` archive is reachable, commit updated `uuyc.spec` / `uuyc.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-waywallen.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream Waywallen GitHub releases (`https://api.github.com/repos/waywallen/waywallen/releases`), verify the `x86_64` AppImage asset exists, format release notes into `waywallen.changes`, commit updated `waywallen.spec` / `waywallen.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/check-waywallen-display.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream `waywallen-display` GitHub releases (`https://api.github.com/repos/waywallen/waywallen-display/releases`), verify all four `x86_64` display backend archives exist, format release notes into `waywallen-display.changes`, commit updated `waywallen-display.spec` / `waywallen-display.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/sync-obs.yml`**: Automatically syncs `packages/**` changes pushed to `main` (or invoked from an updater workflow) to OBS `home:Aloys23` via the OBS REST API.

### Required Repository Secrets
- `OBS_USER`: OBS username (`Aloys23`)
- `OBS_PASSWORD`: OBS password

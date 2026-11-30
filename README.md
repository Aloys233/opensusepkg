# opensusepkg

Automated openSUSE Build Service (OBS) packaging repository for `home:Aloys23`.

## Packages

### `antigravity`
- OBS project: [`home:Aloys23/antigravity`](https://build.opensuse.org/package/show/home:Aloys23/antigravity)
- Targets (`x86_64`): `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `Leap 16.0`, `Leap 16.1`

Install on openSUSE Tumbleweed:
```bash
sudo zypper addrepo https://download.opensuse.org/repositories/home:Aloys23/openSUSE_Tumbleweed/home:Aloys23.repo
sudo zypper refresh
sudo zypper install antigravity
```

For Slowroll / Leap 16.0 / Leap 16.1, replace `openSUSE_Tumbleweed` with `openSUSE_Slowroll`, `16.0`, or `16.1`.

## Automation

- **`.github/workflows/check-antigravity.yml`**: Runs every 6 hours (and via manual dispatch) to check upstream Antigravity releases, verify the `linux-x64` tarball exists, scrape release notes from the official changelog, commit updated `antigravity.spec` / `antigravity.changes`, and trigger `sync-obs.yml`.
- **`.github/workflows/sync-obs.yml`**: Automatically syncs `packages/**` changes pushed to `main` (or invoked from the updater workflow) to OBS `home:Aloys23` via the OBS REST API.

### Required Repository Secrets
- `OBS_USER`: OBS username (`Aloys23`)
- `OBS_PASSWORD`: OBS password

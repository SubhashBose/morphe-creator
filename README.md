# morphe-creator

Builds patched YouTube, YouTube Music, Google Photos, MyGate and Spotify apks with the
[Morphe CLI](https://github.com/MorpheApp/morphe-desktop) and Morphe patch bundles,
on GitHub Actions or by hand.

**What does `patch.sh` do?**

1. downloads the latest Morphe CLI (`morphe-desktop-*-all.jar`) and patches bundle (`.mpp`)
2. asks the bundle which app versions it supports (`list-versions`)
3. picks the newest version the bundle supports and downloads that stock apk from this
   repo's releases (release tag = app name, asset `<App>-<version>.apk` or `.apkm`); if it
   is not uploaded, fetches it with apkget; if that fails too, uses the newest uploaded
   version the bundle supports. It refuses unsupported versions unless `force=1`
4. checks that every patch named in `-e`/`-d` exists, then patches and signs the apk:
   `morphe-<app>-<version>.apk`

Which patches are enabled or disabled, and how they map to the old ReVanced ones,
is described in [PATCHES.md](PATCHES.md).

## deps

- bash, curl, jq
- java 21 or newer (a JDK if you use [default settings](#default-settings))

## usage

```sh
git clone https://github.com/USER/REPO
cd REPO
./patch.sh                                 # youtube
what_to_patch=youtube-music ./patch.sh
what_to_patch=google-photos ./patch.sh
./patch.sh --list-versions                 # supported versions of every app, no patching
```

The apps are in the `APPS` table at the top of `patch.sh` (name, package, stock apk
prefix, patches repo). A row added there can be patched and is listed by `--list-versions`.

### options (environment variables)

| variable | default | meaning |
|---|---|---|
| `what_to_patch` | `youtube` | `youtube`, `youtube-music`, `google-photos`, `reddit`, `mygate`, `spotify` or `custom` |
| `apk_version` | newest supported: uploaded, else apkget, else the newest supported uploaded one | stock version to patch |
| `apk_filename` | | local stock apk/apkm/xapk/apks; needed for `custom`, skips the download otherwise |
| `apk_repo` | `$GITHUB_REPOSITORY` or `SubhashBose/morphe-creator` | repo whose releases hold the stock apks |
| `patches_repo` | from the `APPS` table: `MorpheApp/morphe-patches`, `RookieEnough/De-Vanced` (photos), `bufferk/morphe-patches` (mygate), `spicetify/morphe-patches` (spotify) | GitHub repo of the `.mpp` bundle, or a local `.mpp` file |
| `patches_tag`, `cli_tag` | latest release | pin a patches / CLI release tag, e.g. `v2.5.0` |
| `force` | `0` | `1` = patch a version the bundle does not support: `apk_version`, a local `apk_filename`, or else the newest uploaded apk |
| `output_name` | `<app>` | name in the output file `morphe-<name>-<version>.apk`, e.g. `yt-music` |
| `output_apk` | `morphe-<output_name>-<version>.apk` | output file (whole name) |
| `additional_args` | | extra `morphe patch` arguments |
| `app_name` | | launcher name via our **Custom app name** patch (for apps without **Custom branding**, e.g. photos; needs a JDK) |
| `defaults_file` | `default-settings/<app>.txt` if it exists | in-app setting defaults, see below; `none` = off |
| `apkget` | `auto` | `auto`: fetch the newest supported version with apkget when it is not uploaded (see below); `0`: only uploaded apks |
| `GITHUB_TOKEN` | | avoids GitHub API rate limits |
| `MORPHE_DATA_DIR` | `./morphe-data` | Morphe's data folder (default keystore, temp files) |

#### examples

```sh
# a local apk of any app
what_to_patch=custom apk_filename=reddit.apkm ./patch.sh

# disable / enable patches and set patch options
additional_args="-d 'Downloads' -e 'Custom branding' -OcustomName='YouTube Premium'" ./patch.sh

# sign with your own keystore (Morphe defaults: alias "Morphe", password "Morphe")
additional_args="--keystore=my.keystore --keystore-entry-alias=alias --keystore-entry-password=secret" ./patch.sh

# list patches and supported versions (after a first run downloaded the files)
java -jar morphe-desktop-*-all.jar list-patches --patches MorpheApp_morphe-patches-*.mpp -f com.google.android.youtube --with-options
```

## Default settings

Patch options (`-O`) only change what a patch does while patching. Morphe's in-app
settings (header logo, hide toggles, …) have defaults fixed in Morphe's code; to change
those, list them in `default-settings/<what_to_patch>.txt`:

```
# default-settings/youtube.txt
morphe_header_logo = PREMIUM
```

When that file exists, `patch.sh` builds the small `custom-patches/` bundle (needs a JDK:
`javac`, `jar`) and applies its **Default settings** patch, which changes the default value
of those settings in the app. Keys and possible values are in Morphe's
[Settings.java](https://github.com/MorpheApp/morphe-patches/blob/main/extensions/youtube/src/main/java/app/morphe/extension/youtube/settings/Settings.java);
a key or value that does not exist fails the build, unless the key starts with `?`
(`?key = value`), which skips a key the app does not have. A setting you already changed in the
app keeps your value. Use `defaults_file=path/to/file.txt` for another file, or
`defaults_file=none` to skip it. Works for YouTube and YouTube Music.

## GitHub Actions

- **CI** (`ci.yml`): builds youtube, youtube-black, youtube-music, google-photos, mygate and spotify
  and downloads [MicroG-RE](https://github.com/MorpheApp/MicroG-RE).
  "Run workflow" has two optional inputs: **versions**, stock versions per app such as
  `mygate=7.42.0 youtube=21.40.1` (other apps build their newest supported version, see `apk_version`),
  and **force**, to patch versions the bundle does not support. A forced build is not
  guaranteed to work: patches that do not find their code in that version fail or do less.
  Secret `REVANCED_CREATOR_KEYSTORE` = base64 of the signing keystore (alias `alias`,
  password `ReVanced`).
- **Push release / Push release pages**: publish the CI artifacts.
- **Supported versions** (`versions.yml`): run it to see, in the run's summary, the
  versions the latest patches support for each app and which uploaded stock apk a
  build would use (or which one to upload). Optional input: one app.
- **Get latest patches release version** (`check.yml`): records the latest bundle
  versions in `release-versions/patches-latest.md`.

When the bundle moves to a new app version, upload the stock apk
(`YouTube-<version>.apk`, `YouTube-Music-<version>.apk`, `Google-Photos-<version>.apk`,
`mygate-<version>.apk`, `Spotify-<version>.apk`, or `.apkm`) to the release tagged `youtube`,
`youtube-music`, `google-photos`, `mygate` or `spotify`. `patch.sh` stops if the apk is a different app than expected.
The CI log lists the supported versions when none is uploaded.

### Fetching missing stock apks (apkget)

Without `apk_version`, `patch.sh` patches the newest version the bundle supports:

1. that version, if it is uploaded to the app's release;
2. else that version fetched with [apkget](https://github.com/SubhashBose/apkget) (a fork of igolaizola/apkget with an Uptodown fix) from
   unofficial mirrors (APKPure, APKCombo, Uptodown, APKMirror, …);
3. else the newest uploaded version the bundle supports (older, but known to work);
4. else it stops (with `force=1`: patches the newest uploaded apk anyway).

A requested `apk_version` that is not uploaded is fetched the same way.
It uses the download only if it is signed by the app's publisher: the certificate SHA-256 in
`PUBLISHER_CERTS` in `patch.sh` (read it from a stock apk with `python3 apk-cert.py <file>`),
so a modified apk is rejected. Apps without a certificate there (reddit) are never fetched.
A mirror that serves another version than asked for stops the build.

apkget is used from `PATH`, or else the latest `SubhashBose/apkget` release is downloaded
(`APKGET_REPO` in `patch.sh`) and its zip checked against the release's checksums file. It needs `python3` and `unzip`. The mirrors often block servers such as GitHub
Actions, so a fetch can fail: uploading the stock apk stays the reliable way. `apkget=0`
turns the fallback off.

# Set up HOD on Steam for Linux

> [!CAUTION]
> **This is an unofficial mod. We have no explicit approval from Valve, the developer or the publisher.** You could lose access to the game or face action on your account. Shared saves may be affected. Explain the [risks](../README.md) and the planned changes. Wait for the player's explicit consent for this setup before making changes.

## Test results and backups

The player finished THE HOUSE OF THE DEAD: Remake on Steam for Linux. The test PC used Ubuntu GNOME, native Steam, Proton 11.0 and AMD graphics. Checks included starting with Steam's Play button, aiming and shooting in Stage 1, reloading on release, holding to skip and restoring the display after EXIT.

Other builds, Flatpak and KDE have not been tested. The shared 0.3.4 DLL did not get a separate Linux play test. See the [Windows test record](steam-windows.md).

1. Use the Steam library records and `installdir` in the game's `steamapps/appmanifest_*.acf` to find the executable. Close the game. If Steam Cloud is on, wait for sync to finish. Keep the player's Cloud setting. The mod also works with Cloud off.
2. Steam uses the same prefix and saves for normal and touch play. Check for existing mods, launch options and saves, including the game's `compatdata` folder in the right library. Back up settings and local saves in a private folder even if Cloud is on.
3. If normal startup freezes, do not force the player to repeat it. Leave DRM, Steam sign-in and anti-cheat alone. Stop on conflicts or restrictions. Keep all checks in place.

## Prepare the files

Use the [Linux dependencies](gog-linux.md): Python 3, Mono, XWayland, libX11, libXi, Python `dbus` for GNOME and the BepInEx 5.4.23.6 Windows x64 ZIP. Skip the Heroic steps. Use one touchscreen or mirrored displays at 100% scale with no rotation. Check that every output supports 1920×1080.

Set `HOD_EXE` and `BEPINEX_ZIP` to the absolute paths of the verified executable and ZIP. Set `LOCAL` to the absolute path of the private folder outside the repository. Run from the repository root:

```bash
export TOUCH2AIM_LOCAL="$LOCAL"
python3 -B tools/setup-linux.py --steam --amd-fix --exe "$HOD_EXE" --zip "$BEPINEX_ZIP"
RUN="$LOCAL/runtime/HOD/Steam"
```

The tested AMD freeze fix (`--amd-fix`) uses SkipWarmup, DXVK feature level 11.0 and a 60 fps limit. Omit this option if the fix is not needed. Play without it is untested. The build alone changes neither the game nor Steam settings. Use these files only for Steam. Before changing paths or settings, back up the current setup. Rebuild and check the launch entry.

1. If there is no `winhttp.dll` next to the executable, copy only `$RUN/Touch/winhttp.dll` there without overwriting anything. Record the change. If the file exists, check its source and contents. Stop if it is a link, belongs to another mod or has an unknown source. Do not unpack BepInEx into the game folder.
2. Run `"$RUN/launch.sh" --check-files "$HOD_EXE"`. With the AMD fix, also run `"$RUN/launch.sh" --gpu-only --check-files "$HOD_EXE"`. Neither starts the game.
3. In Steam, open HOD → Properties → General → Launch Options. Enter the **absolute path to launch.sh followed by %command%** as shown by setup. Quote paths with spaces. Ask before replacing existing options. Apply this only to HOD.

## Play and restore

| HOD launch options (use real absolute paths) | Result |
|---|---|
| `"/path/to/launch.sh" %command%` | Play starts the touch version. |
| `"/path/to/launch.sh" --gpu-only %command%` | AMD fix only, if installed. No touch or display changes. |

The touch version sets GNOME to 1920×1080 and restores the old mode on exit if the display setup has not changed. After a forced exit, use Settings → Displays if needed. Keep the logs private. See `$RUN/logs/launch.log` and `$RUN/Touch/BepInEx/LogOutput.log`. For GPU-only mode, look under `GPU` instead of `Touch`.

To restore normal play, close the game and restore the previous launch options. Exit Steam. Move `winhttp.dll` out of the game folder only if you added it, it still matches the installed file and no other mod uses it. Keep all existing DLLs, saves and the prefix. If the freeze returns, consider GPU-only mode.

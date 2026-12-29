# Set up HOD on Linux with GOG and Heroic

For HOD2, follow the [HOD2 GOG guide](../src/games/HOD2/README.md). For HOD on Steam, read the [Steam warning and guide](steam-linux.md) first.

These steps were tested with the GOG edition of HOD, the native Linux version of Heroic and GE-Proton11-19. Other GOG launchers have not been tested. Back up saves and Heroic settings. The first real launch adds Doorstop's `winhttp.dll` next to the original game executable. Stop if another mod conflicts with it.

Both Heroic wrappers call the [shared GOG launcher](../src/common/linux/gog.py). Register the game's own `heroic-touch2aim.sh` in Heroic.

## Find the game

After the [initial checks](../START-HERE.md), look for the executable in Heroic's GOG records. If there is one match, the tools can use it automatically. If there are several or none, pass the absolute path to the chosen executable as shown below.

For another library or a PC without Heroic records, follow the launch settings or shortcut. Passing a path only locates the game. Check whether the other launcher can use this launch method.

## Build

1. Check for Python 3, Mono with mcs and `netstandard.dll`, XWayland, libX11 and libXi. GNOME display switching also needs the Python `dbus` module.
2. Get `BepInEx_win_x64_5.4.23.6.zip` from [BepInEx 5.4.23.6](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6). Do not unpack it into the game folder.
3. Set `BEPINEX_ZIP` to the absolute path to the ZIP. Run these commands from the repository root:

```sh
python3 -B tools/setup-linux.py --zip "$BEPINEX_ZIP"
src/games/HOD/linux/heroic-touch2aim.sh --check
```

To choose the game yourself, set `HOD_EXE` to the full path to the verified executable and run these commands instead:

```sh
python3 -B tools/setup-linux.py --zip "$BEPINEX_ZIP" --exe "$HOD_EXE"
src/games/HOD/linux/heroic-touch2aim.sh --check "$HOD_EXE"
```

Setup restores owner execute permission on the selected Heroic wrapper if the ZIP tool removed it. Setup checks the ZIP and DLLs, selects the files it needs and builds against the installed `Assembly-CSharp.dll`. It does not start the game or add it to Heroic. After a code change, back up the plugins you built and use `--update-plugins` to update them. Use `--check-files` to skip display and device checks.

## Add the touch version to Heroic

Add a Windows game by hand. Select the original executable and use its folder as the working directory. Replace these paths with absolute paths. For a repository named `Touch2Aim`, the default private folder is `Touch2Aim-local` next to it. For a repository named public, use the sibling local instead of Touch2Aim-local in all paths. If you set `TOUCH2AIM_LOCAL`, use that folder instead.

| Entry | Wrapper | Separate Wine prefix |
|---|---|---|
| Touch | `src/games/HOD/linux/heroic-touch2aim.sh` | `Touch2Aim-local/runtime/HOD/Touch/Prefix` |

Use a separate prefix for each touch game. Both GOG wrappers check the prefix at launch. If Heroic sets both `WINEPREFIX` and `STEAM_COMPAT_DATA_PATH`, both must point to the same touch prefix for that game. Never select the original game's prefix.

Turn off native Wayland in Wine. The test used `DXVK_CONFIG` set to `d3d11.maxFeatureLevel = 11_0` and `DXVK_FRAME_RATE` set to `60`.

- On GNOME, use the wrapper argument `--resolution 1920x1080` with one display or mirrored displays, 100% scale and no rotation.
- On KDE, set 1080p by hand and leave out the argument.
- After a forced exit you may need to restore the display settings yourself.

## Logs and removal

Do not run the original and touch versions at the same time. Check these logs before the next launch:

- Launcher and touch input: `Touch2Aim-local/logs/touch.log`
- Plugin: `Touch2Aim-local/runtime/HOD/Touch/BepInEx/LogOutput.log`

Remove only the entry you added. **Do not choose the option to delete game files.** Keep the saves. Remove `winhttp.dll` only if you added it, it has not changed and nothing else uses it.

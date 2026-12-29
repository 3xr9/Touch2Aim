# THE HOUSE OF THE DEAD 2: Remake

For Windows, use the [GOG setup for HOD2](../../../docs/gog-windows.md#hod2-windows). The setup steps below cover the full GOG game on Linux with Heroic.

For player 1, tap to aim and shoot, drag to move the aim, lift to reload and hold to skip a movie. Some menus also use keys such as Tab, Q and E.

## Menu input (0.1.6)

On Linux and Windows, tapping the center of the player name changed the character once per tap and kept the menu open.

Since 0.1.2, Windows and Linux can use the same HOD2 DLL. Build `Touch2Aim.cs` and `Menu.cs` together on both systems. Version 0.1.6 turns menu help on by default on both. Look for `Menu assist: on`. To compare with it off, set `TOUCH2AIM_HOD2_MENU=0`.

A left click on the name changes the character. A general confirm action can advance to the next screen. The helper waits two frames after release. It sends no extra click if it sees a normal button action or a change in the numeric selection.

## First shots and double shots (0.1.5)

On Ubuntu GOG, the game could fire before touch moved the aim, with one shot at the old target and another at the new one. During play, the plugin blocks normal player 1 fire requests to `CR_Player.Fire` in the tap frame and while the finger is down. It moves the aim, updates the shot ray and fires in the same frame. Mouse or gamepad shots during a touch may also be blocked.

The Ubuntu test build recorded 130 shots from 130 pistol taps. The Windows change and automatic fire were not checked in that test. If a game update causes `Unsupported CR_Crosshair ray cache`, touch input has stopped. Check how the game calculates the ray.

## Hold to skip the credits (0.1.3)

On Ubuntu at 1280×720, the player finished the game using continues and skipped the credits by touch with `Credits assist: off`.

On Windows, holding a finger down failed to skip the credits, but the mouse worked. The plugin received hold signals. The cause is still unknown and the Windows fix has **not been tested in the game**. See the [change and test notes](../../../docs/gog-windows.md#hod2-credits).

On Linux, start without extra settings and check for `Credits assist: off`. Leave it alone if it works. Only if you see the same problem, try `TOUCH2AIM_HOD2_CREDITS=1` for the touch version. Remove it or set it to `0` to turn it off. Back up saves and keep a copy of `Player.log` before the next launch. For the first game, see the [HOD guide](../HOD/README.md) for the 0.3.4 test and later changes.

## Linux GOG setup for AI

### 1. Check and back up the game

Follow the [initial checks](../../../START-HERE.md). Find the original executable, saves, settings and existing mods. Close the game. Back up saves and anything you will change. Both versions use the original game files. The first touch launch adds Doorstop's `winhttp.dll` next to the executable. Never overwrite an existing file.

### 2. Build the HOD2 plugin

Use the [Linux dependencies](../../../docs/gog-linux.md): Python 3, XWayland, libXi, libX11, Mono, Python `dbus` for GNOME and `BepInEx_win_x64_5.4.23.6.zip`. Set `BEPINEX_ZIP` to the full ZIP path. From the repository root run:

```bash
python3 -B tools/setup-linux.py --hod2 --zip "$BEPINEX_ZIP"
src/games/HOD2/linux/heroic-touch2aim.sh --check
```

Do not use the HOD DLL or SkipWarmup. If the tool cannot find the game, set `HOD2_EXE` to the full executable path. Add `--exe "$HOD2_EXE"` to the build command and pass the same path after `--check`. Use `--check-files` before connecting the touchscreen. Launch and input use the [shared code](../../common).

### 3. Add a Heroic entry

Add **THE HOUSE OF THE DEAD 2: Remake (Touch2Aim)** as a Windows game. Use absolute paths. Replace Touch2Aim-local below with the configured private folder. A checkout named public defaults to the sibling local.

| Field | Value |
|---|---|
| Executable | The original `THE HOUSE OF THE DEAD 2 Remake.exe` |
| Working folder | The folder with the executable |
| Wine prefix | `Touch2Aim-local/runtime/HOD2/Touch/Prefix` |
| Wrapper | `src/games/HOD2/linux/heroic-touch2aim.sh` |
| GNOME wrapper arguments | `--resolution 1920x1080` |
| Tested with | GE-Proton11-19, XWayland, mirrored displays, 100% scale |

To keep your current progress, close the game and Wine before the first launch. Copy the original prefix once into the empty touch prefix folder. Progress will be separate from then on. Never overwrite an existing touch prefix. Leave out the DXVK limits used for HOD.

### 4. Check the game

Start the touch version from Heroic. Check menus, the start prompt, aim, shots, reload, hold and display settings after exit. Do not run both versions at once. Read `Touch2Aim-local/logs/hod2-touch.log` and `Player.log` under `LocalLow` in the touch prefix.

To undo setup, remove only the added entry. Keep the shared game and saves. Move the added `winhttp.dll` aside only if it has not changed and no other mod uses it.

## If the screen stops during a hold

Only the touch launch of the full GOG game passes `-stackTraceLogType None` to Unity. Under Wine, writing a long stack trace each time a touch read failed could stop screen updates until release. This setting also hides stack traces for other errors. The error messages and Touch2Aim logs remain.

Check `Player.log` in the touch prefix during a hold. Look for `max_ms` (longest time between updates), `stale` (old input count) and `HOLD` (the game read a hold). Startup and scene changes can also cause long gaps without any touch input.

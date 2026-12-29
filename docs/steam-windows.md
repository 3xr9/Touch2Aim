# Set up HOD on Steam for Windows

> [!CAUTION]
> Read the [mod warning](../README.md) and [initial checks](../START-HERE.md) first. Explain the risks and get the player's explicit consent. The player could lose access to the game or have their account suspended. Shared saves could be damaged or synced by mistake. Leave Steam sign-in, DRM and anti-cheat systems unchanged.

## Scope and backups

We tested the first HOD on Windows x64. Once the player has checked the original game, close it and wait for Steam Cloud to finish if enabled. Exit Steam completely. Back up the game's `appmanifest_*.acf`, launch options, saves and Unity settings.

On the test PC, Steam synced `MegaPixel Studio S_A_/The House of the Dead Remake/saveData.sav` under `LocalLow`. Check the actual path on each PC. Inspect existing mods and launch options before making changes. Do not overwrite them.

## Setup

1. Set up Python 3. The examples use a repository named `Touch2Aim` and a private folder named `Touch2Aim-local` next to it. If the repository is named public, substitute local for Touch2Aim-local throughout and public for Touch2Aim in the script path. For names other than public and Touch2Aim, add `-local` to that name for the private folder. Find the game executable using the Steam library and manifest. Use `game(exe, installing=True)` in the [shared checks](../src/games/HOD/steam_check.py) to check the game, `Assembly-CSharp.dll` and existing mods.
2. Unpack BepInEx 5.4.23.6 x64 into `Touch2Aim-local/runtime/HOD/Steam/Touch`. Use the same [Windows dependencies](gog-windows.md) and verify the files against `src/common/BEPINEX.sha256`. Check that the game folder has no `winhttp.dll`. Copy only the verified `winhttp.dll` next to the game executable.
3. Follow the reference order and compiler settings in section 3 of the [GOG guide](gog-windows.md). Use the Steam game's `Managed` folder. Both stores use the same HOD plugin. Put `Touch2Aim.dll` in `BepInEx/plugins` under the private Steam touch folder. The Windows test did not use SkipWarmup.
4. From the repository root, run `python -B src/games/HOD/windows/steam.py --check-files "<absolute path to game exe>"`. If it passes, set this game's Steam launch options to the line below. Replace both paths with real absolute paths.

```text
"<Python folder>\pythonw.exe" -B "<work folder>\Touch2Aim\src\games\HOD\windows\steam.py" %command%
```

When updating an older setup, point the script path at the current `steam.py` and keep the other arguments.

Start the game with Steam's Play button. The launcher passes Steam's game command to the shared input bridge. Help with the credits is on by default on Windows. Check `Touch2Aim-local/logs/hod-steam-*.log`, the separate `BepInEx/LogOutput.log` and Unity's `Player.log`.

## Restore the original game

Exit the game and wait for sync to finish. Restore the previous launch options. Exit Steam. Move the added `winhttp.dll` out of the game folder only if its hash still matches the installed copy and no other mod uses it.

You do not need to restore saves just to play the original game. If you do restore saves, back up your current progress first and watch for sync conflicts.

## Windows test

The player tested the original game and gave consent. The saved backup matched Steam's sync record. Launch options were empty. The PC ran Windows 11 at 1920×1080.

After closing an initial run of an older version, we rebuilt 0.3.4 against the Steam game files. Its hash matched the GOG build. Starting from Steam produced `Loading [Touch2Aim 0.3.4]`, `Credits assist: on`, `Input ready` and `Raw Input ready`.

The player checked menus, the start prompt, aim, dragging, shots, reload after lifting one or two fingers, hold to skip and EXIT.

- The log recorded 157 touches, 157 releases, 1,132 moves, no cancellations, 67 multi-touch events, 130 reload requests on release and 3 holds.
- Of 30 detailed reload entries, the game accepted 29 and rejected one with a full magazine (6/6). Across all input paths, it accepted 136 and rejected 6.

A second launch confirmed 0.3.4 with the helper on. It recorded three touches, three releases and no cancellations. After both runs, Steam Cloud finished uploading and the local save hashes matched. Restoring the original setup was not tested.

### Full playthrough

The player finished the game on Steam for Windows and skipped the credits by holding a finger on the screen. Version 0.3.4 logged `Credits assist: on`. Two `Credits touch` events both showed a required time of two seconds. `Title tap` and the final counts followed `Credits closed`. The credits also close when they end on their own, so the player confirmed the skip on screen.

The log recorded 4,546 touches, 4,544 releases, 2 cancellations after contact IDs changed, 14,030 moves and 20 holds read by the game. The plugin and bridge logs showed no exceptions. Unity logged two `ArgumentNullException` errors while handling events along the route. Neither call stack showed Touch2Aim. Steam Cloud sync was off for this run. The local save was backed up after exit.

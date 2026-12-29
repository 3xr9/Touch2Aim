# Set up HOD on Windows with GOG

Follow the [initial checks](../START-HERE.md) first. These steps are for the AI setting up a new PC. You do not need an existing Touch2Aim setup. There is no automatic Windows build tool.

**For HOD2, go to the [Windows HOD2 guide](#hod2-windows).** Sections 1 to 4 cover the first HOD.

## Windows play test

We set up Touch2Aim 0.3.3 from the shared source and public information on Windows 11 x64. The PC used Heroic for the GOG game, 1920×1080 and 100% display scale. We built with mcs 6.12.0.0 on Windows without changing the source package. A shortcut ran a private script that called `Touch2Aim.bat`.

The player used touch as player 1, finished the game **without a single continue** and exited. This test did not cover Steam or other launchers.

[rawtouch.py](../src/common/windows/rawtouch.py) reads the report ID and X/Y ranges from Windows for each touchscreen. It expects the contact count, ID, touch state and X/Y values in one report.

In a later test on Windows 11 at 1920×1080, the current code detected the touchscreen in all four launches. We tested HOD 0.3.7 on GOG and Steam and HOD2 0.1.6 on GOG. The guided HOD test on GOG recorded 24 taps and 24 shots. After the test, we checked that the original touch DLL was back in place and started the game again. In one GOG launch each, the HOD test guide did not appear and HOD2 did not respond to touch. Both worked on the next try without any settings changes. The cause is unknown. This test did not cover extended desktop input, 720p or other touchscreen models.

## 1. Find the game

Check what actually starts, whether the player uses GOG Galaxy, Heroic or no launcher. Look at launcher records, shortcut targets and arguments, and Windows install records. Tell the launcher executable apart from the game executable. Do not assume a drive letter or default folder.

Check that these files and folders belong to the same installation:

- The game is `The House of the Dead Remake.exe`.
- In the same folder, find `The House of the Dead Remake_Data/Managed`. This guide calls it `Managed`.
- After a game update, rebuild against the current local `Managed` files.

Close the game and launcher. Back up saves and settings you plan to change. If there is room, make a separate game copy outside the repository and install the mod only there. Consider another drive if the system drive is low on space.

Even a copy can share saves and Unity settings. Updates to the original game do not reach the copy automatically. After an update, check the source game and build files again. If you find BepInEx, `winhttp.dll`, `doorstop_config.ini` or other mod files, check their source and possible conflicts. Do not overwrite them.

## 2. Get the dependencies

- Check for 64-bit Python 3 and the Mono C# compiler, mcs. The Ubuntu build that reproduced the known DLL used Mono C# compiler 6.14.1.0.
- Get `BepInEx_win_x64_5.4.23.6.zip` from [BepInEx 5.4.23.6](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6). Check its SHA-256 against `6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755`.
- Unpack it in a separate empty folder and check the files. Put the `BepInEx` folder, `winhttp.dll`, `doorstop_config.ini` and `.doorstop_version` next to the game executable in the copy. Check that the config loads `BepInEx\core\BepInEx.Preloader.dll`. Do not use the Linux setup script or SkipWarmup.

## 3. Build Touch2Aim.dll

See the Touch2Aim part of [src/common/linux/build.sh](../src/common/linux/build.sh) for the build settings. Resolve the paths on Windows.

For both stores, compile `src/games/HOD/Touch2Aim.cs` with mcs. Use `-target:library` and `-out:` to write `Touch2Aim.dll` to a private working folder. Add one `-r:` argument per file in this order. Keep each argument together even if its path contains spaces.

| Order | Folder | Files |
|---|---|---|
| 1 | Managed | Rewired_Core.dll |
| 2 | Mono 4.5/Facades | netstandard.dll |
| 3–4 | BepInEx/core | BepInEx.dll, 0Harmony.dll |
| 5–9 | Managed | Assembly-CSharp.dll, UnityEngine.CoreModule.dll, UnityEngine.dll, UnityEngine.InputLegacyModule.dll, UnityEngine.UI.dll |

For GOG, place the result at `BepInEx/plugins/Touch2Aim.dll` in the game copy. Back up any existing file first.

First set TOUCH2AIM_HOD_DIR as described in section 4. Run the [Windows launcher](../src/games/HOD/windows/launch.py) with `--check` to check files without starting the game. After launch, check that the plugin loads and works.

## 4. Make a launch entry the player can use again

Find these values on the PC and pass them to the launch process. Keep PC settings in a private script or shortcut outside the repository. Keep the original launch settings unchanged.

| Variable | Value |
|---|---|
| `TOUCH2AIM_HOD_DIR` | Absolute path to the folder with the copied game executable. Leave out the file name. |
| `TOUCH2AIM_PYTHON` | Absolute path to Python 3's `python.exe`. Optional if the `python` command works. |
| `TOUCH2AIM_LOCAL` | Set only when using a different private folder. |

Start with `src/games/HOD/windows/Touch2Aim.bat`. Opening the game executable directly skips the input bridge. For HOD on GOG, set the same absolute `TOUCH2AIM_HOD_DIR` in the shell that runs both `--install` and `--finish`. Keep `TOUCH2AIM_LOCAL` the same for both commands. Continue with the [guided tests](../START-HERE.md#touch-tests).

## Logs and removal

Do not run the original and touch versions at the same time. Check these logs before the next launch:

- Launcher and touch input: the latest `bridge-*.log` in `Touch2Aim-local/logs` or in the `logs` folder under `TOUCH2AIM_LOCAL` if set. For a source folder named public, the default bridge log folder is the sibling local/logs.
- Plugin: `BepInEx/LogOutput.log` in the game copy. Look for the plugin version and `Input ready, player 1 only`.

To return to normal play, close the game and use the original launcher or shortcut. Remove only files made for the test. Keep saves and backups.

<a id="credits-test"></a>

## Credits tests for HOD 0.3.4 and HOD2 0.1.3 on GOG

We added help to HOD as a precaution. No one had reported the same issue in that game. HOD starts the game's own timer at first contact on the active `HD_SkipController` for the credits (`HD_CreditsManager`). Since 0.3.7 this also applies to the video after the credits (`HD_EndingManager`).

| Setting | Windows default | Linux default |
|---|---|---|
| `TOUCH2AIM_HOD_CREDITS` | On | On since 0.3.6 |
| `TOUCH2AIM_HOD2_CREDITS` | On | Off |

Set the game's variable to `0` before launch to turn the helper off, or `1` to turn it on.

For both games we simulated short taps, holds, loss of focus, lost signals, other videos, cleanup on close and mouse input. Neither Windows GOG game had a full credits test after the change in this run. The player finished HOD and skipped the credits with the same HOD DLL on [Windows Steam](steam-windows.md).

On the next full run, record these results for each game:

1. Check the version and `Credits assist: on`. Try a normal movie skip and the main controls.
2. During the credits, tap briefly and lift. Check that this does not skip. Touch again and hold. Watch the bar appear and fill, then check the next screen. If it fails, record what happens with the mouse held down.
3. Before the next launch, save `BepInEx/LogOutput.log` and `Player.log`. Compare the screen with `Credits opened`, the `duration` and `timer` values in `Credits touch`, and `Credits closed`. The last event also appears when the credits end on their own.

<a id="hod2-windows"></a>

## HOD2 on GOG for Windows x64

### Display mode and Alt+Tab

Use **FULL SCREEN WINDOW** (borderless) for HOD2 on Windows. In exclusive fullscreen, touch input may stop after Alt+Tab even when the mouse works again. Choose the mode in the game and restart. The game can override launch options when it loads saved settings.

On this PC, both the original GOG game and Touch2Aim lost touch input after Alt+Tab in exclusive fullscreen. At 1920×1080 in borderless mode, both received touch input after switching back. With Touch2Aim 0.1.6, the player could change characters and select Exit. This test covered menus only. If touch also fails on the Windows desktop, check the device separately.

Do not run the original and touch versions at the same time.

### Build

1. After installing the original game, close it. Check and back up saves, Unity settings and launcher settings. Stop if there are existing mods. Find `THE HOUSE OF THE DEAD 2 Remake.exe` and the matching `THE HOUSE OF THE DEAD 2 Remake_Data/Managed/Assembly-CSharp.dll`.
2. Set `TOUCH2AIM_LOCAL` to the full path of a private working folder outside the source tree. Copy the original game to an empty `%TOUCH2AIM_LOCAL%\runtime\HOD2\Touch` folder. Skip uninstallers and shortcuts. Install BepInEx 5.4.23.6 from section 2 only in this copy.
3. On both systems, compile the [HOD2 source](../src/games/HOD2/Touch2Aim.cs) and [menu code](../src/games/HOD2/Menu.cs) in that order into one `Touch2Aim.dll`. Use Mono mcs with `-target:library`. The Windows test used 6.12.0.0. Add `-r:` references in this order:
   - Mono 4.5/Facades: `netstandard.dll`
   - BepInEx/core: `BepInEx.dll`, `0Harmony.dll`
   - HOD2 Managed: `Assembly-CSharp.dll`, `UnityEngine.CoreModule.dll`, `UnityEngine.dll`, `Unity.InputSystem.dll`, `UnityEngine.UI.dll`
4. Put the DLL in the copy's `BepInEx/plugins` folder. Do not use the first game's DLL or SkipWarmup.

For reproducible builds, keep the source order above for new builds. The Windows 0.1.6 DLL on the test PC was built with Menu.cs first and Touch2Aim.cs second. Use that order only to reproduce its exact hash. Changing the order changes the binary hash.

### Start and restore

Keep the same environment. Set `TOUCH2AIM_PYTHON` to the full path of the Python 3 executable. Run the following from the repository root in a batch file. If the check fails, stop and review the file versions and build steps.

```bat
"%TOUCH2AIM_PYTHON%" -B src\games\HOD2\windows\launch.py --check
if errorlevel 1 exit /b 1
call src\games\HOD2\windows\Touch2Aim.bat
```

Input uses `src/common/bridge.py` and `src/common/windows`. Leave out the Wine option `-stackTraceLogType None`. Before the next launch, save `logs/hod2-bridge-*.log` from the private folder and `BepInEx/LogOutput.log` from the copy.

To return to the original game, use EXIT and start the original entry in Heroic. You can remove the test shortcut and the separate copy. Windows may share saves and settings. Before restoring a backup, keep a copy of newer progress, close the game and launcher, and restore only the files you need.

<a id="hod2-credits"></a>

### Hold to skip the credits (0.1.3)

After finishing 0.1.2, the player could skip the credits with the mouse but not by touch. The log recorded HOLD events 69 through 71 after the credits began. The first hold sent 21 signals. The logs did not show how the game timer advanced or why the skip failed.

Windows passes `TOUCH2AIM_HOD2_CREDITS=1` by default. Set it to `0` before launch to turn off only this helper. Linux leaves it off by default. The helper sends a new touch to the `HD_SkipController` used by `CR_CreditsManager` only. The game counts the time before the first hold signal, keeping its own time limit and screen changes. Other videos and the shared Python input code are unchanged.

The simulated tests used the real helper code. They covered short taps, holds, loss of focus or signals, other videos, cleanup and mouse input. **The Windows credits fix is still untested in the game.** Next time, compare the bar and skip result with `Credits assist: on`, `Credits opened`, `Credits touch` and `Credits closed`. The credits can end on their own, so the log alone cannot prove success.

### Shared DLL (0.1.6)

Menu help is on by default on both systems. Look for `Menu assist: on`. Set `TOUCH2AIM_HOD2_MENU=0` to compare with it off. A left click on the name changes the character. After release, the helper waits two frames. It adds no click if the normal button action ran or the numeric selection changed.

For prompts such as Yes/No at game start, the helper handles taps even when menu input is briefly off. It uses the same action as a left click. For normal menu items, release over the same button. The helper waits two frames for the game to confirm. It does nothing if the game already confirmed, the hold lasted over 0.75 seconds, the window lost focus or the button is unavailable.

### What the player checked

On Windows 11 at 1920×1080 and 100% scale, the player checked menus, aim, drag, shots, reload on release and holding to skip movies. The credits helper added in 0.1.3 still needs a Windows play test.

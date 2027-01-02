# Operation Wolf Returns: First Mission (OWR)

GOG screen game. The player finished the game on Linux with Touch2Aim 0.2.3 and on Windows with 0.2.9. Do not use the VR executable.
The first finger aims while the game locks the cursor. The game handles firing,
automatic fire, the R key, menus and mouse clicks. No reload on release.
This version is for one player.

## Aim after a pause in mouse updates (0.2.9)

If the old target times out before a throw starts, the next tap can move
the aim again. The game does not throw the old grenade after the pause.
Use the test DLL for shooting checks. A normal log cannot show every
grenade shot, so the test reports CHECK for these logs.

## Windows rapid taps (0.2.8)

Update the Windows bridge and DLL together. A second contact can also trigger the native mouse grenade command. In gameplay, ignore that command while either finger is down or within 80 ms of an overlap or finger lift. A real right click at the same time can also be ignored. G and the 200 ms two-finger throw keep their own paths. Phase 7 reports an overlap during lockout without starting another throw.

## Start screen (0.2.5)

Tap once at Insert Coin. If the game handles the tap, the helper does nothing. Otherwise it finishes only the waiting intro after release. No mouse or key event is sent.
Both platforms wait at least two frames and 100 ms before assisting.
Check that the first tap advances exactly one screen on each platform.
The log counts intro completions, but cannot detect a click in the next menu.

## Throw a grenade

1. Aim and fire with the first finger.
2. Hold a second finger anywhere for at least 200 ms to see the throw path.
3. Drag the first finger to aim. Lift both fingers together to throw once.
4. If you lift one finger first, aim stays fixed until the other finger lifts.
   Either order works. Moving the last finger does not move the target.
   Only the first two fingers count. Putting a finger back after aim locks
   does not delay the throw.
5. You can tap a new target right after lifting both fingers. The grenade
   keeps the old target.

Short overlaps under 200 ms do not throw a grenade. The game checks ammo
and cover. The G key remains available. On Windows, wait more than 80 ms
after lifting both fingers before using the right mouse button.

For 0.2.8 and later, update the bridge and DLL together. Both systems send phase 5
when the second finger touches the screen. They send phase 2 when the first
finger lifts and phase 6 when the second lifts, even in the same report.
Only the first finger sends aim coordinates. Losing focus cancels the throw.
The game needs at least two frames and 50 ms to build the path. This time
starts when the path begins. There is no new timer on the last lift.
The log counts button requests and releases, not hits or ammo used.

## Guided tests

From the source root, run `python -B tests/play.py OWR --list`.
Use the [shared test steps](../../../START-HERE.md#run-a-guided-test).
Use `--case grenade` for both lift orders or `--case retap` for a quick
shot after a throw. Start with grenades available. Use touch only during
these checks. Exit before running `--finish` to restore the normal DLL.

The guide compares grenade requests and releases with the game's preparation
and Shoot calls. In a fire-only test, any grenade is unexpected. Extra explosions
also require review. Use a fresh guided build for these checks. Ordinary builds
do not log preparation or Shoot calls. Confirm the landing point yourself. A quick tap may come
after the game has already processed the throw. The offline test also sends
both lifts and the next tap in one frame, in both lift orders.

## Windows setup (GOG)

1. Start the original screen game once and close it. Check for other mods.
   Back up the saves and settings. A Windows copy can share both.
2. Set `TOUCH2AIM_LOCAL` to a private folder outside the source tree.
   Copy the screen game to an empty `runtime/OWR/Touch` under that folder.
   Use `OperationWolf.exe`. Do not run `OperationWolfXR.exe`.
3. Follow [section 2 of the Windows guide](../../../docs/gog-windows.md#2-get-the-dependencies)
   for Python, Mono and BepInEx. Put BepInEx and Doorstop next to the copied
   game. Do not use SkipWarmup.
4. Build `Aim.cs` and `Touch2Aim.cs` together with Mono mcs and `-target:library`.
   Use the same source as on Linux. Add references to Mono's
   `4.5/Facades/netstandard.dll`, `BepInEx.dll` and `0Harmony.dll` from
   `BepInEx/core`, and these files from `OperationWolf_Data/Managed`:
   `UnityEngine.CoreModule.dll`, `UnityEngine.dll`, `Virtuallyz.dll`,
   `Virtuallyz.VRShooter.dll` and `Virtuallyz.OperationWolf.dll`. Put `Touch2Aim.dll` in `BepInEx/plugins`.
5. From the source root run `python -B tests/run.py` and
   `python -B src/games/OWR/windows/launch.py --check`. Keep the same
   environment. Run [Touch2Aim.bat](windows/Touch2Aim.bat) to play.
   Set `TOUCH2AIM_PYTHON` if Python is not on PATH.
6. Check the touch steps below, the mouse, R, Space and EXIT. Check the
   private `logs/owr-bridge-*.log` and the copy's `BepInEx/LogOutput.log`.
   Start the original game to play without the mod.

## Linux setup (GOG)

If mission 2 goes black with an AMD memory error, try Low graphics.
On one PC this let the player run missions 2 and 3. Do not add the HOD patch.

1. Play the original game first. Exit the game and close its Wine session.
   Use the [GOG Linux guide](../../../docs/gog-linux.md) for the Mono and
   BepInEx 5 tools. Do not run the HOD installer for this title.
2. Under the private folder, create `runtime/OWR/Touch`. Extract the checked
   BepInEx core and winhttp.dll there. Do not add SkipWarmup or doorstop_config.ini.
   Copy the original Wine prefix to `Touch/Prefix` once. Saves are separate.
3. Copy the screen game to `Touch/Game`, including OperationWolf.exe,
   OperationWolf_Data, MonoBleedingEdge, UnityPlayer.dll and UnityCrashHandler64.exe.
   Keep game files, saves and DLLs out of the source tree.
4. From the source root run `bash src/common/linux/build.sh --owr`.
   Copy the private `build/OWR/Touch2Aim.dll` to `Touch/BepInEx/plugins/`.
   Run `src/games/OWR/linux/heroic-touch2aim.sh --check`.
5. Use a separate Heroic entry with the copied OperationWolf.exe, the copied
   prefix, Proton and the wrapper from step 4. Leave resolution unset.
   Only the copy gets winhttp.dll on first launch. The wrapper limits Wine
   messages and Unity stack traces for touch errors.
6. Run `python3 -B tests/run.py`. Check first shots on opposite sides, a long
   drag, release, mouse aim and menus. The log counts trigger events, not hits.
   Check the actual hits in the game. Hold the second finger for two seconds.
   Check that the arc follows the first finger and there is no early throw.
   Lift both fingers together and check for one grenade. Try both lift orders.
   Check for a steady aim after the first lift and a throw only on the last lift.
   Check that quick taps do not use any grenades.

To go back, exit the test and start the original game. Keep any saves you want
before removing the separate entry and its private OWR files.

# Set up Touch2Aim for the player

Start with the [game table](README.md) and the test records in `docs/`. Help the player use touch on their own PC. Keep their usual launcher and a way to play the original game. Check the actual installation even if the version or path differs from the examples. Make any changes in the player's own working copy.

**Talk to the player in their preferred language. Keep all files in this repository in English.** Use short sentences and common words. Aim for the 3,000 most common English words where possible. Avoid slang and idioms. Keep technical names exact. Write the in-game test guide in simple English, one action at a time. Explain it in the player's language in chat if needed.

A file check alone cannot show whether the game works. Build the plugin against the DLLs in the installed game's `Managed` folder. Check the startup logs for the plugin version, input startup and patch errors. If an update changed a class or method, adapt the code for that game and test again. Verify the external BepInEx and Doorstop files.

### Before reading a log

For HOD, HOD2 and OWR, first run `python3 -B tools/filter-log.py "<path to log>"`
from the source root (use `python` on Windows). Read the output and check the
counts on stderr. The tool keeps the first example of each of two known Wine
touch errors and hides only exact repeats. Other messages stay in order.
See [the filter](tools/filter-log.py) for the reason and the exact match.

Keep the original file. Never redirect output back to the input path.
Use the original for automated tests, event timing or a closer look at errors.

## 1. Find out what the player wants to play

Read the request and check the PC. Ask only what you still need to know. For example:

> Which game do you want to play by touch?  
> Where did you buy it, and how do you usually start it? Steam, GOG Galaxy, Heroic, no launcher and “I don't know” are all fine answers.  
> Have you played the original game on this PC?

The first two games are [THE HOUSE OF THE DEAD: Remake](src/games/HOD/README.md) (HOD) and [THE HOUSE OF THE DEAD 2: Remake](src/games/HOD2/README.md) (HOD2). GOG is a store. The player may not use Galaxy. If they don't know, look for the game yourself. There is no need to ask them to type paths or list their PC specs.

### Check the original game first

Normally, the player installs and tests the original game. If they ask you to install it, you can help. They should still try the game before you add Touch2Aim.

Ask them to start it as usual, go past the menu and play with the mouse or other normal controls. Skip this step if they have already checked that copy on this PC.

If the original game is untested, fails to start or is not playable, wait before adding mod files or changing launch settings. Find the cause first. Continue once the player can play the original game.

### Explain the Steam risks before making changes

> [!CAUTION]
> Explain the [warning in the README](README.md) to the player. This is an unofficial mod. We have no explicit approval and do not know how the companies will respond. Risks include game restrictions, account suspension, damage to shared saves and unwanted cloud sync.

A general setup request does not count as consent. For Steam, explain how you will add `winhttp.dll` next to the game, change the HOD launch options and undo both changes. **Wait for explicit consent after the player understands the risks.** Never bypass DRM, sign-in or anti-cheat checks.

## 2. Inspect the PC

- Check the OS, CPU, GPU, screen size in pixels, display scale, touch input and build tools without changing settings.
- On Windows, [rawtouch.py](src/common/windows/rawtouch.py) reads the touchscreen's HID data. Tap with the game in front. Check `Touch screen reports` for the report ID and X/Y range of each contact. Test the center, all four corners, finger release and both orders of lifting two fingers. Multiple touchscreens at once and devices that split contacts across reports are outside the current scope.
- Check the store, game version and launcher separately. Follow the relevant library records, shortcut targets and OS install records. Find both the executable and the game data.
- Treat paths in these notes as examples. If several copies match and the launch settings do not tell you which to use, explain the choices and ask the player. If needed, ask them to start the game once as usual.
- Make the next launch work directly from the chosen entry. Keep PC-specific notes outside the repository. Consider new settings or automatic detection when the player asks for them.

## 3. Choose the setup and build it

**Operation Wolf Returns: First Mission (OWR) on GOG** uses the screen game. See the [OWR guide](src/games/OWR/README.md). The player finished the game on Linux with Touch2Aim 0.2.3 and on Windows with 0.2.9.

**HOD2 on GOG** uses its own DLL. Follow the [Windows steps](docs/gog-windows.md#hod2-windows) for a separate game copy or the [Linux steps](src/games/HOD2/README.md) for a separate Wine prefix.

For HOD2 on Windows, recommend **FULL SCREEN WINDOW** (borderless). In **EXCLUSIVE FULL WINDOW** (exclusive fullscreen), touch may stop working when the player returns with Alt+Tab. Ask the player to change the display mode in the game, restart it and test a menu tap before and after Alt+Tab.

**HOD on Steam** has separate [Windows](docs/steam-windows.md) and [Linux](docs/steam-linux.md) steps. Use the normal Steam Play button. Back up saves and launch options and leave instructions to undo the changes. Do not use a second GOG-style entry or a separate prefix.

**On GOG**, keep the original game available as before. Check the following yourself:

- **Where to install.** Follow the steps for the game and OS. Check whether a copy can run from another folder and whether a launcher or DRM starts the registered original instead. If a copy does not work, ask before changing the original game or its launch settings.
- **Space.** Measure the game folder. Check free space on each drive for the game, dependencies, backups and temporary files. Before copying a whole game, explain why, where it will go and how much space it needs. Suggest another location if needed.
- **Next launch.** Pick one simple option that fits the player's habits, such as a shortcut, an app entry or a second launcher entry. Include the game name or short name, for example `Touch2Aim - HOD`. Choose the icon and location for this PC. The entry must work without the ZIP, a temporary folder or an AI.

### Files and build steps

Run repository commands from the folder containing this file. Keep games, dependencies, personal settings and logs outside the source tree. For a repository named `Touch2Aim`, the default private folder is its sibling Touch2Aim-local. Other names use the same -local suffix, except that public uses the sibling folder local. Replace Touch2Aim-local in all examples with your actual private folder. To override the default, set TOUCH2AIM_LOCAL to an absolute path outside the repository. Keep that setting for setup, tests and launch. Avoid renaming the repository after setup.

- `src/common/` holds the code shared by the games.
- `src/games/<game>/` holds the C# code and launch files for each game.
- [bridge.py](src/common/bridge.py) sends touch input from each OS to the plugin. [layout.py](src/common/layout.py) finds the working folders.
- GOG uses `gog.py` on [Linux](src/common/linux/gog.py) and [Windows](src/common/windows/gog.py). HOD on Steam uses `steam.py` on [Linux](src/games/HOD/linux/steam.py) and [Windows](src/games/HOD/windows/steam.py).

1. For HOD on GOG, read the [Windows](docs/gog-windows.md) or [Linux](docs/gog-linux.md) guide. For HOD2, OWR or Steam, use the links above. Check for conflicts with existing mods. Explain the changes and how to undo them. Back up saves and settings you plan to change. Ask before replacing existing files.
2. Set up Python 3. From the root, run `python -B tests/run.py` or use `python3` as needed. These offline tests cover input and launch steps. [test_gog.py](tests/common/test_gog.py) checks the GOG setup. [OWR Windows tests](tests/OWR/test_windows.py) also check that only OWR sends second finger events.
3. Build for this OS and make sure the player can launch the game on their own.

<a id="touch-tests"></a>
## 4. Basic touch tests for all games and systems

**After every code change, run the basic tests that do not affect the game or saves.** Apply this rule to Windows, Linux and future games. Automate repeated checks where possible.

1. **Run all offline tests first.** From this folder run `python -B tests/run.py` on Windows or `python3 -B tests/run.py` on Linux. Investigate failures, fix them and run again. For each bug, try to add a test that fails before the fix and passes after it.
2. **Check the code against the logs.** Use simulated input or saved records with personal data removed. Run the real input code where possible. Read the logs and judge the results yourself. Do not send automatic input that could affect normal play, progress or saves. Use an isolated test copy when needed.
3. **Keep player checks short.** Avoid asking for a full replay after changes that do not affect input. Group only the affected steps. Ask about things the logs cannot show, such as where shots landed and how the controls felt. In full screen, show the test name, actions and exit steps inside the game in simple English. Check the launch path, plugin version and display after exit yourself.
4. **Keep results separate.** Record the OS, game, store and version. Separate offline results, game logs, player feedback, failures and untested cases. For shared code, list affected setups and pass OS-specific checks to the next person or AI. Record why a test could not run or lacked evidence. Do not mark it as passed.

Use Mono and mcs for the C# tests. If needed, set `MONO_ROOT` to the Mono folder containing `bin/mono.exe` on Windows or `usr/bin/mono` on Linux. Exit code 77 means some tests were skipped. Check the list and run again with Mono before reporting a full pass.

The HOD test checks aim, shots, drag, reload and hold with a game model. The Linux test feeds sample XInput events to the reader. Neither test uses a real touch screen.

### Use tests as the specification

- For important fixes, change one rule back in a temporary copy and check that the test fails. Never change the installed game for this check. For each bug, put the steps and expected result in code with a short comment explaining why. Add a guided test if it needs the real game. Note any bug you could not reproduce.
- Put shared input tests and guides in `tests/common/`. Use `tests/HOD/`, `tests/HOD2/` and `tests/OWR/` for game tests. The runner finds `test_*.py` in these folders. Keep instructions, log checks and questions in `tests/play.py` and `tests/common/cases.py`. Update the release list and `.gitignore` for new files.
- Run only the relevant guided tests. If you rewrote a large part of the input code, explain why and suggest all basic checks. Do not require a full game, a weapon unlock or an ending for each change.

### Known results in the offline tests

`[KNOWN]` means the test reproduced a specific open issue. Report it separately
from a pass. Do not allow other failures or missed shots on this basis.
If a result changes, review it before replacing the test with a new rule.

| ID | What the test sees | Why it stays visible |
| --- | --- | --- |
| K1 | HOD and HOD2 can still fire if down and cancel arrive in one frame. | The player chose to keep both tested DLLs unchanged. This is a model result. |
| K2 | HOD2 can turn two complete taps in one frame into one shot. | Forcing extra shots could change weapon timing. Review the game before changing this. |
| K3 | HOD2 log checks can pass with six downs and five shots. | Downs include menus. The current DLL has no separate count of gameplay downs. Review any reported loss even if the log passes. |
| K4 | A bridge error can leave exit code zero when the game exits normally. | The game can still run with the mouse. Check the bridge log for errors. Exit status alone cannot confirm touch input. |

OWR follows the first two fingers by design. A replacement touch after aim
locks is ignored for that throw. This is a required behavior, not a known failure.

### Run a guided test

Check mod consent and backups for the chosen game and store first. From the repository root, adapt these examples to the PC:

```text
python -B tests/play.py --list
python -B tests/play.py HOD2 --case character
python -B tests/play.py HOD2 --case character --managed "<absolute path to Managed>" --install
python -B tests/play.py HOD2 --finish
python -B tests/play.py OWR --case retap --managed "<absolute path to Managed>" --install
python -B tests/play.py OWR --finish
```

1. Choose one game. For OWR use the last two commands with a play session between them. The first two commands list the cases and preview the guide. Repeat `--case` to combine related checks. `--all` covers basic checks only. The guide is always in English. GOG is the default. For HOD on Steam, use `HOD --store steam` for both setup and restore.
2. Close the game. Check the normal touch DLL and the `Managed` folder for the same game and store. You need Mono and mcs. With `--managed` alone, the tool builds a test DLL under `Touch2Aim-local/play-tests/`. With `--install`, it backs up the normal touch DLL and swaps in the test DLL with the guide. It leaves the original game, other mods and saves alone.
3. **Between --install and --finish**, start the touch version once through its usual entry. The test tool does not launch the game or send input. The guide shows what to do and when to exit. Stop the test if the guide is missing.
4. After EXIT, check that the game has stopped. **Always run `--finish` before the next launch**, even if you stopped early. It restores the original DLL and saves and checks only logs with this run's ID. If the end counts are missing from BepInEx `LogOutput.log`, it also looks for the matching `Player.log` under LocalLow on Windows or in the Linux GOG prefix. If installation failed and the original DLL is still in place, run `--finish` with the same settings to clear the test. Expect `[CHECK]`. If the DLL changed during the test, do not overwrite it. Check the backup and compare the files.
5. `[PASS]` covers only the named log check. Investigate `[CHECK]` results. In HOD2 shooting tests, any logged `stale` count above zero needs review. It may include a move or hold. It does not prove a missed shot. Check errors, exit and display settings separately. Ask the player only the remaining `[USER]` questions, in their language. To review an old log, use `--case character --log "<path to log>"`. Do not count that as a new play test.

### What to check

The offline tests cannot prove that a physical touch reached the game or that a shot hit its target.

- **Aim and fire.** Try the center, four corners, wide left-right taps, fast taps, dragging and holding aim still after release. With a single-shot weapon ready, each tap should fire once at the new target. Look for a first shot at the old position, two shots in one frame or the next, and missed shots. When possible, compare the source, ammo, ray and hit for each tap, not just the totals.
- **Release.** Test reload on release, lifting two fingers in both orders or together, and changing fingers. Losing focus or the input stream must not cause a shot or reload.
- **Hold and other controls.** Check menus, start prompts, holding to skip, automatic fire and mouse-only play. Do not apply single-shot rules to automatic weapons.

### HOD2 character choice (0.1.6)

`tests/run.py` sends simulated input through the real `Menu.cs`. It tests a normal click on contact, on release, one frame later and no click. Check Unity event order and screen changes in the game.

On both systems, check `Menu assist: on`. In ORIGINAL, tap the center of the character name. Each tap should change the character once. Lifting your finger should leave the screen open. The arrows are separate controls. Only Start should open the next prompt. No should take you back. Compare the screen with `Menu native`, `Menu value already changed` and `Character click`. The log alone cannot prove the character changed.

### HOD2 aim and fire (0.1.5)

`tests/run.py` runs the [C# input test](tests/HOD2/Hod2Input.cs). Without Mono and mcs it reports SKIP. The test uses the real `Touch2Aim.cs` with a model of the game. It checks normal fire requests before aim moves, after it moves and in the next frame. It does not test real patches, hardware or automatic weapons.

For a touch-only pistol run, compare `Fire inputs`, `Shots from touch calls` and `Weapon total fire`. `Native fire calls blocked during touch` counts normal inputs that the plugin stopped. This varies by setup and need not match the tap count.

### HOD aim and fire (0.3.5)

Update `bridge.py` and the HOD DLL together. Check `Windows touch routing` at startup. Expect True on Windows and False on Linux. On Windows, touch controls aim and fire together for player 1. Mouse or gamepad input at the same time may be ignored.

For HOD, either `--case aim` or `--case fire` enables a detailed trace in the test DLL. For a normal DLL, set `TOUCH2AIM_AIM_TRACE=1` only when needed. With a single-shot weapon, tap left and right in turn 10 times, about one second apart. Lift after each tap. Check where the first shot hits and whether aim stays still. Save `Player.log` right after exit. From the root run `python -B tests/HOD/test_aim.py "<path to Player.log>"`. The trace has a size limit, so test rapid taps separately. This check does not apply to HOD2.

## 5. Record the results and how to restore the game

Report how to launch, what changed, what passed and what remains untested. Leave local notes on how to start the original game, remove added files and entries, find backups and restore them. Keep shared saves and backups separate from any game copy you may remove. If a problem remains, note the step and what is missing. Do not send personal settings or logs to others.

# THE HOUSE OF THE DEAD: Remake

Touch2Aim supports GOG and Steam on Linux and Windows. **Read the [mod warning](../../../README.md) before setting up Steam.**

| Store | Linux | Windows |
|---|---|---|
| GOG | [Heroic](../../../docs/gog-linux.md) | [Windows setup](../../../docs/gog-windows.md) |
| Steam | [Linux setup](../../../docs/steam-linux.md) | [Windows setup](../../../docs/steam-windows.md) |

Back up saves and launch settings first. GOG on Linux uses a separate Wine prefix. Steam shares the normal prefix and saves. Windows may share saves even when game folders are separate.

- **Touch.** The [input bridge](../../common/bridge.py) reads touch events and sends them to `Touch2Aim.dll` over UDP on the same PC. Tap to aim and shoot, lift to reload and hold to skip. Use a 16:9 display mode for menus when possible.
- **SkipWarmup.** This patch helps with a freeze on some Linux systems. It skips one shader warm-up call in memory without changing game DLLs on disk. The Linux GOG touch setup uses it. For Linux Steam, build with `--amd-fix` to use it. Leave it out of the Windows GOG setup.

## Hold to skip the credits and ending video (0.3.7)

Hold signals keep a still finger active. The helper is on by default for GOG and Steam on both systems. The game still sets the time needed to skip and handles the next screen.

Starting with 0.3.7, the video after the credits also shows the skip bar when you touch the screen. Start a new hold after the video begins. In a separate Linux GOG test copy, we opened the video directly and used simulated touch to check the bar and the return to the menu. A real touch after a full playthrough and the Windows version of this change are still untested.

Look for `Loading [Touch2Aim 0.3.7]` and `Credits assist: on` in the log. The video logs `Ending opened`, `Ending touch` and `Ending closed`. To turn off help on both screens, set `TOUCH2AIM_HOD_CREDITS=0` before launch. HOD2 uses a different setting. See [how to check the credits](../../../docs/gog-windows.md#credits-test).

The player finished the game and skipped the credits by touch with 0.3.6 on [Linux GOG](../../../docs/gog-linux.md) and 0.3.4 on [Windows Steam](../../../docs/steam-windows.md). There was no full run of 0.3.4 on GOG or Linux.

## Touch shooting (0.3.5)

This change addressed aim movement after release and double shots on Windows. Update the [shared bridge](../../common/bridge.py) too. In tests with left and right taps in turn, Windows recorded 203 taps and 203 shots on GOG, and 313 taps and 311 shots on Steam. The cause of the two missing shots is unknown.

Ubuntu kept the normal input path. GOG recorded 11 taps and 11 shots. Steam recorded 13 taps and 13 shots. In all four tests, every recorded shot was in a tap frame.

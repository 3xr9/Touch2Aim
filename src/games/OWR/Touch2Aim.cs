using System;
using Virtuallyz.OperationWolf.MainMenu;
using System.Net;
using System.Net.Sockets;
using System.Text;
using BepInEx;
using HarmonyLib;
using UnityEngine;
using Virtuallyz.VRShooter.IO;

[BepInPlugin("local.touch2aim.owr", "Touch2Aim", "0.2.9")]
public sealed partial class Touch2Aim : BaseUnityPlugin {
    static Aim aim = new Aim();
    static Aim nextAim;
    static int quickRetaps;
    static UdpClient client;
    static string token;
    static Harmony patches;
    static BepInEx.Logging.ManualLogSource log;
    static CursorMouseMove cursor;
    static bool playing;
    static ScreenDuckHunt_InOutSystem input;
    static int grenadeTaps, grenadeRequests, grenadeReleases;
    static int grenadeFrame = -1;
    static float grenadeStart;
    static readonly Action<ScreenDuckHunt_InOutSystem, int> HoldGrenade =
        AccessTools.MethodDelegate<Action<ScreenDuckHunt_InOutSystem, int>>(
            AccessTools.Method(typeof(ScreenDuckHunt_InOutSystem), "HoldGrenade"));
    static readonly Action<PlayerInOutSystem, bool, int> CancelGrenade =
        AccessTools.MethodDelegate<Action<PlayerInOutSystem, bool, int>>(
            AccessTools.Method(typeof(PlayerInOutSystem), "OnGrenadeButtonCancelled"));
    static readonly Action<ScreenDuckHunt_InOutSystem, int> PressGrenade =
        AccessTools.MethodDelegate<Action<ScreenDuckHunt_InOutSystem, int>>(
            AccessTools.Method(typeof(ScreenDuckHunt_InOutSystem), "SelectGrenade"));
    static readonly Action<ScreenDuckHunt_InOutSystem, int> ReleaseGrenade =
        AccessTools.MethodDelegate<Action<ScreenDuckHunt_InOutSystem, int>>(
            AccessTools.Method(typeof(ScreenDuckHunt_InOutSystem), "UnSelectAnyGrenade"));
    static readonly Func<ScreenDuckHunt_InOutSystem, int, bool> UsesPad =
        AccessTools.MethodDelegate<Func<ScreenDuckHunt_InOutSystem, int, bool>>(
            AccessTools.Method(typeof(ScreenDuckHunt_InOutSystem), "IsUsingController"));
    static readonly Func<ScreenDuckHunt_InOutSystem, bool> CanPlay =
        AccessTools.MethodDelegate<Func<ScreenDuckHunt_InOutSystem, bool>>(
            AccessTools.Method(typeof(ScreenDuckHunt_InOutSystem), "CanUserInterfaceBeUsed"));
    static int taps, moves, updates, presses, aligned, holds, gaps;
    static float lastFrame, longest;

    void Awake() {
        token = Environment.GetEnvironmentVariable("TOUCHGAME_KEY");
        if (String.IsNullOrEmpty(token)) return;
        log = Logger;
        client = new UdpClient(new IPEndPoint(IPAddress.Loopback,
            int.Parse(Environment.GetEnvironmentVariable("TOUCHGAME_PORT"))));
        patches = new Harmony("local.touch2aim.owr");
        patches.PatchAll(typeof(Touch2Aim));
        Application.onBeforeRender += SampleFrame;
        Application.focusChanged += Focus;
        Application.quitting += Stop;
        log.LogInfo("OWR input ready. Native fire and reload.");
    }

    static MainMenuBehaviour waiting;
    static long waitSince, liftAt;
    static int liftFrame;
    static bool introDown;

    static void ClearTap() { introDown = false; liftAt = -1; }
    static void WaitForCoin(MainMenuBehaviour menu) {
        ClearTap();
        waiting = menu;
        waitSince = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        log.LogInfo("OWR intro waiting " + menu.GetType().Name);
    }
    [HarmonyPostfix, HarmonyPatch(typeof(MainMenuBehaviour_Menu), "IntroWaitInput")]
    static void WaitMenu(MainMenuBehaviour_Menu __instance) { WaitForCoin(__instance); }
    [HarmonyPostfix, HarmonyPatch(typeof(MainMenuBehaviour_3D), "IntroWaitInput")]
    static void Wait3D(MainMenuBehaviour_3D __instance) { WaitForCoin(__instance); }

    static void CoinAccepted(MainMenuBehaviour menu) {
        if (!ReferenceEquals(waiting, menu)) return;
        waiting = null;
        ClearTap();
        log.LogInfo("OWR intro native");
    }
    [HarmonyPrefix, HarmonyPatch(typeof(MainMenuBehaviour_Menu), "IntroPanelFinish")]
    static void AcceptMenu(MainMenuBehaviour_Menu __instance) { CoinAccepted(__instance); }
    [HarmonyPrefix, HarmonyPatch(typeof(MainMenuBehaviour_3D), "IntroPanelFinish")]
    static void Accept3D(MainMenuBehaviour_3D __instance) { CoinAccepted(__instance); }

    static void ReadIntro(byte phase, long stamp) {
        if (stamp < waitSince || !Application.isFocused) return;
        if (phase == 3 || phase == 5) { ClearTap(); return; }
        if (liftAt >= 0) return;
        if (phase == 0) introDown = true;
        if (phase == 2 && introDown) {
            introDown = false;
            liftAt = stamp;
            liftFrame = Time.frameCount;
            log.LogInfo("OWR intro tap");
        }
    }
    static void FinishIntro() {
        if (!waiting || liftAt < 0) return;
        long age = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - liftAt;
        if (!Application.isFocused || age > 500) { ClearTap(); return; }
        // Give native input the first chance, including a delayed mouse click.
        if (Time.frameCount - liftFrame < 2 || age < 100) return;
        var menu = waiting;
        waiting = null;
        ClearTap();
        if (!menu.isActiveAndEnabled) return;
        var finish = AccessTools.Method(menu.GetType(), "IntroPanelFinish");
        if (finish == null) { log.LogError("OWR missing intro handler"); return; }
        log.LogInfo("OWR intro assisted");
        finish.Invoke(menu, new object[]{0});
    }

    static bool windowsTouch = Environment.GetEnvironmentVariable("TOUCH2AIM_WINDOWS_TOUCH") == "1";
    static bool ignoreRight;
    static long overlapUntil = -1;
    static int ignoredRightCount;

    // Windows can report a right click before the second contact arrives.
    // Direct grenade calls from the mod and the separate G binding bypass this hook.
    [HarmonyPrefix, HarmonyPatch(typeof(ScreenView), "InvokeRemappableCommandTriggered")]
    static bool MouseGrenade(int probedCommandID, int controllerId, ButtonStateEnum buttonState,
        int wantedCommandID, ControllerAction pressedAction, ControllerAction ___MouseRightButtonPressed) {
        if (!windowsTouch || controllerId != 0 || probedCommandID != wantedCommandID ||
            pressedAction == null || !ReferenceEquals(pressedAction, ___MouseRightButtonPressed)) return true;
        if (buttonState == ButtonStateEnum.Pressed) {
            ignoreRight = false;
            if (!Active()) return true;
            Poll();
            ignoreRight = aim.Down || aim.SecondDown || DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() <= overlapUntil;
            if (ignoreRight) ignoredRightCount++;
        }
        if (!ignoreRight) return true;
        if (buttonState == ButtonStateEnum.Released) ignoreRight = false;
        return false;
    }

    static void Focus(bool focused) {
        if (!focused) { ignoreRight=false; overlapUntil=-1; }
        if (!focused) ClearTap();
        if (!focused) { aim.Cancel(); CancelThrow(); }
    }

    static void CancelThrow() {
        nextAim = null;
        if (grenadeFrame < 0) return;
        grenadeFrame = -1;
        CancelGrenade(input, true, 0);
    }

    static void SampleFrame() {
        float now = Time.realtimeSinceStartup;
        if (aim.Down && lastFrame > 0) {
            float gap = now-lastFrame;
            if (gap > .1f) gaps++;
            longest = Math.Max(gap, longest);
        }
        lastFrame = now;
        Poll();
        FinishIntro();
    }

    static bool Active() {
        return playing && Application.isFocused && Cursor.lockState == CursorLockMode.Locked;
    }

    static void Poll() {
        bool active = Active();
        if (!active) { aim.Cancel(); CancelThrow(); }
        IPEndPoint sender = null;
        for (int i=0; i<128 && client.Available>0; i++) {
            byte[] b = client.Receive(ref sender);
            if ((!active && !waiting) || b.Length != 49 || Encoding.ASCII.GetString(b,0,32) != token) continue;
            long stamp = BitConverter.ToInt64(b,32);
            long age = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - stamp;
            if (age < -50 || age > 180) { ClearTap(); aim.Cancel(); CancelThrow(); continue; }
            if (waiting && !active) { ReadIntro(b[40], stamp); continue; }
            // A synthesized click can arrive between lift and the next contact.
            if (windowsTouch && (b[40]==2 || b[40]==5 || b[40]==6 || b[40]==7))
                overlapUntil=stamp+80;
            if (b[40]==7) continue;
            if (b[40] == 3) { overlapUntil=-1; CancelThrow(); }
            if (b[40] == 0 && nextAim == null) {
                if (aim.Released) {
                    // Both fingers are up. Keep the locked target until the game
                    // has used it. Most throws can finish before this new tap.
                    quickRetaps++;
                    if (!FinishThrow()) nextAim = new Aim();
                } else CancelThrow();
            }
            if (b[40] == 0) taps++;
            if (b[40] == 1) moves++;
            if (b[40] == 5) grenadeTaps++;
            (nextAim ?? aim).Read(b[40], BitConverter.ToSingle(b,41), BitConverter.ToSingle(b,45),
                     Time.realtimeSinceStartup, stamp);
        }
    }

    [HarmonyPostfix, HarmonyPatch(typeof(ScreenDuckHunt_InOutSystem), "OnUpdate")]
    static void State(ScreenDuckHunt_InOutSystem __instance, bool ___UIMode) {
        if (input != __instance) { aim.Cancel(); CancelThrow(); }
        input = __instance;
        playing = !___UIMode && CanPlay(__instance) && !UsesPad(__instance, 0);
        if (!Active()) { aim.Cancel(); CancelThrow(); return; }
        if (grenadeFrame < 0 || Time.frameCount == grenadeFrame) return;
        if (!aim.Locked && !(aim.Down && aim.SecondDown)) { CancelThrow(); return; }
        if (!FinishThrow()) HoldGrenade(input, 0);
    }

    static bool FinishThrow() {
        // Give the game time to build the path. A last drag must reach
        // Mouse2DUpdate before the next tap can replace the target.
        if (grenadeFrame < 0 || !aim.Released || aim.Pending ||
            Time.frameCount - grenadeFrame < 2 || Time.realtimeSinceStartup - grenadeStart < .05f)
            return false;
        grenadeFrame = -1;
        ReleaseGrenade(input, 0);
        grenadeReleases++;
        aim.Cancel();
        if (nextAim != null) { aim = nextAim; nextAim = null; }
        return true;
    }

    // The game still runs its own limits, camera and weapon target updates.
    [HarmonyPostfix, HarmonyPatch(typeof(CursorMouseMove), "MouseMove")]
    static void Position(CursorMouseMove __instance, ref Vector3 ___Cursor2DPos, ref Vector3 __result) {
        if (!Active()) return;
        cursor = __instance;
        Poll();
        float x, y;
        float now = Time.realtimeSinceStartup;
        if (!aim.Apply(now, Screen.width, Screen.height, out x, out y)) {
            // The old target can expire before the game starts the throw.
            // Check the next tap against its own time limit in this frame.
            if (grenadeFrame >= 0 || nextAim == null) return;
            aim = nextAim;
            nextAim = null;
            if (!aim.Apply(now, Screen.width, Screen.height, out x, out y)) return;
        }
        ___Cursor2DPos.x = x;
        ___Cursor2DPos.y = y;
        __result = Vector3.zero;
        updates++;
        lastAimFrame = Time.frameCount;
    }

    // Mouse2DUpdate has now set the world target from the first finger.
    // Use the same press and release as the game. It checks ammo and cover.
    [HarmonyPostfix, HarmonyPatch(typeof(CursorMouseMove), "Mouse2DUpdate")]
    static void AfterAim(CursorMouseMove __instance) {
        if (!aim.Ready(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()) || cursor != __instance || lastAimFrame != Time.frameCount) return;
        aim.GrenadePending = false;
        if (grenadeFrame >= 0 || !Active() || !CanPlay(input)) return;
        grenadeFrame = Time.frameCount;
        grenadeStart = Time.realtimeSinceStartup;
        grenadeRequests++;
        PressGrenade(input, 0);
    }

    // Refresh the target if the game reads the trigger before its cursor update.
    // Never send or block a trigger event.
    [HarmonyPrefix, HarmonyPatch(typeof(ScreenDuckHunt_InOutSystem), "FirePressed")]
    static void BeforePress(int controllerId) {
        if (controllerId != 0 || !Active()) return;
        presses++;
        Poll();
        if (aim.Pending && cursor) cursor.ForceUpdatePosition();
        if (aim.Down || updates > 0 && lastAimFrame == Time.frameCount) aligned++;
    }

    static int lastAimFrame = -1;
    [HarmonyPrefix, HarmonyPatch(typeof(ScreenDuckHunt_InOutSystem), "FireHold")]
    static void BeforeHold(int controllerId) {
        if (controllerId != 0 || !Active()) return;
        Poll();
        if (aim.Pending && cursor) cursor.ForceUpdatePosition();
        if (aim.Down) holds++;
    }

    static void Stop() {
        Application.onBeforeRender -= SampleFrame;
        Application.focusChanged -= Focus;
        Application.quitting -= Stop;
        log.LogInfo("OWR taps="+taps+" moves="+moves+" updates="+updates+" presses="+presses+
            " withAim="+aligned+" holdFrames="+holds+" gapsOver100ms="+gaps+
            " maxTouchGapMs="+(longest*1000).ToString("F0"));
        log.LogInfo("OWR secondTaps="+grenadeTaps+" grenadeRequests="+grenadeRequests+
            " releases="+grenadeReleases+" quickRetaps="+quickRetaps);
        log.LogInfo("OWR suppressed right clicks="+ignoredRightCount);
        patches.UnpatchSelf();
        client.Close();
    }
}

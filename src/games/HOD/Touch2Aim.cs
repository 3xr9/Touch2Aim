using System;
using System.Collections.Generic;
using System.Reflection.Emit;
using System.Net;
using System.Net.Sockets;
using BepInEx;
using HarmonyLib;
using UnityEngine;

[BepInPlugin("local.touch2aim.hod","Touch2Aim","0.3.7")]
public class Touch2Aim : BaseUnityPlugin {
    static Touch2Aim instance;
    static UdpClient client;
    static string token;
    static int lastFrame=-1, pressed=-1, moved=-1, count;
    static Vector2 pos;
    static bool held;
    static float last;
    static readonly ReleaseGate gate=new ReleaseGate();
    static int autoCount, manualCount, success, declined, lastAuto=-1;
    static readonly HoldGate hold=new HoldGate();
    static int holds;
    Harmony patches;
    void OnApplicationFocus(bool focused){if(!focused){hold.Clear();gate.Cancel();held=false;touchFrame=-1;}}

    void Awake(){
        token=Environment.GetEnvironmentVariable("TOUCHGAME_KEY");
        if(string.IsNullOrEmpty(token))return;
        instance=this;
        client=new UdpClient(new IPEndPoint(IPAddress.Loopback,int.Parse(Environment.GetEnvironmentVariable("TOUCHGAME_PORT"))));
        patches=new Harmony("local.touch2aim.hod");
        patches.PatchAll(typeof(Touch2Aim));
        bool credits=Environment.GetEnvironmentVariable("TOUCH2AIM_HOD_CREDITS")!="0";
        if(credits)patches.PatchAll(typeof(CreditsInput));
        Logger.LogInfo("Credits assist: "+(credits ? "on" : "off"));
        windowsTouch=Environment.GetEnvironmentVariable("TOUCH2AIM_WINDOWS_TOUCH")=="1";
        Logger.LogInfo("Input ready, player 1 only; Windows touch routing="+windowsTouch);
    }
    void OnDestroy(){
        if(patches!=null){
            Logger.LogInfo("Aim totals taps="+count+" shots="+shots+" offTapFrame="+otherShots+" nativeButtons="+buttons+" duplicates="+duplicates);
            Logger.LogInfo("Reload totals: release="+autoCount+" manual="+manualCount+" accepted="+success+" declined="+declined);
            Logger.LogInfo("Touch holds read by game="+holds);
            patches.UnpatchSelf();
        }
        if(client!=null)client.Close();
    }
    [HarmonyPrefix,HarmonyPatch(typeof(HD_InputManager),"Update")]
    static void Poll(){
        int f=Time.frameCount;
        if(lastFrame==f)return;
        lastFrame=f;
        if(!Application.isFocused){hold.Clear();gate.Cancel();held=false;}
        if(Time.realtimeSinceStartup-last>1)held=false;
        IPEndPoint sender=null;
        for(int i=0;i<128 && client.Available>0;i++){
            byte[] msg=client.Receive(ref sender);
            if(msg.Length!=49 || System.Text.Encoding.ASCII.GetString(msg,0,32)!=token)continue;
            long age=(DateTime.UtcNow.Ticks-621355968000000000L)/10000-BitConverter.ToInt64(msg,32);
            if(!Application.isFocused || age>180 || age< -50){hold.Clear();gate.Cancel();held=false;continue;}
            int phase=msg[40];
            if(phase==4){
                // A still finger sends hold signals without a move.
                last=Time.realtimeSinceStartup;
                hold.Pulse(last);
                continue;
            }
            if(phase==0 || phase==2)hold.Clear();
            if(phase==3){hold.Clear();gate.Cancel();held=false;continue;}
            if(phase==2){gate.End(f);held=false;upFrame=f;continue;}
            if(phase==0){gate.Begin(f);pressed=f;held=true;}
            if(!held)continue;
            last=Time.realtimeSinceStartup;
            pos=new Vector2(BitConverter.ToSingle(msg,41),BitConverter.ToSingle(msg,45));
        }
    }
    // The ending video uses another instance of the same controller.
    static class CreditsInput {
        public static bool Ending {get; private set;}
        static string ScreenName {get{return Ending ? "Ending" : "Credits";}}
        static HD_SkipController controller;
        static int lastPress;
        static float started;
        static bool tracking;

        [HarmonyPostfix,HarmonyPatch(typeof(HD_CreditsManager),"OnEnable")]
        static void Begin(HD_SkipController ___skip) {
            Open(___skip,false);
        }

        [HarmonyPostfix,HarmonyPatch(typeof(HD_EndingManager),"Start")]
        static void BeginEnding(HD_SkipController ___skip) {
            Open(___skip,true);
        }

        [HarmonyPrefix,HarmonyPatch(typeof(HD_EndingManager),"OnDestroy")]
        static void EndEnding(HD_SkipController ___skip) { End(___skip); }

        static void Open(HD_SkipController skip,bool ending) {
            if(ReferenceEquals(skip,null))return;
            controller=skip;
            Ending=ending;
            lastPress=pressed;
            tracking=false;
            instance.Logger.LogInfo(ScreenName+" opened");
        }

        [HarmonyPrefix,HarmonyPatch(typeof(HD_CreditsManager),"OnDisable")]
        static void Disable(HD_SkipController ___skip) { End(___skip); }

        [HarmonyPrefix,HarmonyPatch(typeof(HD_CreditsManager),"endCredits")]
        static void End(HD_SkipController ___skip) {
            if(ReferenceEquals(controller,null) || !ReferenceEquals(controller,___skip))return;
            controller=null;
            tracking=false;
            instance.Logger.LogInfo(ScreenName+" closed");
            Ending=false;
        }

        [HarmonyPrefix,HarmonyPatch(typeof(HD_SkipController),"LateUpdate")]
        static void BeforeTimer(HD_SkipController __instance,ref bool ___anyInputReceived,
                                ref bool ___skipInputReceived,float ___skipTimer,float ___skipDuration) {
            if(!ReferenceEquals(controller,__instance))return;
            Poll();
            float now=Time.realtimeSinceStartup;
            bool down=lastPress!=pressed;
            lastPress=pressed;
            if(!held || !Application.isFocused) {
                tracking=false;
                return;
            }
            if(down) {
                tracking=true;
                started=now;
                ___anyInputReceived=true;
                instance.Logger.LogInfo(ScreenName+" touch, duration="+___skipDuration+" timer="+___skipTimer);
            }
            // Count from contact like a mouse button. The first pulse is due at 300 ms.
            // The game still owns the timer, threshold and transition.
            if(tracking && now-started>.45f && !hold.Active(now))tracking=false;
            if(tracking)___skipInputReceived=true;
        }
    }
    // The game has separate global and per-player hold queries.
    // Poll here too for scenes without a normal gameplay Update.
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"IsHoldingSkip",new Type[]{})]
    static void GlobalHold(ref bool __result){AddHold(ref __result);}
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"IsHoldingSkip",new Type[]{typeof(PlayerType)})]
    static void PlayerHold(PlayerType __0,ref bool __result){
        if((int)__0==0)AddHold(ref __result);
    }
    static void AddHold(ref bool result){
        Poll();
        if(!Application.isFocused || !hold.Active(Time.realtimeSinceStartup))return;
        result=true;
        if(hold.FirstRead()){
            holds++;
            if(holds<=12)instance.Logger.LogInfo("Touch HOLD read #"+holds);
        }
    }
    static int upFrame=-1,shots,otherShots,buttons;
    static bool windowsTouch;
    static readonly bool aimTrace=Environment.GetEnvironmentVariable("TOUCH2AIM_AIM_TRACE")=="1";
    static int touchFrame=-1,duplicates;
    static Vector3 before,previous;
    static bool One(HD_Player p){return p!=null && (int)p.ThisPlayer==0 && p.Crosshair!=null;}
    [HarmonyPrefix,HarmonyPatch(typeof(HD_InputManager),"handleAiming")]
    static bool AimStart(HD_Player __0){
        if(!One(__0))return true;
        if(aimTrace)before=__0.Crosshair.Position;
        int f=Time.frameCount;
        // Unity can report the same finger as a mouse after Raw Input reports up.
        // Let the Aim postfix handle this contact, including the Unity Ended frame.
        bool owns=windowsTouch && Application.isFocused &&
                  HodTouchRoute.Owns(f,pressed,upFrame,held,Input.touchCount);
        touchFrame=owns ? f : -1;
        return !owns;
    }
    [HarmonyPostfix,HarmonyPatch(typeof(HD_Weapon),"Fire")]
    static void FireResult(HD_Weapon __instance,bool __result){
        if(!One(__instance.Owner))return;
        int f=Time.frameCount;
        bool touch=pressed==f && moved==f;
        if(__result){shots++;if(!touch)otherShots++;}
        if(aimTrace && shots<=200)instance.Logger.LogInfo("Shot f="+f+" ok="+__result+" tapFrame="+touch+" pos="+__instance.Owner.Crosshair.Position+" lastDown="+pressed+" up="+upFrame);
    }
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"handleAiming")]
    static void Aim(HD_Player __0){
        int f=Time.frameCount;
        if(__0==null || (int)__0.ThisPlayer!=0 || __0.Crosshair==null)return;
        gate.Gameplay(f);
        if(aimTrace && count<160 && pressed>=0){
            Vector3 native=__0.Crosshair.Position;
            if(pressed==f || upFrame==f || native!=before || before!=previous)
                instance.Logger.LogInfo("Aim f="+f+" down="+pressed+" up="+upFrame+" held="+held+" before="+before+" native="+native);
            previous=native;
        }
        if(!held && pressed!=f)return;
        Vector2 target=new Vector2(pos.x*Screen.width,(1-pos.y)*Screen.height);
        __0.Crosshair.MoveWithStepInSpaceScreen(target,100000f);
        if(aimTrace && count<160){
            previous=__0.Crosshair.Position;
            if(pressed==f)instance.Logger.LogInfo("Target f="+f+" tap="+target+" aim="+previous);
        }
        moved=f;
        if(pressed==f)count++;
    }
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"GetReloadDown")]
    static void ReloadInput(PlayerType __0,ref bool __result){
        if((int)__0!=0)return;
        int f=Time.frameCount;
        if(__result)manualCount++;
        if(gate.Consume(f)){
            __result=true;
            lastAuto=f;
            autoCount++;
        }
    }
    [HarmonyPostfix,HarmonyPatch(typeof(HD_Weapon),"Reload")]
    static void ReloadResult(HD_Weapon __instance,bool __result){
        if(__instance==null || __instance.Owner==null || (int)__instance.Owner.ThisPlayer!=0)return;
        if(__result)success++;else declined++;
        if(success+declined<=40)instance.Logger.LogInfo(
            "Reload "+(lastAuto==Time.frameCount?"release":"game/manual")+" accepted="+__result+
            " ammo="+__instance.Ammo+"/"+__instance.MagazineSize+" duration="+__instance.ReloadTime+
            " taps="+count+" releases="+autoCount+" manual="+manualCount);
    }
    // A touch-only launch can leave Rewired without an active controller.
    // Restrict fallback to the game's player-input call site, never change device assignments.
    static bool fallbackLogged;
    static Rewired.Controller ActiveForTouch(Rewired.Player.ControllerHelper devices,PlayerType player){
        var active=devices.GetLastActiveController();
        if(active!=null || (int)player!=0 || !Application.isFocused ||
           pressed<0)return active;
        var mouse=devices.Mouse ?? Rewired.ReInput.controllers.Mouse;
        if(!fallbackLogged && mouse!=null){
            fallbackLogged=true;
            instance.Logger.LogInfo("Touch using mouse input path (no active controller)");
        }
        return mouse;
    }
    [HarmonyTranspiler,HarmonyPatch(typeof(HD_InputManager),"handleSendingInput")]
    static IEnumerable<CodeInstruction> ControllerForTouch(IEnumerable<CodeInstruction> instructions){
        foreach(var op in instructions){
            var method=op.operand as System.Reflection.MethodInfo;
            if(op.opcode==OpCodes.Callvirt && method!=null &&
               method.DeclaringType==typeof(Rewired.Player.ControllerHelper) &&
               method.Name=="GetLastActiveController" && method.ReturnType==typeof(Rewired.Controller)
               && method.GetParameters().Length==0){
                yield return new CodeInstruction(OpCodes.Ldarg_2);
                yield return new CodeInstruction(OpCodes.Call,AccessTools.Method(typeof(Touch2Aim),"ActiveForTouch"));
            }else yield return op;
        }
    }
    // Rewired does not dispatch a button event for Linux touch on the title.
    static HD_PressAnyKeyDisplay title;
    static bool titleTap;
    static readonly System.Reflection.MethodInfo titleInput=AccessTools.Method(typeof(HD_PressAnyKeyDisplay),"onInputReceived");
    [HarmonyPostfix,HarmonyPatch(typeof(HD_PressAnyKeyDisplay),"OnEnable")]
    static void TitleShown(HD_PressAnyKeyDisplay __instance){title=__instance;}
    [HarmonyPrefix,HarmonyPatch(typeof(HD_PressAnyKeyDisplay),"OnDisable")]
    static void TitleHidden(HD_PressAnyKeyDisplay __instance){if(title==__instance)title=null;}
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"GetAnyButton",new Type[]{})]
    static void TitleButton(ref bool __result){if(titleTap)__result=true;}
    void Update(){
        // The title can still be active behind the ending video.
        if(CreditsInput.Ending)return;
        if(title==null || !title.isActiveAndEnabled || !Application.isFocused || titleInput==null)return;
        Poll();
        if(pressed!=Time.frameCount)return;
        ConsumePrompt();
        titleTap=true;
        try {
            // The game's handler ignores the event payload, checks for input and runs its own fade.
            titleInput.Invoke(title,new object[]{null});
            Logger.LogInfo("Title tap");
        } finally {titleTap=false;}
    }
    static void ConsumePrompt(){
        pressed=-1;held=false;gate.Cancel();hold.Clear();
    }
    // Only the ready prompt asks for a shot without a gameplay crosshair.
    static bool checkingReady;
    [HarmonyPrefix,HarmonyPatch(typeof(HD_ReadyCheckPanel),"listenForConventionalInput")]
    static void EnterReady(PlayerType __1, bool ___isMultiplayer){
        checkingReady=!___isMultiplayer && (int)__1==0;
        if(checkingReady)Poll();
    }
    [HarmonyFinalizer,HarmonyPatch(typeof(HD_ReadyCheckPanel),"listenForConventionalInput")]
    static void LeaveReady(){checkingReady=false;}
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"GetShootDown")]
    static void Down(PlayerType __0,ref bool __result){
        if(checkingReady && (int)__0==0 && Application.isFocused && pressed==Time.frameCount){
            instance.Logger.LogInfo("Ready tap, native="+__result);
            ConsumePrompt();
            __result=true;
            return;
        }
        Button(__0,ref __result);
    }
    [HarmonyPostfix,HarmonyPatch(typeof(HD_InputManager),"GetShoot")]
    static void Button(PlayerType __0,ref bool __result){
        if((int)__0!=0)return;
        int f=Time.frameCount;
        bool tap=moved==f && pressed==f;
        bool owned=touchFrame==f && !checkingReady;
        if(__result){
            buttons++;
            if(owned && !tap)duplicates++;
            if(aimTrace && buttons<=60)instance.Logger.LogInfo("Native button f="+f+" touchOwned="+owned+" touches="+Input.touchCount);
        }
        __result=HodTouchRoute.Shoot(owned,tap,__result);
    }
}

public static class HodTouchRoute {
    public static bool Owns(int frame,int pressed,int released,bool held,int touchCount){
        return pressed>=0 && (held || pressed==frame || released==frame || touchCount>0);
    }
    public static bool Shoot(bool touchOwnsFrame,bool newTap,bool native){
        return newTap || (!touchOwnsFrame && native);
    }
}

// One genuine up after a gameplay tap. Silent cancellation on lost focus,
// expired events, leaving gameplay, or a second contact replacing the first.
public sealed class ReleaseGate {
    int begin=-1, release=-1, lastPlay=-1;
    bool armed;
    public void Cancel(){begin=release=lastPlay=-1;armed=false;}
    public void Begin(int frame){Cancel();begin=frame;}
    public void End(int frame){if(begin>=0)release=frame;}
    public void Gameplay(int frame){
        if(begin==frame)armed=true;
        if(lastPlay>=0 && frame-lastPlay>1){Cancel();return;}
        lastPlay=frame;
    }
    public bool Consume(int frame){
        if(release<0)return false;
        bool ok=armed && release==frame && lastPlay==frame;
        Cancel();
        return ok;
    }
}

// Heartbeats keep an unmoving finger active. Expire on bridge loss.
public sealed class HoldGate {
    float until=-1;
    bool read;
    public void Clear(){until=-1;read=false;}
    public void Pulse(float now){until=now+.30f;}
    public bool Active(float now){return now<until;}
    public bool FirstRead(){if(read)return false;read=true;return true;}
}

using MegaPixel.Input;
using System;
using System.Net;
using System.Net.Sockets;
using BepInEx;
using HarmonyLib;
using UnityEngine;

[BepInPlugin("local.touch2aim.hod2","Touch2Aim","0.1.6")]
public partial class Touch2Aim : BaseUnityPlugin {
    static bool menuAssist;
    static BepInEx.Logging.ManualLogSource trace;
    static UdpClient client;
    static string token;
    static int lastFrame=-1, pressed=-1, count;
    static Vector2 pos;
    static bool held;
    static float last;
    static readonly ReleaseGate gate=new ReleaseGate();
    static int autoCount;
    static readonly HoldGate hold=new HoldGate();
    static int holds, pulses, stale;
    static float sampleStart, lastPoll, longest;
    static int frames, slow;
    static void Sample(float now){
        float gap=now-lastPoll;
        lastPoll=now;
        if(sampleStart==0){sampleStart=now;return;}
        frames++;
        if(gap>.1f)slow++;
        longest=Math.Max(longest,gap);
        if(now-sampleStart<3)return;
        trace.LogInfo("Frames/s="+(frames/(now-sampleStart)).ToString("F1")+
            " max_ms="+(longest*1000).ToString("F0")+" over100="+slow+
            " scale="+Time.timeScale+" hold_packets="+pulses+" stale="+stale);
        sampleStart=now;
        frames=slow=pulses=stale=0;
        longest=0;
    }
    static Harmony patches;
    static void OnApplicationFocus(bool focused){if(!focused){hold.Clear();gate.Cancel();held=false;MenuContact(3,pos);}}

    void Awake(){
        token=Environment.GetEnvironmentVariable("TOUCHGAME_KEY");
        if(string.IsNullOrEmpty(token))return;
        trace=Logger;
        if(rayFrame==null || rayFrame.FieldType!=typeof(int) || rayFrame.IsStatic || rayFrame.IsInitOnly){
            trace.LogError("Unsupported CR_Crosshair ray cache; touch input disabled");
            return;
        }
        client=new UdpClient(new IPEndPoint(IPAddress.Loopback,int.Parse(Environment.GetEnvironmentVariable("TOUCHGAME_PORT"))));
        patches=new Harmony("local.touch2aim.hod2");
        patches.PatchAll(typeof(Touch2Aim));
        menuAssist=Environment.GetEnvironmentVariable("TOUCH2AIM_HOD2_MENU")!="0";
        if(menuAssist)patches.PatchAll(typeof(MenuPress));
        trace.LogInfo("Menu assist: "+(menuAssist ? "on" : "off"));
        bool credits=Environment.GetEnvironmentVariable("TOUCH2AIM_HOD2_CREDITS")=="1";
        if(credits)patches.PatchAll(typeof(CreditsInput));
        trace.LogInfo("Credits assist: "+(credits ? "on" : "off"));
        Application.focusChanged+=OnApplicationFocus;
        Application.onBeforeRender+=Poll;
        // Keep input active when the first scene closes.
        Application.quitting+=Shutdown;
        trace.LogInfo("Input ready, player 1 only");
    }
    static void Shutdown(){
        Application.focusChanged-=OnApplicationFocus;
        Application.onBeforeRender-=Poll;
        Application.quitting-=Shutdown;
        if(patches!=null){
            trace.LogInfo("Weapon total fire="+fireOK+" reload="+reloadOK+" downs="+taps);
            trace.LogInfo("Shots from touch calls="+touchShots);
            trace.LogInfo("Native fire calls blocked during touch="+blockedShots);
            trace.LogInfo("Touch ray refreshes="+refreshes+" changed="+changedRays);
            trace.LogInfo("Fire inputs="+count+" reload inputs="+autoCount);
            trace.LogInfo("Touch holds read by game="+holds);
            patches.UnpatchSelf();
        }
        if(client!=null){client.Close();client=null;}
    }

    static void Poll(){
        if(client==null)return;
        int f=Time.frameCount;
        if(lastFrame==f)return;
        lastFrame=f;
        Sample(Time.realtimeSinceStartup);
        if(!Application.isFocused){hold.Clear();gate.Cancel();held=false;}
        if(Time.realtimeSinceStartup-last>1)held=false;
        IPEndPoint sender=null;
        for(int i=0;i<128 && client.Available>0;i++){
            byte[] msg=client.Receive(ref sender);
            if(msg.Length!=49 || System.Text.Encoding.ASCII.GetString(msg,0,32)!=token)continue;
            long age=(DateTime.UtcNow.Ticks-621355968000000000L)/10000-BitConverter.ToInt64(msg,32);
            if(!Application.isFocused || age>180 || age< -50){
                stale++;
                MenuContact(3,pos);
                hold.Clear();gate.Cancel();held=false;continue;
            }
            int phase=msg[40];
            if(menuAssist && (phase==2 || phase==3))MenuContact(phase,pos);
            if(phase==4){
                pulses++;
                last=Time.realtimeSinceStartup;
                hold.Pulse(last);
                continue;
            }
            if(phase==0 || phase==2)hold.Clear();
            if(phase==3){hold.Clear();gate.Cancel();held=false;continue;}
            if(phase==2){gate.End(f);held=false;continue;}
            if(phase==0){if(++taps<=5||taps%50==0)trace.LogInfo("Down "+taps);gate.Begin(f);pressed=f;held=true;}
            if(!held)continue;
            last=Time.realtimeSinceStartup;
            pos=new Vector2(BitConverter.ToSingle(msg,41),BitConverter.ToSingle(msg,45));
            if(menuAssist && phase==0)MenuContact(phase,pos);
        }
        if(menuAssist)MenuTick();
    }
    // The ending video uses another instance of the same controller.
    static class CreditsInput {
        static HD_SkipController controller;
        static int lastPress;
        static float started;
        static bool tracking;

        [HarmonyPostfix,HarmonyPatch(typeof(CR_CreditsManager),"OnEnable")]
        static void Begin(HD_SkipController ___skip) {
            controller=___skip;
            lastPress=pressed;
            tracking=false;
            trace.LogInfo("Credits opened");
        }

        [HarmonyPrefix,HarmonyPatch(typeof(CR_CreditsManager),"OnDisable")]
        static void Disable(HD_SkipController ___skip) { End(___skip); }

        [HarmonyPrefix,HarmonyPatch(typeof(CR_CreditsManager),"endCredits")]
        static void End(HD_SkipController ___skip) {
            if(ReferenceEquals(controller,null) || !ReferenceEquals(controller,___skip))return;
            controller=null;
            tracking=false;
            trace.LogInfo("Credits closed");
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
                trace.LogInfo("Credits touch, duration="+___skipDuration+" timer="+___skipTimer);
            }
            // Count from contact like a mouse button. The first pulse is due at 300 ms.
            // The game still owns the timer, threshold and transition.
            if(tracking && now-started>.45f && !hold.Active(now))tracking=false;
            if(tracking)___skipInputReceived=true;
        }
    }

    static int fireOK, reloadOK, taps, touchShots;
    static bool sendingFire;
    [HarmonyPostfix,HarmonyPatch(typeof(CR_Weapon),"Fire")]
    static void Shot(CR_Weapon __instance, bool __result){
        if(__result&&__instance.Owner!=null&&__instance.Owner.Id==0){
            if(sendingFire)touchShots++;
            if(++fireOK<=3||fireOK%50==0)trace.LogInfo("Weapon fired "+fireOK);
        }
    }
    [HarmonyPostfix,HarmonyPatch(typeof(CR_Weapon),"Reload")]
    static void Loaded(CR_Weapon __instance, bool __result){
        if(__result&&__instance.Owner!=null&&__instance.Owner.Id==0){
            if(++reloadOK<=3||reloadOK%50==0)trace.LogInfo("Weapon reload "+reloadOK);
        }
    }
    // SetPosition moves the reticle but get_Ray caches the first ray of the frame.
    // Only invalidate an existing same-frame ray for the player about to shoot.
    static readonly System.Reflection.FieldInfo rayFrame=AccessTools.Field(typeof(CR_Crosshair),"lastRayUpdateFrame");
    static int refreshes, changedRays;
    static void RefreshTouchRay(CR_Crosshair sight,int frame){
        if((int)rayFrame.GetValue(sight)!=frame)return;
        Ray oldRay=sight.Ray;
        rayFrame.SetValue(sight,unchecked(frame-1));
        Ray newRay=sight.Ray;
        refreshes++;
        bool changed=oldRay.direction!=newRay.direction || oldRay.origin!=newRay.origin;
        if(changed)changedRays++;
        if(refreshes<=5 || refreshes%100==0)
            trace.LogInfo("Touch ray refreshed frame="+frame+" changed="+changed);
    }
    // The game may call Fire before Aim or one frame after a tap.
    // Keep the call from Aim and let other players use normal input.
    [HarmonyPrefix,HarmonyPatch(typeof(CR_Player),"Fire")]
    internal static bool AllowFire(CR_Player __instance){
        if(sendingFire || __instance.Id!=0 || !Application.isFocused ||
           !CanAim(__instance,MP_InputManager.ActiveInputMaps))return true;
        Poll();
        if(pressed!=Time.frameCount && !held)return true;
        blockedShots++;
        return false;
    }

    static bool CanAim(CR_Player player,InputMapsFlag mode){
        return (mode & InputMapsFlag.Gameplay)!=0 && CR_ReadyCheckPanel.ArePlayersReady &&
               player.Crosshair!=null && player.IsActiveAndAlive;
    }

    static int blockedShots;
    static int applied=-1;
    static InputMapsFlag maps;
    [HarmonyPostfix,HarmonyPatch(typeof(CR_Player),"handleMovingCrosshair")]
    static void Aim(CR_Player __instance){
        if(__instance.Id!=0)return;
        Poll();
        int f=Time.frameCount;
        var mode=MP_InputManager.ActiveInputMaps;
        if(mode!=maps){maps=mode;trace.LogInfo("Maps "+mode);}
        if(!CanAim(__instance,mode)){
            gate.Cancel();return;
        }
        if(applied==f)return;
        applied=f;
        gate.Gameplay(f);
        if(held || pressed==f){
            // The center is (0, 0). The top right is (1, 1).
            __instance.SetAim(new Vector2(pos.x*2-1,1-pos.y*2));
            if(pressed==f){
                RefreshTouchRay(__instance.Crosshair,f);
                sendingFire=true;
                try { __instance.Fire(); count++; }
                finally { sendingFire=false; }
                if(count<=10 || count%50==0)trace.LogInfo("Tap "+count+" "+pos+" -> "+__instance.Crosshair.RectPosition);
            }
        }
        if(gate.Consume(f)){
            __instance.Reload(); autoCount++;
            if(autoCount<=5 || autoCount%50==0) trace.LogInfo("Release "+autoCount);
        }
    }
    [HarmonyPostfix,HarmonyPatch(typeof(MP_InputManager),"IsAnyPlayerHoldingSkip")]
    static void Skip(ref bool __result){
        ReadHold(ref __result);
    }
    [HarmonyPostfix,HarmonyPatch(typeof(MP_PlayerInput),"get_IsHoldingSkip")]
    static void PlayerSkip(MP_PlayerInput __instance,ref bool __result){
        if(__instance.Id==0)ReadHold(ref __result);
    }
    static void ReadHold(ref bool __result){
        Poll();
        if(!Application.isFocused||!hold.Active(Time.realtimeSinceStartup))return;
        __result=true;
        if(hold.FirstRead()){holds++;trace.LogInfo("HOLD "+holds);}
    }
    [HarmonyPostfix,HarmonyPatch(typeof(MP_PlayerInput),"GetReady")]
    static void Ready(MP_PlayerInput __instance,ref bool __result){
        Poll();
        if(__instance.Id==0&&pressed==Time.frameCount){
            __result=true;trace.LogInfo("Ready tap");
        }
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

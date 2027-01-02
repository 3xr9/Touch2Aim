using Virtuallyz.VRShooter.IO;
using System;
using UnityEngine;
using Virtuallyz.OperationWolf.MainMenu;
namespace Virtuallyz.OperationWolf.MainMenu {
    class MainMenuBehaviour {
        public bool isActiveAndEnabled = true;
        public static implicit operator bool(MainMenuBehaviour obj) { return obj != null; }
        public int calls;
        public void IntroPanelFinish(int player) { calls++; }
    }
    class MainMenuBehaviour_Menu : MainMenuBehaviour {}
    class MainMenuBehaviour_3D : MainMenuBehaviour {}
}

namespace UnityEngine {
    struct Vector3 {
        public float x,y;
        public static Vector3 zero { get { return new Vector3(); } }
    }
    static class Screen { public static int width=1920, height=1200; }
    enum CursorLockMode { None, Locked }
    static class Cursor { public static CursorLockMode lockState=CursorLockMode.Locked; }
}
namespace HarmonyLib {
    static partial class AccessTools {
        public static System.Reflection.MethodInfo Method(Type type,string name) {
            return type.GetMethod(name);
        }
        public static T MethodDelegate<T>(System.Reflection.MethodInfo method) {
            return (T)(object)Delegate.CreateDelegate(typeof(T),method);
        }
    }
}
namespace Virtuallyz.VRShooter.IO {
    class ScreenView {}
    delegate void ControllerAction(int id);
    enum ButtonStateEnum { Idle, Pressed, Hold, Released }
    class PlayerInOutSystem {
        public int cancels;
        public void OnGrenadeButtonCancelled(bool right,int id){cancels++;}
    }
    class ScreenDuckHunt_InOutSystem : PlayerInOutSystem {
        public int held;
        public void HoldGrenade(int id){held++;}
        public bool active=true;
        public bool CanUserInterfaceBeUsed(){return active;}
        public string buttons="";
        public void SelectGrenade(int id){buttons+="+"+id;}
        public float releasedX;
        public void UnSelectAnyGrenade(int id){releasedX=Touch2Aim.CurrentX;buttons+="-"+id;}
        public bool pad;
        public bool IsUsingController(int id){return pad;}
    }
    class CursorMouseMove {
        public Vector3 point, delta;
        public static implicit operator bool(CursorMouseMove obj){return obj!=null;}
        public void ForceUpdatePosition(){Touch2Aim.Move(this);}
    }
}
public partial class Touch2Aim {
    internal static float CurrentX { get { return aim.X; } }
    internal static void Move(CursorMouseMove c) { Position(c,ref c.point,ref c.delta); AfterAim(c); }
    // Give the bridge and the game the same test clock.
    struct DateTimeOffset {
        public static DateTimeOffset UtcNow { get { return new DateTimeOffset(); } }
        public long ToUnixTimeMilliseconds() { return (long)Math.Round(Time.realtimeSinceStartup * 1000); }
    }
    static void Touch(byte phase, float x=.5f, float y=.5f) {
        Packet(phase,x,y);
        var stamp = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        BitConverter.GetBytes(stamp).CopyTo(System.Linq.Enumerable.Last(client.packets),32);
    }
    static void HoldSecond(CursorMouseMove c) {
        Touch(5); Move(c);
        Time.realtimeSinceStartup += .2f;
        Move(c);
    }
    static void TestAimTimeout(ScreenDuckHunt_InOutSystem game, CursorMouseMove c) {
        foreach (bool win in new[]{false,true})
        foreach (byte first in new byte[]{2,6})
        foreach (bool freshTap in new[]{false,true}) {
            Focus(false);
            windowsTouch=win;
            int requests=grenadeRequests, releases=grenadeReleases;
            Touch(0,.25f); Touch(5); SampleFrame();
            Time.realtimeSinceStartup+=.21f;
            Touch(first); Touch((byte)(8-first)); Touch(0,.75f); Touch(2);
            SampleFrame();
            Check(aim.Released && nextAim!=null && grenadeFrame<0,"throw waiting for mouse update");

            // Keep reading touch while the game skips mouse updates.
            Time.realtimeSinceStartup+=.7f;
            Frame();
            if (freshTap) { Touch(0,.5f); Touch(2); SampleFrame(); }
            c.point.x=99;
            Move(c); State(game,false);
            Check(c.point.x==(freshTap ? 0 : 99),"use only a fresh tap after timeout");
            int hits=0;
            for (int i=0;i<10;i++) {
                Frame();
                bool left=i%2==0;
                Touch(0,left ? .25f : .75f); Touch(2); SampleFrame();
                Move(c); State(game,false);
                if (c.point.x==(left ? -320 : 320)) hits++;
            }
            Check(hits==10,"aim after timeout: "+hits+"/10");
            Check(nextAim==null && grenadeFrame<0 && requests==grenadeRequests &&
                  releases==grenadeReleases,"no late grenade after timeout");
        }
        Console.WriteLine("OWR timeout, stale and fresh taps, both lift orders and platforms OK");
    }
    static void Main() {
        token=new string('a',32);
        client=new UdpClient(null);
        log=new BepInEx.Logging.ManualLogSource();
        var menu=new MainMenuBehaviour_Menu();
        WaitMenu(menu);
        Touch(0); Touch(2); SampleFrame();
        Frame(); AcceptMenu(menu); menu.IntroPanelFinish(0);
        for(int i=0;i<12;i++){Frame();SampleFrame();}
        Check(menu.calls==1,"native input wins");
        var other=new MainMenuBehaviour_3D();
        Wait3D(other);
        Touch(0); Touch(2); SampleFrame();
        Frame(); SampleFrame();
        Check(other.calls==0,"defer coin");
        for(int i=0;i<12;i++){Frame();SampleFrame();}
        Touch(0); Touch(2); SampleFrame();
        Check(other.calls==1,"fallback once");
        WaitMenu(menu); Touch(0);Touch(2);SampleFrame();Focus(false);
        for(int i=0;i<12;i++){Frame();SampleFrame();}
        Check(menu.calls==1,"cancel on focus loss");
        AcceptMenu(menu);
        Console.WriteLine("OWR intro native, fallback, focus OK");
        // Native input may finish the intro during the grace period on Linux.
        foreach (bool win in new[]{false,true}) {
            windowsTouch=win;
            var delayed=new MainMenuBehaviour_Menu();
            WaitMenu(delayed);
            Touch(0); Touch(2); SampleFrame();
            for(int i=0;i<6;i++){Frame(); SampleFrame();}
            Check(delayed.calls==0,"wait for delayed native input");
            AcceptMenu(delayed); delayed.IntroPanelFinish(0);
            for(int i=0;i<10;i++){Frame(); SampleFrame();}
            Check(delayed.calls==1,"native delayed input only once");
            var disabled=new MainMenuBehaviour_3D();
            Wait3D(disabled); Touch(0); Touch(2); SampleFrame();
            disabled.isActiveAndEnabled=false;
            for(int i=0;i<10;i++){Frame(); SampleFrame();}
            Check(disabled.calls==0,"do not advance an inactive menu");
            var multi=new MainMenuBehaviour_Menu();
            WaitMenu(multi); Touch(0); Touch(5); Touch(2); Touch(6); SampleFrame();
            for(int i=0;i<10;i++){Frame(); SampleFrame();}
            Check(multi.calls==0,"no assisted multi-touch intro");
            Touch(0); Touch(2); SampleFrame();
            Time.realtimeSinceStartup+=.55f;
            Frame(); Frame(); SampleFrame();
            Check(multi.calls==0,"stale intro cannot advance");
            AcceptMenu(multi);
        }
        Console.WriteLine("OWR delayed native input, inactive menu, multitouch and stale intro OK");
        var game=new ScreenDuckHunt_InOutSystem();
        var c=new CursorMouseMove();
        State(game,false);
        ControllerAction right = id => {};
        ControllerAction key = id => {};
        windowsTouch=true;
        // Replay the three observed right clicks ahead of phase 5.
        foreach (var pair in new int[][] {new[]{50,2}, new[]{83,2}, new[]{13,1}}) {
            Touch(0);
            Time.realtimeSinceStartup+=pair[0]*.001f;
            Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"early right press");
            Check(MouseGrenade(2,0,ButtonStateEnum.Pressed,2,key,right),"G during touch");
            Time.realtimeSinceStartup+=pair[1]*.001f;
            Touch(5); Poll();
            Time.realtimeSinceStartup+=.021f;
            Touch(2); Poll();
            Check(!MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right),"early right release");
            Touch(6); Poll();
            Check(!aim.Ready(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()),"no short throw");
            Time.realtimeSinceStartup+=.2f;
            Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"mouse after taps");
        }
        // Replay right clicks in the gap between lift and the next contact.
        foreach (int delay in new[]{7,8,62}) {
            Touch(0); Touch(5); Poll();
            Time.realtimeSinceStartup+=.287f;
            Touch(2); Touch(6); Poll();
            Time.realtimeSinceStartup+=delay*.001f;
            Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"late right press "+delay);
            Check(!MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right),"late right release");
            Time.realtimeSinceStartup+=.081f;
            Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"mouse recovery after lift");
            // This isolated hook test never runs the game loop to consume the throw.
            Focus(false);
        }
        Console.WriteLine("OWR post-lift right click regression OK");
        foreach (bool win in new[]{false,true}) {
            windowsTouch=win;
            foreach (byte first in new byte[]{2,6}) {
                Touch(0); Touch(5); Poll();
                Time.realtimeSinceStartup+=.199f;
                Touch(first); Poll();
                Time.realtimeSinceStartup+=.040f;
                Touch((byte)(8-first)); Poll();
                Check(!aim.Ready(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()),"199 ms overlap");
                Time.realtimeSinceStartup+=.080f;
                Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right)==!win,"80 ms after lift");
                Check(MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right)==!win,"release matches press");
                Time.realtimeSinceStartup+=.001f;
                Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"81 ms mouse");
                Touch(0); Touch(5); Poll();
                Time.realtimeSinceStartup+=.200f;
                Touch(first); Touch((byte)(8-first)); Poll();
                Check(aim.Released && aim.Ready(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()),"200 ms overlap");
                Check(MouseGrenade(2,0,ButtonStateEnum.Pressed,2,key,right),"G after lift");
                Focus(false);
                Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"focus clears suppression");
            }
        }
        Console.WriteLine("OWR both platforms, lift orders, 199/200 ms and 80/81 ms OK");
        windowsTouch=false; Touch(0); Poll();
        Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"Linux touch unchanged");
        Touch(2); Poll(); windowsTouch=true;
        Console.WriteLine("OWR early right press regression OK");
        Touch(0); Touch(5);
        Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"overlap");
        Check(MouseGrenade(2,0,ButtonStateEnum.Pressed,2,key,right),"G still works");
        Check(!MouseGrenade(1,0,ButtonStateEnum.Hold,1,right,right),"hold");
        Touch(2); Touch(6); Poll();
        Check(!MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right),"release");
        Time.realtimeSinceStartup+=.2f;
        Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"real mouse");
        Touch(7);
        Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"replacement overlap");
        Focus(false); windowsTouch=false;
        Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"Linux");
        Console.WriteLine("OWR right click overlap and mouse recovery OK");
        taps=grenadeTaps=0;
        Move(c);
        Touch(0,0,0);Touch(2);
        BeforePress(0);
        Check(c.point.x==-960 && c.point.y==600,"short tap before cursor update");
        Frame();
        Touch(0,1,1);
        BeforePress(0);
        Check(c.point.x==960 && c.point.y==-600,"opposite corner");
        Touch(1,.25f,.25f);
        BeforeHold(0);
        Check(c.point.x==-480 && c.point.y==300,"drag");
        Screen.width=1280;Screen.height=720;
        Touch(4);
        Move(c);
        Check(c.point.x==-320 && c.point.y==180,"hold at 720p");
        Touch(5,1,1); BeforeHold(0);
        State(game,false);
        Check(game.buttons=="","no arc on second contact");
        Time.realtimeSinceStartup += .199f;
        Move(c);
        Check(game.buttons=="","no arc at 199 ms");
        Touch(6); Move(c);
        for (int i=0;i<10;i++) {
            Touch(4); Touch(5); Move(c);
            Time.realtimeSinceStartup += .075f;
            Touch(6); Move(c); Frame(); State(game,false);
        }
        Check(game.buttons=="" && grenadeRequests==0 && aim.Down,"ignore fast overlaps");
        Touch(5); Move(c);
        Time.realtimeSinceStartup += .2f;
        Move(c);
        Check(game.buttons=="+0","show arc at 200 ms");
        for (int i=0;i<125;i++) {
            Frame(); Touch(4); Move(c); State(game,false);
        }
        Check(game.held==125 && game.buttons=="+0","keep arc for two seconds");
        Touch(1,.75f,.5f); Move(c);
        Check(c.point.x==320 && c.point.y==0 && game.buttons=="+0","aim during hold");
        Touch(1,.25f,.25f); Touch(6); Move(c); Frame(); State(game,false);
        Check(game.buttons=="+0","second lift alone must not throw");
        Touch(1,.95f,.9f); Move(c);
        Check(c.point.x==-320 && c.point.y==180,"keep aim when finger 1 moves alone");
        Touch(2); Move(c); Frame(); State(game,false);
        Check(game.buttons=="+0-0","throw on final lift without a new delay");
        Frame(); Touch(6); Touch(2); Move(c); State(game,false);
        Check(game.buttons=="+0-0","no repeat on duplicate up");
        Touch(0,.75f,.5f); Touch(5); Touch(6); Move(c);
        Frame(); State(game,false);
        Check(game.buttons=="+0-0","ignore a tap between frames");
        HoldSecond(c); Touch(2); Move(c);
        for (int i=0;i<50;i++) { Frame();Touch(4);Move(c);State(game,false); }
        Check(game.buttons=="+0-0+0" && c.point.x==320,"wait for finger 2 after finger 1 lifts");
        Touch(6); Move(c); Frame(); State(game,false);
        Check(game.buttons=="+0-0+0-0","throw after finger 2 lifts");
        Touch(5);
        Frame();
        c.delta.x=4; Move(c);
        Check(c.delta.x==4,"mouse after release");
        State(game,true);
        Touch(0);Touch(5);SampleFrame();State(game,false);Move(c);
        Check(c.delta.x==4,"menu touch ignored");
        Touch(0);Touch(5);Poll();Focus(false);c.delta.x=7;Move(c);
        Check(c.delta.x==7,"focus lost");
        Touch(0);Move(c);Time.realtimeSinceStartup+=1;c.delta.x=9;Move(c);
        Check(c.delta.x==9,"lost release");
        game.pad=true; State(game,false); Touch(0); SampleFrame(); Move(c);
        Check(c.delta.x==9,"gamepad"); game.pad=false;
        game.active=false;
        State(game,false); Touch(0); SampleFrame(); Move(c);
        Check(c.delta.x==9,"pause");
        Check(game.buttons=="+0-0+0-0","no throw after release, in menu or on cancel");
        game.active=true; State(game,false); Touch(0); HoldSecond(c);
        Frame(); State(game,true); Frame(); State(game,false);
        Check(game.cancels==1 && game.buttons=="+0-0+0-0+0","cancel in menu");
        foreach (byte first in new byte[]{2,6}) {
            Touch(0); HoldSecond(c);
            for (int j=0;j<5;j++) { Frame(); State(game,false); }
            int before=grenadeReleases;
            Touch(first); Touch((byte)(8-first)); Move(c); State(game,false);
            Check(grenadeReleases==before+1,"both lifts in one frame");
        }
        Touch(0); HoldSecond(c); Touch(2); Move(c); Focus(false); Frame(); State(game,false);
        Check(game.cancels==2 && grenadeReleases==4,"focus lost while locked");
        Touch(0); HoldSecond(c); Touch(6); Touch(3); Move(c); Frame(); State(game,false);
        Check(game.cancels==3 && grenadeReleases==4,"cancelled contact");
        Touch(0); Touch(5); Move(c); Time.realtimeSinceStartup+=.199f;
        Touch(2); Move(c); Time.realtimeSinceStartup+=.3f; Touch(6); Move(c);
        Check(grenadeRequests==7,"short overlap must not arm on the last lift");
        // The 200 ms point and both lifts can fall between aim updates.
        Touch(0); Touch(5); Move(c); Time.realtimeSinceStartup+=.2f;
        Touch(6); Touch(2); Move(c);
        for (int j=0;j<5;j++) { Frame(); Move(c); State(game,false); }
        Check(grenadeReleases==5,"both up at 200 ms");
        Touch(0); HoldSecond(c); Touch(2); Move(c);
        Time.realtimeSinceStartup+=.7f; Touch(6); Move(c); Frame(); State(game,false);
        Check(game.cancels==4 && grenadeReleases==5,"lost contact while locked");
        // A new shot can arrive in the same poll as both lifts. Never drop
        // the old throw or use the new shot to aim it, even at the hold limit.
        foreach (byte first in new byte[]{2,6}) {
            foreach (int delay in new int[]{0,1,6}) {
                int before=grenadeReleases;
                Touch(0,.25f); Touch(5); Move(c);
                Time.realtimeSinceStartup+=.2f;
                for(int i=0;i<delay;i++){Move(c); Frame(); State(game,false);}
                Touch(first); Touch((byte)(8-first)); Touch(0,.75f);
                BeforePress(0); Move(c); State(game,false);
                if(delay==6) Check(grenadeReleases==before+1 && c.point.x==320,"ready throw before new aim");
                for(int i=0;i<6;i++){Frame(); Move(c); State(game,false);}
                Check(grenadeReleases==before+1 && game.releasedX==-.25f,"one throw at the old aim");
                Check(aim.Down && c.point.x==320,"next tap survives the throw");
                Touch(2); Move(c);
            }
        }
        // By design only the original pair counts. A replacement finger
        // cannot steal the locked aim or keep the grenade from leaving.
        int prior=grenadeReleases;
        Touch(0,.25f); HoldSecond(c);
        for(int j=0;j<6;j++){ Frame(); Move(c); State(game,false); }
        Touch(6); Move(c); Frame(); Touch(5); Move(c); Frame(); Touch(2); Move(c); State(game,false);
        Check(grenadeReleases==prior+1 && game.releasedX==-.25f,"original pair only");
        Touch(6); Frame(); Move(c); State(game,false);
        Check(grenadeReleases==prior+1,"replacement lift cannot throw again");
        Console.WriteLine("OWR immediate retap and original pair OK");
        Console.WriteLine("OWR first lift holds aim, both lifts throw once OK");
        Console.WriteLine("OWR 200 ms hold, fast taps, drag, release and cancel OK");
        Console.WriteLine("OWR aim, drag, hold, UI and mouse OK");
        TestAimTimeout(game,c);
        // Simulate 40 fast alternating shots with brief overlapping contacts.
        foreach (bool win in new[]{false,true}) {
            Focus(false); windowsTouch=win;
            int oldPress=presses, oldAim=aligned, oldThrows=grenadeRequests;
            for(int i=0;i<40;i++) {
                bool left=i%2==0;
                Touch(0,left ? .25f : .75f);
                BeforePress(0); Move(c);
                Check(c.point.x==(left ? -320 : 320),"alternating aim");
                if(win) {
                    Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"early click");
                    Check(!MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right),"early up");
                }
                Touch(5); Frame(); Move(c);
                Touch((byte)(left ? 2 : 6)); Frame(); Move(c);
                Touch((byte)(left ? 6 : 2)); Frame(); Move(c); State(game,false);
                if(win) {
                    Check(!MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"gap click");
                    Check(!MouseGrenade(1,0,ButtonStateEnum.Released,1,right,right),"gap up");
                }
            }
            Check(presses-oldPress==40 && aligned-oldAim==40,"all presses aligned");
            Check(grenadeRequests==oldThrows,"no throw during alternating fire");
            Time.realtimeSinceStartup+=.1f;
            Check(MouseGrenade(1,0,ButtonStateEnum.Pressed,1,right,right),"mouse after rapid fire");
        }
        Console.WriteLine("OWR 40 alternating taps per platform, no extra grenades and mouse recovery OK");
    }
}

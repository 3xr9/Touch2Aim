using System;
using UnityEngine;
using System.Reflection.Emit;

// The game objects only record calls from the real input code.
class HD_InputManager {}
class HD_CreditsManager {}
class HD_EndingManager {}
class HD_SkipController {}
class HD_ReadyCheckPanel {}
class HD_PressAnyKeyDisplay { public bool isActiveAndEnabled=true; }
enum PlayerType { One }
class HD_Player {
    public PlayerType ThisPlayer=PlayerType.One;
    public HD_Player Crosshair {get{return this;}}
    public Vector3 Position=new Vector3();
    public Vector2 target;
    public int moves;
    public void MoveWithStepInSpaceScreen(Vector2 p,float step){target=p;moves++;}
}
class HD_Weapon {
    public HD_Player Owner=new HD_Player();
    public int Ammo=0, MagazineSize=0, ReloadTime=0;
}
namespace UnityEngine {
    class Vector3 {}
    class Input { public static int touchCount=0; }
    class Screen { public const int width=1280,height=720; }
}
namespace HarmonyLib {
    class CodeInstruction {
        public object operand;
        public OpCode opcode;
        public CodeInstruction(OpCode code,object arg=null){opcode=code;operand=arg;}
    }
    static partial class AccessTools {
        public static System.Reflection.MethodInfo Method(Type t,string name){return t.GetMethod(name);}
    }
}
namespace Rewired {
    class Controller {}
    class Player {
        public class ControllerHelper {
            public Controller Mouse=new Controller();
            public Controller GetLastActiveController(){return Mouse;}
        }
    }
    class ReInput { public static Player.ControllerHelper controllers=new Player.ControllerHelper(); }
}

public partial class Touch2Aim {
    // Before 0.3.6 a still finger lost contact after one second.
    // Send only hold signals for longer than the two-second skip time.
    static HD_SkipController roll=new HD_SkipController();
    static bool hint;
    static bool Tick(int phase=-1,bool mouse=false){
        Frame();
        if(phase>=0)Packet((byte)phase);
        bool any=false,skip=mouse;
        CreditsInput.BeforeTimer(roll,ref any,ref skip,0,2);
        hint=any;
        return skip;
    }
    static void TestShots(){
        var player=new HD_Player();
        windowsTouch=true;
        Frame();Packet(0,.25f,.75f);Poll();
        Check(!AimStart(player),"touch must own the tap");
        bool fire=false;
        Button(PlayerType.One,ref fire);
        Check(!fire,"shot before aim");
        Aim(player);
        Check(player.moves==1 && player.target.x==320 && player.target.y==180,"first aim");
        Button(PlayerType.One,ref fire);
        Check(fire,"missing first shot");
        Frame();Packet(1,.75f,.25f);Poll();
        Check(!AimStart(player),"touch must own drag");
        Aim(player);
        Check(player.moves==2 && player.target.x==960 && player.target.y==540,"drag");
        fire=true;Button(PlayerType.One,ref fire);
        Check(!fire,"duplicate during drag");
        Frame();Packet(2);Poll();
        Check(!AimStart(player),"touch must own release");
        Aim(player);
        fire=true;Button(PlayerType.One,ref fire);
        Check(!fire && player.moves==2,"extra shot or move on release");
        bool reload=false;
        ReloadInput(PlayerType.One,ref reload);
        Check(reload,"release reload");
        reload=false;ReloadInput(PlayerType.One,ref reload);
        Check(!reload,"double reload");
        Frame();Poll();Input.touchCount=1;
        Check(!AimStart(player),"late touch");
        Input.touchCount=0;
        Check(AimStart(player),"mouse aim");
        fire=true;Button(PlayerType.One,ref fire);
        Check(fire,"mouse shot");
        windowsTouch=false;
        Frame();Packet(0);Poll();
        Frame();Packet(2);Poll();Aim(player);
        ReloadInput(PlayerType.One,ref reload);
        Check(!reload,"menu tap reloaded in game");
        Frame();Packet(0);Poll();Aim(player);
        Frame();Packet(3);Poll();Aim(player);
        ReloadInput(PlayerType.One,ref reload);
        Check(!reload,"cancel reloaded");
        Frame();Packet(0);Packet(2);Poll();Aim(player);
        fire=false;Button(PlayerType.One,ref fire);
        ReloadInput(PlayerType.One,ref reload);
        Check(fire && reload,"short tap");
        Console.WriteLine("PASS aim, drag, touch and mouse shots, release reload and cancel");
    }
    public static void Main(){
        instance=new Touch2Aim();token=new string('x',32);client=new UdpClient(null);
        TestShots();
        CreditsInput.Begin(roll);
        Check(Tick(0),"press");
        for(int i=1;i<=160;i++)
            Check(Tick(i>=20 && i%5==0 ? 4:-1),"stationary hold failed at "+Time.realtimeSinceStartup);
        Check(!Tick(2),"release");
        Check(Tick(0)&&!Tick(2),"short tap");
        Tick(0);Tick(4);
        for(int i=0;i<40;i++)Tick();
        Check(!Tick(),"missing signal");
        Tick(2);Tick(0);Tick(4);Application.isFocused=false;
        Check(!Tick(),"lost focus");Application.isFocused=true;
        Check(Tick(0)&&!Tick(3),"cancel");
        Check(Tick(-1,true),"mouse");
        Tick(0);CreditsInput.End(roll);Check(!Tick(4),"closed credits");
        // A new video has its own timer. Do not use the previous press.
        var video=new HD_SkipController();
        CreditsInput.BeginEnding(video);
        Check(CreditsInput.Ending && !Tick(4),"wrong controller");
        CreditsInput.End(roll);
        roll=video;
        Check(!Tick(4) && !hint,"old press");
        Tick(2);
        Check(Tick(0) && hint,"show the hint and start on the first frame");
        for(int i=1;i<=135;i++)
            Check(Tick(i>=20 && i%5==0 ? 4:-1) && !hint,"hold without a second hint");
        Check(!Tick(2) && !hint,"video release");
        Check(Tick(0) && hint && !Tick(3),"video cancel");
        Check(Tick(-1,true),"video mouse");
        CreditsInput.EndEnding(video);
        Check(!CreditsInput.Ending && !Tick(0) && !hint,"video closed");
        // K1: Keep the released HOD DLL unchanged. A cancel clears held,
        // but the down frame still sets the fire button. See START-HERE.md.
        Frame(); Packet(0); Packet(3); Poll();
        var canceledPlayer=new HD_Player();
        AimStart(canceledPlayer); Aim(canceledPlayer);
        bool canceledFire=false; Button(PlayerType.One,ref canceledFire);
        Check(canceledFire, "K1 changed: review the known result and remove it if fixed");
        Console.WriteLine("[KNOWN K1] HOD down and cancel in one frame still set fire.");
        Console.WriteLine("PASS ending hint, timer input, release, cancel, mouse and controller change");
        Console.WriteLine("PASS stationary 2.56s, up, short tap, lost signal, focus, cancel, mouse, close");
    }
}

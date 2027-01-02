using MegaPixel.Menus;
using UnityEngine.EventSystems;
using System;
using System.Collections.Generic;
using System.Net;
using UnityEngine;

namespace MegaPixel.Input { class MP_PlayerInput { public int Id=0; } }
enum InputMapsFlag { Gameplay=1, Menus=2, ReadyPanel=4, Cutscene=8 }
class MP_InputManager { public static InputMapsFlag ActiveInputMaps=InputMapsFlag.Gameplay; }
class CR_ReadyCheckPanel { public static bool ArePlayersReady=true; }
class HD_SkipController {}
class CR_CreditsManager {}
class CR_Weapon { public CR_Player Owner=new CR_Player(); }
class CR_Crosshair {
    public int lastRayUpdateFrame=-1;
    public Vector2 RectPosition;
    Ray cached;
    public Ray Ray {
        get {
            if(lastRayUpdateFrame!=Time.frameCount){
                lastRayUpdateFrame=Time.frameCount;
                cached=new Ray{direction=RectPosition.x,origin=RectPosition.y};
            }
            return cached;
        }
    }
}
class CR_Player {
    public int Id;
    public bool IsActiveAndAlive=true;
    public CR_Crosshair Crosshair=new CR_Crosshair();
    public int shots,reloads;
    public Ray last;
    public void SetAim(Vector2 p){Crosshair.RectPosition=p;}
    public void Fire(){
        if(!Touch2Aim.AllowFire(this))return;
        shots++;
        last=Crosshair.Ray;
    }
    public void Reload(){reloads++;}
}

public partial class Touch2Aim {
    public static void Main(){
        trace=new BepInEx.Logging.ManualLogSource();
        client=new UdpClient(null);
        token=new string('t',32);
        TestMenu();
        var p=new CR_Player();
        for(int i=0;i<100;i++){
            Frame();
            float x=i%2==0 ? .25f : .75f;
            var old=p.Crosshair.Ray; // The game may read the ray before the new aim.
            Packet(0,x,.25f);
            if(i%3==0)p.Fire(); // Native input before aim.
            Aim(p); Aim(p);
            if(i%3==1)p.Fire(); // Native input after aim.
            Check(p.shots==i+1,"duplicate or missing shot");
            Check(p.last.direction==2*x-1 && p.last.origin==.5f,"old ray");
            Frame();
            Packet(1,.5f,.5f);
            if(i%3==2)p.Fire(); // Native input one frame late.
            Aim(p);
            Check(p.shots==i+1,"late duplicate");
            Frame(); Packet(2); Aim(p);
            Check(p.reloads==i+1,"release");
        }
        Frame(); p.Fire(); Check(p.shots==101,"mouse after touch");
        Frame(); Packet(0); Packet(2); p.Fire(); Aim(p);
        Check(p.shots==102 && p.reloads==101,"short tap");
        Frame(); Packet(0); Aim(p);
        var second=new CR_Player{Id=1};
        second.Fire(); Check(second.shots==1,"second player");
        Frame(); Packet(1,.75f); Aim(p);
        Check(p.Crosshair.RectPosition.x==.5f && p.shots==103,"drag");
        Frame(); Packet(4); Aim(p);
        bool skip=false; Skip(ref skip); Check(skip,"hold");
        Frame(); Packet(3); Aim(p); p.Fire();
        Check(p.shots==104 && p.reloads==101,"cancel");
        Frame(); Packet(0); Aim(p);
        Application.isFocused=false; OnApplicationFocus(false);
        Frame(); Packet(2); Aim(p);
        Check(p.reloads==101 && !held,"focus loss");
        Application.isFocused=true;
        int beforeMenu=p.shots;
        Frame(); MP_InputManager.ActiveInputMaps=0; Packet(0); Aim(p);
        Check(AllowFire(p) && p.shots==beforeMenu,"menu");
        Frame(); Packet(2); Aim(p);
        MP_InputManager.ActiveInputMaps=InputMapsFlag.Gameplay;
        Check(p.reloads==101,"menu release");
        Frame(); Packet(0); Aim(p);
        Frame(); Time.realtimeSinceStartup+=2; p.Fire();
        Check(!held && p.shots==beforeMenu+2,"mouse after lost contact");
        // K1 and K2 record the fixed release. Do not add shots to bypass
        // weapon timing. A change in either result needs review.
        int baseline=p.shots;
        Frame(); Packet(0); Packet(3); Aim(p);
        Check(p.shots==baseline+1,"K1 changed: review same-frame cancel");
        Console.WriteLine("[KNOWN K1] HOD2 down and cancel in one frame still fire once.");
        Frame(); Packet(0); Packet(2); Packet(0); Packet(2); Aim(p);
        Check(p.shots==baseline+2,"K2 changed: review two taps in one frame");
        Console.WriteLine("[KNOWN K2] HOD2 two taps in one frame give one shot.");
        Console.WriteLine("HOD2 input tests OK (100 alternating taps, native timing, ray, drag, hold, release, mouse)");
    }
}

// One visible button. The game may handle a tap before or after release.
namespace UnityEngine {
    static class Screen { public const int width=1280,height=720; }
}
namespace UnityEngine.UI { class Button { public string name; } }
namespace UnityEngine.EventSystems {
    class BaseEventData { public BaseEventData(EventSystem e){} }
    class PointerEventData:BaseEventData {
        public enum InputButton { Left }
        public InputButton button;
        public Vector2 position;
        public PointerEventData(EventSystem e):base(e){}
    }
    struct RaycastResult { public MP_Button gameObject; }
    class EventSystem {
        public static EventSystem current=new EventSystem();
        public MP_Button hit;
        public void RaycastAll(PointerEventData p,List<RaycastResult> hits){
            if(hit!=null && p.position.x<1000)hits.Add(new RaycastResult{gameObject=hit});
        }
    }
}
namespace MegaPixel.Menus {
    class MP_Popup {}
    class MP_PopupManager { public static bool IsDisplaying=false; }
    class MP_Button:UnityEngine.UI.Button {
        public bool isActiveAndEnabled=true;
        public MP_Popup popup;
        public int clicks, submits;
        public bool IsInteractable(){return isActiveAndEnabled;}
        public T GetComponentInParent<T>() where T:class {return this as T ?? popup as T;}
        public virtual void OnPointerClick(PointerEventData e){clicks++;}
        public void OnSubmit(BaseEventData e){submits++;}
    }
    class MP_IntValueButton:MP_Button {
        public int Value;
        public override void OnPointerClick(PointerEventData e){Value++;base.OnPointerClick(e);}
    }
}

public partial class Touch2Aim {
    static void Step(){Frame();Poll();}
    static void TestMenu(){
        menuAssist=true;
        MP_InputManager.ActiveInputMaps=InputMapsFlag.Menus;
        var ui=EventSystem.current;
        var name=new MP_IntValueButton{name="btn_FirstPlayerCharacterButton"};
        ui.hit=name;
        Packet(0);Step();Packet(2);Step();Step();
        Check(name.clicks==0 && name.submits==0,"wait for game click");
        Step();Step();
        Check(name.Value==1 && name.submits==0,"one character change without submit");
        // Model Unity calling the real Button.Press prefix.
        var press=typeof(MenuPress).GetMethod("NativePress",
            System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static);
        for(int delay=0;delay<=2;delay++){
            int before=name.Value;
            Packet(0);Step();
            if(delay>0){Packet(2);Step();}
            if(delay==2)Step();
            name.OnPointerClick(null);
            press.Invoke(null,new object[]{name});
            if(delay==0){Packet(2);Step();}
            Step();Step();Step();
            Check(name.Value==before+1 && name.submits==0,"native click "+delay);
        }
        Packet(0);Step();name.Value++;Packet(2);Step();Step();Step();
        Check(name.Value==5 && name.submits==0,"game changed value without Press");
        Packet(0);Step();Packet(1,.95f);Step();Packet(2);Step();Step();Step();
        Packet(0);Step();Packet(3);Step();Step();Step();
        Packet(0);Step();Packet(2);Step();
        Application.isFocused=false;Step();Application.isFocused=true;Step();
        Packet(0);Step();Time.realtimeSinceStartup+=.8f;Packet(2);Step();Step();Step();
        name.isActiveAndEnabled=false;
        Packet(0);Step();Packet(2);Step();Step();Step();
        name.isActiveAndEnabled=true;
        Packet(0);Step();Packet(2);Step();
        var start=new MP_Button{name="btn_StartGameButton"};
        ui.hit=start;Step();Step();
        Check(name.Value==5 && name.submits==0 && start.submits==0,"drag, cancel or new screen");
        Packet(0);Step();Packet(2);Step();Step();Step();
        Check(start.submits==1,"explicit start");
        Frame();start.OnPointerClick(null);
        press.Invoke(null,new object[]{start});
        Packet(0);Poll();Packet(2);Step();Step();Step();
        Check(start.clicks==1 && start.submits==1,"native before touch in same frame");
        start.popup=new MP_Popup();
        Packet(0);Step();Packet(2);Step();Step();Step();
        Check(start.clicks==2 && start.submits==1,"popup");
        MP_InputManager.ActiveInputMaps=InputMapsFlag.Gameplay;
        ui.hit=null;
        Console.WriteLine("HOD2 menu tests OK");
    }
}

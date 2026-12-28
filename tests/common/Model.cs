using System;
using System.Collections.Generic;
using System.Net;
using UnityEngine;

// Stand-ins for game and library types. No game, network or real input.
namespace UnityEngine {
    static class Application {
        public static bool isFocused=true;
        public static Action<bool> focusChanged=null;
        public static Action onBeforeRender=null, quitting=null;
    }
    static class Time {
        public static int frameCount;
        public static float realtimeSinceStartup, timeScale=1;
    }
    struct Vector2 {
        public float x,y;
        public Vector2(float x,float y){this.x=x; this.y=y;}
    }
    struct Ray { public float direction, origin; }
}
namespace BepInEx {
    class BepInPlugin:Attribute { public BepInPlugin(string id,string name,string version){} }
    public class BaseUnityPlugin { internal Logging.ManualLogSource Logger=new Logging.ManualLogSource(); }
    namespace Logging {
        class ManualLogSource {
            public void LogInfo(string message){}
            public void LogError(string message){throw new Exception(message);}
        }
    }
}
namespace HarmonyLib {
    class HarmonyFinalizer:Attribute {}
    class HarmonyTranspiler:Attribute {}
    class HarmonyPrefix:Attribute {}
    class HarmonyPostfix:Attribute {}
    class HarmonyPatch:Attribute { public HarmonyPatch(Type type,string method,params Type[] args){} }
    class Harmony {
        public Harmony(string id){}
        public void PatchAll(Type type){}
        public void UnpatchSelf(){}
    }
    static partial class AccessTools {
        public static System.Reflection.FieldInfo Field(Type t,string name){return t.GetField(name);}
    }
}
class UdpClient {
    public Queue<byte[]> packets=new Queue<byte[]>();
    public UdpClient(IPEndPoint endpoint){}
    public int Available {get{return packets.Count;}}
    public byte[] Receive(ref IPEndPoint sender){return packets.Dequeue();}
    public void Close(){}
}

public partial class Touch2Aim {
    static void Check(bool ok,string message){if(!ok)throw new Exception(message);}
    static void Frame(){Time.frameCount++;Time.realtimeSinceStartup+=.016f;}
    static void Packet(byte phase,float x=.5f,float y=.5f){
        var data=new byte[49];
        System.Text.Encoding.ASCII.GetBytes(token).CopyTo(data,0);
        BitConverter.GetBytes((DateTime.UtcNow.Ticks-621355968000000000L)/10000).CopyTo(data,32);
        data[40]=phase;
        BitConverter.GetBytes(x).CopyTo(data,41);
        BitConverter.GetBytes(y).CopyTo(data,45);
        client.packets.Enqueue(data);
    }
}

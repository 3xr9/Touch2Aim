using BepInEx;
using System;
using UnityEngine;

// Test sessions only. No input handlers or changes to the game canvas.
[BepInPlugin("local.touch2aim.guide", "Touch2Aim Guide", "1.0.0")]
public sealed class TestGuide : BaseUnityPlugin {
    static GuideView view;
    internal static BepInEx.Logging.ManualLogSource log;
    void Awake() {
        log=Logger;
        if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("TOUCHGAME_KEY"))) return;
        log.LogInfo("Guide session "+Plan.Id);
        Application.onBeforeRender+=Ensure;
        Application.quitting+=Stop;
    }
    static void Stop() { Application.onBeforeRender-=Ensure; Application.quitting-=Stop; }
    static void Ensure() {
        if(view!=null && view.isActiveAndEnabled)return;
        var obj=new GameObject("Touch2Aim test guide");
        UnityEngine.Object.DontDestroyOnLoad(obj);
        obj.hideFlags=HideFlags.HideAndDontSave;
        view=obj.AddComponent<GuideView>();
        log.LogInfo("Guide view created");
    }
}
public sealed class GuideView : MonoBehaviour {
    string header=Plan.Title, steps=Plan.Steps;
    GUIStyle title, body;
    Font font;
    float first = -1;
    void OnGUI() {
        if (Event.current.type != EventType.Repaint || Screen.width < 1 || Screen.height < 1) return;
        if (title == null) {
            var preferred = Plan.Font;
            var fonts = new System.Collections.Generic.List<string>();
            if (!String.IsNullOrWhiteSpace(preferred)) fonts.Add(preferred);
            fonts.AddRange(new[]{"Segoe UI","Arial","Yu Gothic UI","Meiryo","Microsoft YaHei UI",
                                 "Microsoft JhengHei UI","Malgun Gothic","Nirmala UI","Leelawadee UI"});
            font = Font.CreateDynamicFontFromOSFont(fonts.ToArray(), 24);
            title = new GUIStyle {font=font, alignment=TextAnchor.MiddleLeft, richText=false, wordWrap=true};
            body = new GUIStyle(title) {wordWrap=true};
            title.normal.textColor=new Color(.36f,.95f,.84f);
            body.normal.textColor=Color.white;
        }
        float scale=Mathf.Min(Screen.width/1280f,Screen.height/720f);
        int fs=Mathf.Max(12,Mathf.RoundToInt(17*scale));
        title.fontSize=fs; body.fontSize=fs;
        float width=Mathf.Min(Screen.width*.96f,fs*42);
        float left=(Screen.width-width)/2, top=fs*.38f, pad=fs*.8f;
        float inner=width-2*pad;
        float row=Mathf.Max(fs*1.55f,title.CalcHeight(new GUIContent(header),inner)+fs*.2f);
        float h=body.CalcHeight(new GUIContent(steps),inner)+fs*.35f;
        Color old=GUI.color;
        int depth=GUI.depth;
        try {
            GUI.depth=-30000;
            GUI.color=new Color(.025f,.065f,.11f,.94f);
            GUI.DrawTexture(new Rect(left,top,width,row+h+pad),Texture2D.whiteTexture);
            GUI.color=new Color(.16f,.84f,.75f);
            GUI.DrawTexture(new Rect(left,top,Mathf.Max(3,fs*.18f),row+h+pad),Texture2D.whiteTexture);
            GUI.color=Color.white;
            GUI.Label(new Rect(left+pad,top+pad*.4f,inner,row),header,title);
            GUI.Label(new Rect(left+pad,top+pad*.4f+row,inner,h),steps,body);
        } finally {GUI.color=old; GUI.depth=depth;}
        if(first<0) {
            first=Time.realtimeSinceStartup;
            TestGuide.log.LogInfo("Guide drawn "+Screen.width+"x"+Screen.height+" "+font.name);
        }
    }
}

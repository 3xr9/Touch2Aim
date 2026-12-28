using MegaPixel.Input;
using MegaPixel.Menus;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using System.Collections.Generic;

public partial class Touch2Aim {
    static MP_Button target;
    static int nativeFrame = -1, releasedFrame = -1;
    static float startedAt;
    static int? initialValue;

    static bool CharacterName(MP_Button button) {
        return button.name == "btn_FirstPlayerCharacterButton" ||
               button.name == "btn_SecondPlayerCharacterButton";
    }
    static readonly List<RaycastResult> hits = new List<RaycastResult>();

    // Observe both pointer clicks and keyboard submits. Never block native input.
    static class MenuPress {
        [HarmonyPostfix, HarmonyPatch(typeof(MP_Popup), "handleAcceptAction")]
        static void Accepted() { trace.LogInfo("Popup accept handler"); }

        [HarmonyPostfix, HarmonyPatch(typeof(MP_Popup), "handleCancelAction")]
        static void Canceled() { trace.LogInfo("Popup cancel handler"); }

        [HarmonyPrefix, HarmonyPatch(typeof(Button), "Press")]
        static void NativePress(Button __instance) {
            if (!(__instance is MP_Button)) return;
            nativeFrame = Time.frameCount;
            if (target != null) trace.LogInfo("Menu native " + __instance.name);
            target = null;
        }
    }

    static MP_Button MenuHit(Vector2 point) {
        var events = EventSystem.current;
        if (events == null) return null;
        var pointer = new PointerEventData(events);
        pointer.position = new Vector2(point.x * Screen.width, (1 - point.y) * Screen.height);
        hits.Clear();
        events.RaycastAll(pointer, hits);
        if (hits.Count == 0) return null;
        var hit = hits[0].gameObject.GetComponentInParent<MP_Button>();
        hits.Clear();
        return hit;
    }

    static bool InMenu(MP_Button button) {
        if (!Application.isFocused) return false;
        // A modal can temporarily turn off the menu input map.
        if (button != null && button.GetComponentInParent<MP_Popup>() != null) return true;
        var mode = MP_InputManager.ActiveInputMaps;
        return (mode & InputMapsFlag.Menus) != 0 &&
            (mode & (InputMapsFlag.Gameplay | InputMapsFlag.ReadyPanel | InputMapsFlag.Cutscene)) == 0;
    }

    static void MenuContact(int phase, Vector2 point) {
        if (phase == 3) { target = null; return; }
        if (phase == 0) {
            target = null;
            releasedFrame = -1;
            if (nativeFrame == Time.frameCount || (!MP_PopupManager.IsDisplaying && !InMenu(null))) return;
            target = MenuHit(point);
            if (!InMenu(target)) { target = null; return; }
            initialValue = (target as MP_IntValueButton)?.Value;
            startedAt = Time.realtimeSinceStartup;
            trace.LogInfo("Menu down " + (target == null ? "no button" : target.name));
        } else if (target != null) {
            if (!InMenu(target) || MenuHit(point) != target) target = null;
            else releasedFrame = Time.frameCount;
        }
    }

    static void MenuTick() {
        if (target == null) return;
        if (!InMenu(target) || Time.realtimeSinceStartup - startedAt > .75f) { target = null; return; }
        // Give Unity two updates to dispatch its own click first.
        if (releasedFrame < 0 || Time.frameCount - releasedFrame < 2) return;
        var button = target;
        target = null;
        if (!button.isActiveAndEnabled || !button.IsInteractable() || MenuHit(pos) != button) return;
        // A value can change even when Unity does not call Button.Press.
        if (initialValue != (button as MP_IntValueButton)?.Value) {
            trace.LogInfo("Menu value already changed " + button.name);
            return;
        }
        // A click changes the character. Submit can start the game instead.
        bool character = CharacterName(button);
        if (character || button.GetComponentInParent<MP_Popup>() != null) {
            trace.LogInfo((character ? "Character click " : "Popup click ") + button.name);
            var click = new PointerEventData(EventSystem.current);
            click.button = PointerEventData.InputButton.Left;
            click.position = new Vector2(pos.x * Screen.width, (1 - pos.y) * Screen.height);
            button.OnPointerClick(click);
        } else {
            trace.LogInfo("Menu submit " + button.name);
            button.OnSubmit(new BaseEventData(EventSystem.current));
        }
    }
}

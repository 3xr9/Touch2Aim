using HarmonyLib;
using Virtuallyz.VRShooter.Weapons.Projectiles.Samples;
using Virtuallyz.VRShooter.Weapons.Samples;

// Only the guided test observes the game preparing a grenade.
// A button release alone does not prove that the game accepted it.
public partial class Touch2Aim {
    // A native right click can bypass both MOD counters.
    [HarmonyPrefix, HarmonyPatch(typeof(BasicGrenadeProjectile), "Shoot")]
    static void ObserveLaunch() {
        log.LogInfo("OWR test grenade shoot");
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BasicGrenade), "PrepareProjectileBeforeShoot")]
    static void ObserveGrenade() {
        log.LogInfo("OWR test grenade prepared");
    }
}

"""GOG screen game. Touch only during the firing and grenade checks."""
import re
from cases import CASES

cases = {
    "menu": ("Tap Insert Coin once. Check for one step only. Tap a menu item and go back.", CASES["menu"][1]),
    "aim": ("Mission 1: Tap left and right in turn 4 times. No mouse.",
            "Did the first shot hit where you tapped each time?"),
    "fire": ("Mission 1: Alternate left and right fingers rapidly 20 times. Check for unwanted grenades.",
             "Did you fire without an unwanted grenade?"),
    "drag": ("Hold one finger and drag across the screen.",
             "Did aim and fire follow your finger without a pause?"),
    "reload": ("Press R. Tap a new target. Try again after Space.",
               "Did reload, cover and the next shot work?"),
    "grenade": ("Hold two fingers for the arc. Drag. Lift one, then the other. Swap order.",
                "Did aim stay fixed after either lift, with one throw only after both lifts?"),
    "retap": ("Hold two fingers for the arc. Lift both. Tap the other side at once.",
              "Did you throw once at the old target and aim at the new one?"),
}


def inspect_log(text, selected, check):
    selected = set(selected)
    if "menu" in selected:
        check("OWR intro waiting", r"OWR intro waiting ")
        check("OWR intro completion", r"OWR intro (?:assisted|native)\b")
    shooting = selected - {"menu"}
    if shooting:
        # Only the test DLL records grenade shots that bypass the touch code.
        check("OWR shot monitoring", r"Guide session [\w-]+")
    minimum = 5 if "fire" in selected else 4 if "aim" in selected else 2 if "retap" in selected else 1

    def input_ok(taps, moves, updates, presses, aimed, held, gaps):
        if not shooting:
            return True
        return (taps >= minimum and taps == presses == aimed and updates > 0 and not gaps
                and ("drag" not in selected or (moves > 0 and held > 0)))

    check("OWR input", r"OWR taps=(\d+) moves=(\d+) updates=(\d+) presses=(\d+) "
          r"withAim=(\d+) holdFrames=(\d+) gapsOver100ms=(\d+)", input_ok)

    def throws_ok(seconds, requests, releases, retaps):
        required = 2 * ("grenade" in selected) + ("retap" in selected)
        if "retap" in selected:
            print("New taps before throw processing:", retaps)
            if not retaps:
                print("[USER] No same-frame overlap recorded. The offline test covers that timing.")
        if not shooting:
            return True
        prepared = text.count("OWR test grenade prepared")
        # Include the older timestamped diagnostic format for saved sessions.
        shots = len(re.findall(r"OWR (?:test grenade shoot|trace \d+ projectile-shoot)\b", text))
        explosions = text.count("ExplodesRoutine Grenade_projectile(Clone)")
        print("Grenades prepared, Shoot calls, explosions:", prepared, shots, explosions)
        # Explosions can occur after exit or be absent from the plugin log.
        # Extra ones are suspicious even in a log without guide events.
        if explosions > requests or seconds < requests or requests < required:
            return False
        if not required and requests:
            return False
        return requests == releases == prepared == shots

    check("OWR throws", r"OWR secondTaps=(\d+) grenadeRequests=(\d+) releases=(\d+) quickRetaps=(\d+)",
          throws_ok)

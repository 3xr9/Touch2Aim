"""Each pair has a screen instruction and a question the log cannot answer."""
CASES = {
    "menu": ("Tap one menu item. Go back.",
             "Did only that item open? Could you go back?"),
    "hold": ("First movie: Hold your finger still on the screen.",
             "Did the bar fill and the movie skip?"),
    "aim": ("Stage 1: Use the pistol. Tap left, then right. 10 taps total, 1 second apart.",
            "Did each first shot hit where you tapped? Did the aim stay still when you lifted your finger?"),
    "drag": ("Stage 1: Drag from the center to the edge.",
             "Did the aim follow your finger?"),
    "fire": ("Stage 1: Tap fast 5 times with the pistol. No mouse.",
             "Did any tap fire twice or fail to fire?"),
    "reload": ("Stage 1: Fire the pistol. Lift your finger before it runs out of ammo.",
               "Did the pistol reload when you lifted your finger?"),
}

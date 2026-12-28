from cases import CASES

cases = dict(menu=CASES["menu"], character=(
    "ORIGINAL: Tap the center of the name 3 times. Tap Start, then No.",
    "Did each tap change the character once? Did the screen stay open until Start? Did No take you back?"))
cases.update(CASES)

def inspect_log(text, selected, check):
    if "character" in selected:
        name = "btn_FirstPlayerCharacterButton"
        down = text.count("Menu down " + name)
        native = text.count("Menu native " + name)
        clicks = text.count("Character click " + name)
        changed = text.count("Menu value already changed " + name)
        print(f"Character down={down} native={native} click={clicks} changed={changed}")
        check("character events", r"Menu down btn_FirstPlayerCharacterButton",
              lambda: down >= 3 and down == native + clicks + changed, multiple=True)
    dropped = 0
    if "aim" in selected or "fire" in selected:
        # Compare only pistol sessions with no mouse or automatic weapon.
        import re
        # A dropped packet can also be a move or a hold. Ask for review.
        dropped = sum(map(int, re.findall(r"\bstale=(\d+)", text)))
        if dropped:
            print("[CHECK] Dropped input packets:", dropped)
        minimum = 10 if "aim" in selected else 5
        counts = [re.findall(key + r"=(\d+)", text) for key in
                  ("Fire inputs", "Shots from touch calls", "Weapon total fire", "Touch ray refreshes")]
        print("Requests / touch shots / total shots / rays:", counts)
        check("pistol counts", r"Fire inputs=(\d+)",
              lambda n: n >= minimum and all(group == [str(n)] for group in counts))
    if "reload" in selected:
        check("release requests", r"reload inputs=(\d+)", lambda n: n > 0)
    if dropped:
        return "CHECK"

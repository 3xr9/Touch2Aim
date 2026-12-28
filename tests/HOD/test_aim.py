"""A touch-only HOD aim trace checker.
Run with a single diagnostic log after slow alternating shots, before rapid fire.
"""
import re
import sys
from pathlib import Path
from collections import Counter
from math import dist, isfinite

def audit(lines):
    """Compare gameplay taps to Fire returns for a touch-only pistol run.

    FAIL means a test rule was broken. CHECK needs review, even for one
    rejected shot. A log cannot prove why the game returned False.
    """
    targets, calls, summary = {}, [], []
    released = set()
    drift = bad_aim = broken = 0
    launches = sessions = 0

    def xy(line, key):
        coords = line.split(key+"=(",1)[1].split(")",1)[0].split(",")
        x, y = map(float, coords[:2])
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("Invalid position")
        return x, y

    for line in lines:
        launches += bool(re.search(r"Loading \[Touch2Aim [\d.]+\]", line))
        sessions += "Guide session " in line
        try:
            if "Target f=" in line:
                f = int(re.search(r"Target f=(\d+) tap=",line)[1])
                if f in targets:
                    broken += 1
                    continue
                tap, aim = xy(line,"tap"), xy(line,"aim")
                targets[f] = tap
                bad_aim += dist(tap,aim) > 1
            elif "Shot f=" in line:
                m = re.search(r"Shot f=(\d+) ok=(True|False) tapFrame=(True|False)\b",line)
                if not m:
                    broken += 1
                    continue
                # Keep the call even when its position was cut off.
                try:
                    pos = xy(line,"pos")
                except (IndexError, ValueError):
                    pos = None
                    broken += 1
                calls.append((int(m[1]), m[2]=="True", m[3]=="True", pos))
            elif "Aim f=" in line and "held=False" in line:
                m = re.search(r"Aim f=(\d+) down=(-?\d+) up=(-?\d+) held=False",line)
                frame,down,up = map(int,m.groups())
                if frame == up and up >= down:
                    released.add(down)
                if frame != down and down in targets and up >= down:
                    drift += dist(xy(line,"before"),xy(line,"native")) > 1
            elif "Aim totals taps=" in line:
                m = re.search(r"Aim totals taps=(\d+) shots=(\d+) offTapFrame=(\d+)",line)
                summary.append(tuple(map(int,m.groups())))
        except (IndexError, TypeError, ValueError, AttributeError):
            broken += 1

    # The summary counts successful shots only. Its "duplicates" field
    # counts blocked button signals, not repeated calls to Fire.
    hits = sum(ok for _,ok,_,_ in calls)
    rejected = len(calls) - hits
    extra = sum(not tap for _,_,tap,_ in calls)
    by_frame = Counter(f for f,_,_,_ in calls)
    repeated = len(calls) - len(by_frame)
    missing = len(targets.keys() - by_frame.keys())
    unmatched = sum(tap and f not in targets for f,_,tap,_ in calls)
    no_release = len(targets.keys() - released)
    compared = wrong = wrong_call = 0
    for f,ok,tap,pos in calls:
        if tap and f in targets and pos is not None:
            mismatch = dist(targets[f],pos) > 1
            wrong_call += mismatch
            compared += ok
            wrong += ok and mismatch

    # Target and release details stop at 160 taps. Fire details stop
    # after 200 successes. Never infer a lost call from a cut-off log.
    taps,shots,off = summary[0] if len(summary)==1 else (None,None,None)
    counted = shots is not None and len(calls)==shots+rejected
    mixed = launches > 1 or sessions > 1 or len(summary) > 1
    reliable = not mixed and not broken and counted and taps==len(targets) and taps<=160 and shots<=200
    mismatch = bool(missing or unmatched or repeated or extra)
    complete = bool(reliable and taps and not no_release)
    failed = (extra or off or repeated or bad_aim or wrong_call or drift
              or (reliable and mismatch))
    if mixed:
        result = "CHECK"
    elif failed:
        result = "FAIL"
    elif rejected or not complete:
        result = "CHECK"
    else:
        result = "PASS"
    return result=="PASS", dict(result=result, session_totals=summary,
        logged_targets=len(targets), calls=len(calls), logged_shots=hits,
        rejected=rejected, counts_match=counted, extra=extra, repeated=repeated,
        missing=missing, unmatched=unmatched, compared=compared,
        aim_errors=bad_aim, call_position_errors=wrong_call, shot_position_errors=wrong,
        release_moves=drift, missing_release_trace=no_release, invalid_rows=broken, mixed=mixed,
        frame_mismatch=mismatch, complete=complete)


def test():
    left="Target f=10 tap=(220, 400) aim=(220, 400, 0)"
    right="Target f=20 tap=(900, 400) aim=(900, 400, 0)"
    fire="Shot f=10 ok=True tapFrame=True pos=(220, 400, 0)"
    shot="Shot f=20 ok=True tapFrame=True pos=(900, 400, 0)"
    up="Aim f=22 down=20 up=22 held=False before=(900, 400, 0) native=(900, 400, 0)"
    totals="Aim totals taps=2 shots=2 offTapFrame=0"
    left_up="Aim f=12 down=10 up=12 held=False before=(220, 400, 0) native=(220, 400, 0)"
    normal=[left,fire,left_up,right,shot,up,totals]
    assert audit(normal)[0]
    assert not audit([left,fire,right,shot,up,totals])[0]
    assert not audit([])[0] and not audit(normal[:-1])[0]
    assert not audit([left,fire,left_up,right,shot.replace("900","220"),up,totals])[0]
    assert not audit(normal+[up.replace("native=(900","native=(1200")])[0]
    extra="Shot f=24 ok=True tapFrame=False pos=(1200, 400, 0)"
    assert not audit(normal[:-1]+[extra,"Aim totals taps=2 shots=3 offTapFrame=1"])[0]
    assert not audit([left,fire,left_up,right,fire,up,totals])[0]
    ok,partial=audit([left,fire,shot,totals])
    assert not ok and not partial["complete"] and partial["unmatched"]==1
    assert partial["shot_position_errors"]==0 and partial["compared"]==1
    assert audit([left,fire,fire,totals])[1]["repeated"]==1
    refused=fire.replace("ok=True","ok=False")
    one=totals.replace("shots=2","shots=1")
    def result(rows):
        return audit(rows)[1]["result"]
    # A rejection is one call, not a missing input or a free pass.
    denied=[left,refused,left_up,right,shot,up,one]
    ok,stats=audit(denied)
    assert not ok and stats["result"]=="CHECK"
    assert stats["calls"]==2 and stats["rejected"]==1 and not stats["missing"]
    assert not stats["frame_mismatch"] and stats["complete"]
    assert result([left,left_up,right,shot,up,one])=="FAIL"
    assert result(normal+[refused])=="FAIL"
    assert result([left,fire,left_up,right,fire,up,totals])=="FAIL"
    assert result(normal+[extra.replace("ok=True","ok=False")])=="FAIL"
    assert result(normal+[up.replace("native=(900","native=(1200")])=="FAIL"
    assert result([left,fire,left_up,right,shot.replace("900","220"),up,totals])=="FAIL"
    assert result([left,fire,right,shot,up,totals])=="CHECK"
    assert result([totals])=="CHECK"
    assert result([left,left_up,right,shot,up,totals])=="CHECK"  # Missing success record.
    assert result(normal+[totals])=="CHECK"
    assert result(normal+normal)=="CHECK"
    assert result([left,refused.split(" pos=")[0],left_up,right,shot,up,one])=="CHECK"
    assert result(normal+[extra])=="FAIL"
    assert result([left,fire,left_up,right,shot,up,totals+" nativeButtons=1 duplicates=1"])=="PASS"
    assert result(normal+[fire.replace("True","unknown")])=="CHECK"
    # Model the Windows Steam run. The DLL logs only the first 160 targets.
    rows=[]
    for f in range(1,193):
        if f<=160:
            rows.append(left.replace("f=10",f"f={f}"))
            if f<=158:
                rows.append(f"Aim f={f} down={f} up={f} held=False before=(1,2) native=(1,2)")
        rows.append((refused if f==100 else fire).replace("f=10",f"f={f}"))
    rows.append("Aim totals taps=192 shots=191 offTapFrame=0")
    ok,stats=audit(rows)
    assert not ok and stats["result"]=="CHECK" and not stats["complete"]
    assert stats["calls"]==192 and stats["compared"]==159 and stats["missing_release_trace"]==2
    assert stats["unmatched"]==32 and stats["rejected"]==1
    # No automatic pass for a long run even when every call succeeds.
    assert result([row.replace("ok=False","ok=True").replace("shots=191","shots=192")
                   for row in rows])=="CHECK"
    print("HOD shot trace and release checks OK")

if __name__=="__main__":
    if len(sys.argv)==1:
        test()
    else:
        with Path(sys.argv[1]).open(encoding="utf-8-sig",errors="replace") as stream:
            ok,stats=audit(stream)
        print("[" + stats["result"] + "]", stats)
        sys.exit(0 if ok else 1)

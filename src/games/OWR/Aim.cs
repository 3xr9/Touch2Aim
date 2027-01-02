using System;

// The game uses pixels from the center, with positive Y pointing up.
internal sealed class Aim {
    internal float X, Y;
    internal bool Down, Pending;
    const int HoldMs = 200;
    float last;
    long secondStart;

    internal bool CanThrow(long stamp) {
        return SecondDown && stamp - secondStart >= HoldMs;
    }
    internal bool GrenadePending, SecondDown, Locked;
    internal bool Released { get { return Locked && !Down && !SecondDown; } }

    internal void Cancel() { Down = Pending = false; GrenadePending = SecondDown = Locked = false; }

    internal void Read(int phase, float x, float y, float now, long stamp) {
        if (phase == 3) { Cancel(); return; }
        if (phase == 0) Cancel();
        if ((Down || SecondDown) && now-last > .6f) { Cancel(); return; }
        if (phase == 4) { if (Down || SecondDown) last = now; return; }
        if (phase == 2 || phase == 6) {
            if (phase == 2 ? !Down : !SecondDown) return;
            if (Down && SecondDown) {
                // Only time with both fingers down counts toward the hold.
                Locked = CanThrow(stamp);
                if (!Locked) GrenadePending = false;
            }
            if (phase == 2) Down = false;
            else SecondDown = false;
            last = now;
            return;
        }
        if (Locked) return;
        if (phase == 5) {
            if (Down && !SecondDown) {
                SecondDown = GrenadePending = true;
                secondStart = stamp;
            }
            return;
        }
        if (phase != 0 && (phase != 1 || !Down)) return;
        if (!(x >= 0 && x <= 1 && y >= 0 && y <= 1)) { Cancel(); return; }
        X = x - .5f;
        Y = .5f - y;
        Down = Pending = true;
        last = now;
    }

    internal bool Ready(long stamp) {
        return GrenadePending && (Locked || (Down && CanThrow(stamp)));
    }

    internal bool Apply(float now, int width, int height, out float x, out float y) {
        x = X * width;
        y = Y * height;
        if (now-last > .6f || (!Down && !Locked && now-last > .15f)) Cancel();
        if (!Down && !Pending && !Locked) return false;
        // A short tap can start and end between two frames.
        Pending = false;
        return true;
    }
}

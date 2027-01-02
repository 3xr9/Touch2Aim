# Incoming coordinates are normalized against the mirrored Windows desktop.
class Contact:
    def __init__(self,send,due):
        self.send,self.due=send,due
        self.id=None
        self.blocked=False
        self.resting=set()
        self.multi=False
        self.stats=dict(single_up=0,multi_primary_first=0,multi_other_first_or_together=0,
                        focus=0,invalid=0,outside=0,timeout=0,replaced=0)
    def cancel(self,reason="focus"):
        if self.id is not None:
            self.stats[reason]+=1
            self.send(3)
            self.id=None
            self.multi=False
            self.blocked=True
    def update(self,points,rect,screen,now):
        # A report is a snapshot of all tips still in contact. A missing
        # primary in a valid report is an up, even if another tip remains.
        if self.blocked:
            if not points:
                self.blocked=False
                self.resting.clear()
            return
        if not rect or min(rect[2:])<=0:
            self.cancel("invalid");self.blocked=bool(points);return
        self.resting.intersection_update(points)
        if self.id is not None and self.id not in points:
            # Preserve cancellation for an unrelated ID swap with no overlap
            # and no explicit up reported by the digitizer.
            if points and not self.multi and self.id not in getattr(points,"released",()):
                self.cancel("replaced");return
            reason=("multi_primary_first" if points else
                    "multi_other_first_or_together" if self.multi else "single_up")
            self.stats[reason]+=1
            self.send(2)
            self.id=None
            self.multi=False
            # No hand-off or extra shot from an already resting finger.
            self.resting=set(points)
            return
        if not points:return
        ident=self.id
        if ident is None:
            ident=next((k for k in points if k not in self.resting),None)
            if ident is None:return
        a,b=points[ident]
        x=(a*screen[0]-rect[0])/rect[2]
        y=(b*screen[1]-rect[1])/rect[3]
        if not (0<=x<=1 and 0<=y<=1):
            self.cancel("outside");self.blocked=True;return
        self.multi |= len(points)>1
        if self.id is None:
            self.id=ident
            self.start=self.pulse=now
            self.send(0,x,y)
        elif self.xy!=(x,y):self.send(1,x,y)
        self.xy=(x,y)
    def tick(self,now):
        if self.id is None:return
        if now-self.start>30:self.cancel("timeout")
        elif self.due(now,self.start,self.pulse):
            self.send(4)
            self.pulse=now


class OwrContact(Contact):
    """Keep aim on the first finger. The DLL checks the 200 ms hold."""
    def __init__(self, send, due):
        super().__init__(send, due)
        self.second = None
        self.previous = set()

    def cancel(self, reason="focus"):
        if self.id is None and self.second is not None:
            self.send(3)
        super().cancel(reason)
        self.second = None
        self.previous.clear()

    def update(self, points, rect, screen, now):
        super().update(points, rect, screen, now)
        # Both lifts may be in the same report. Send each one exactly once.
        if self.id is None:
            self.blocked = bool(points)
        if self.second is not None:
            if self.second not in points:
                self.send(6)
                self.second = None
        elif self.id is not None and len(points) == 2:
            other = next(k for k in points if k != self.id)
            if other not in self.previous:
                self.second = other
                self.send(5)
        # A new overlap during lockout can still generate a native right click.
        if self.blocked and len(points)>=2 and len(self.previous)==1:
            self.send(7)
        self.previous = set(points)

    def tick(self, now):
        # OWR allows steady fire for more than 30 seconds.
        if (self.id is not None or self.second is not None) and self.due(now, self.start, self.pulse):
            self.send(4)
            self.pulse = now


def run_windows(proc,send_packet,due):
    from .rawtouch import Reader,foreground,geometry,u
    import time
    from pathlib import Path
    owr = Path(proc.args[0]).name.casefold() == "operationwolf.exe"
    labels = "down,move,up,cancel,hold" + (",second_down,second_up,overlap" if owr else "")
    counts = [0] * (8 if owr else 5)
    print("Touch2Aim Windows bridge started",flush=True)
    def send(phase,x=0,y=0):
        send_packet(phase,x,y)
        counts[phase]+=1
        if phase in (2,3) or (phase==4 and counts[4]==1):
            if phase in (2,3):print("release reasons",gesture.stats,flush=True)
            print(labels,counts,flush=True)
    reader=Reader()
    print("Raw Input ready",flush=True)
    gesture = OwrContact(send,due) if owr else Contact(send,due)
    last=None
    while proc.poll() is None:
        hwnd=foreground(proc.pid)
        if hwnd!=last:
            gesture.cancel();last=hwnd;print("game foreground",bool(hwnd),geometry(hwnd) if hwnd else None,flush=True)
        for window,kind,points in reader.events(proc.pid):
            if kind!='touch' or not hwnd or window!=hwnd:
                gesture.cancel("invalid" if kind!="touch" else "focus");continue
            gesture.update(points,geometry(window),(u.GetSystemMetrics(0),u.GetSystemMetrics(1)),time.monotonic())
        if hwnd and foreground(proc.pid)==hwnd:gesture.tick(time.monotonic())
        else:gesture.cancel()
        time.sleep(.003)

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

def run_windows(proc,send_packet,due):
    from .rawtouch import Reader,foreground,geometry,u
    import time
    counts=[0]*5
    print("Touch2Aim Windows bridge started",flush=True)
    def send(phase,x=0,y=0):
        send_packet(phase,x,y)
        counts[phase]+=1
        if phase in (2,3) or (phase==4 and counts[4]==1):
            if phase in (2,3):print("release reasons",gesture.stats,flush=True)
            print("down,move,up,cancel,hold",counts,flush=True)
    reader=Reader()
    print("Raw Input ready",flush=True)
    gesture=Contact(send,due)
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

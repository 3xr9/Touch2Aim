"""Read touch events from XWayland while the game has focus."""
import ctypes as c, os, select, time

I,U,L,P,D=c.c_int,c.c_uint,c.c_ulong,c.c_void_p,c.c_double
ptr=c.POINTER
class Mask(c.Structure):
    _fields_=[('id',I),('length',I),('mask',ptr(c.c_ubyte))]
class Cookie(c.Structure):
    _fields_=[('type',I),('serial',L),('sent',I),('display',P),('ext',I),('kind',I),('cookie',U),('data',P)]
class Raw(c.Structure):
    _fields_=Cookie._fields_[:6]+[('time',L),('device',I),('source',I),('detail',I),('flags',I),('size',I),('axes',ptr(c.c_ubyte)),('values',ptr(D)),('raw',ptr(D))]
class Info(c.Structure):
    _fields_=[('id',I),('name',c.c_char_p),('use',I),('att',I),('enabled',I),('n',I),('classes',ptr(ptr(I)))]
def axes(r,previous):
    if r.size<=0 or not r.axes:return previous
    mask=r.axes[0]; k=0
    vals=list(previous)
    for j in range(2):
        if mask & (1<<j):
            vals[j]=r.values[k];k+=1
    return vals


def run_linux(proc,send,hold_due):
    x=c.CDLL('libX11.so.6'); xi=c.CDLL('libXi.so.6')
    x.XOpenDisplay.restype=P
    d=P(x.XOpenDisplay(None))
    if not d:raise RuntimeError('No XWayland display')
    root=x.XDefaultRootWindow(d)
    major,minor=I(2),I(2)
    if xi.XIQueryVersion(d,c.byref(major),c.byref(minor))!=0:raise RuntimeError('XI2.2 unavailable')
    count=I()
    xi.XIQueryDevice.restype=ptr(Info)
    dev=xi.XIQueryDevice(d,0,c.byref(count))
    sources={}
    for i in range(count.value):
        v=dev[i]
        if v.enabled and v.name.startswith(b'xwayland-touch:'):
            limits={}
            for j in range(v.n):
                a=v.classes[j]
                if a[0]==2:limits[a[2]]=c.cast(a,ptr(D))[3:5]
            if 0 in limits and 1 in limits:sources[v.id]=limits
    if not sources:raise RuntimeError("No XWayland touchscreen")
    print('Touch bridge ready',list(sources),flush=True)
    def listen(enabled):
        # XI_RawTouchBegin, Update, End. No mouse or keyboard events.
        bits=sum(1<<n for n in (22,23,24)) if enabled else 0
        array=(c.c_ubyte*4).from_buffer_copy(bits.to_bytes(4,'little'))
        mask=Mask(1,4,array)
        xi.XISelectEvents(d,root,c.byref(mask),1)
        x.XSync(d,1)
    def geometry(win):
        rx,ry=I(),I()
        child=L(); w,h=U(),U(); ignored=U()
        if not x.XGetGeometry(d,win,c.byref(child),c.byref(rx),c.byref(ry),c.byref(w),c.byref(h),c.byref(ignored),c.byref(ignored)):return None
        x.XTranslateCoordinates(d,win,root,0,0,c.byref(rx),c.byref(ry),c.byref(child))
        return rx.value,ry.value,w.value,h.value
    def focused():
        win=L();dummy=I()
        x.XGetInputFocus(d,c.byref(win),c.byref(dummy))
        return win.value
    def isgame(win):
        if win<2:return False
        name=c.c_char_p()
        if not x.XFetchName(d,win,c.byref(name)):return False
        if os.getenv("TOUCH2AIM_GAME") == "OWR":
            ok=(name.value or b"").lower() in (b"operation wolf returns first mission", b"operation wolf returns: first mission")
        elif os.getenv("TOUCH2AIM_GAME") == "HOD2":
            ok=(name.value or b"").lower() in (b"the house of the dead 2 remake", b"the house of the dead 2: remake")
        else:
            ok=name.value==b'The House of the Dead Remake'
        x.XFree(name)
        return ok
    owr = os.getenv("TOUCH2AIM_GAME") == "OWR"
    contacts = set()
    second = None
    active=0; finger=None; vals=[None,None]; last_hold=0; start=0; valid=False
    buf=(L*24)()
    ck=Cookie.from_buffer(buf)
    fd=x.XConnectionNumber(d)
    while proc.poll() is None:
        win=focused()
        if win!=active:
            new=win if isgame(win) else 0
            if active!=new:
                if finger is not None or second is not None:send(3)
                finger=None
                contacts.clear()
                second = None
                listen(bool(new));active=new
                print('Game focus',bool(active),flush=True)
        if not active:time.sleep(.15);continue
        if not x.XPending(d):select.select([fd],[],[],.05)
        while x.XPending(d):
            x.XNextEvent(d,c.byref(buf))
            if ck.type!=35 or ck.kind not in (22,23,24) or not x.XGetEventData(d,c.byref(ck)):continue
            try:
                r=Raw.from_address(ck.data)
                if r.source not in sources or focused()!=active:continue
                contact = (r.source, r.detail)
                if owr:
                    if ck.kind == 24:
                        contacts.discard(contact)
                        if contact == second:
                            send(6)
                            second = None
                    elif ck.kind == 22:
                        if contact in contacts:
                            continue
                        contacts.add(contact)
                        if len(contacts) > 1:
                            # Track this button by touch ID, never by its position.
                            if (len(contacts) == 2 and finger is not None
                                    and finger[0] == r.source and valid):
                                second = contact
                                send(5)
                            continue
                if ck.kind==22:
                    if finger is not None:continue
                    rect=geometry(active)
                    screen=geometry(root)
                    if not rect or not screen:continue
                    finger=contact; vals=[None,None];start=time.monotonic();valid=False;last_hold=start
                if finger!=contact:continue
                if ck.kind==24:
                    send(2);finger=None;continue
                vals=axes(r,vals)
                if None in vals:continue
                point=[]
                for j in range(2):
                    lo,hi=sources[r.source][j]
                    point.append(((vals[j]-lo)/(hi-lo)*screen[j+2]-rect[j])/rect[j+2])
                if all(0<=q<=1 for q in point):
                    send(ck.kind-22,*point);valid=True
                else:send(3);finger=None;second=None
            finally:x.XFreeEventData(d,c.byref(ck))
        # Keep the bridge alive even if only the second finger remains.
        if finger is not None or second is not None:
            now=time.monotonic()
            if (now-start>30 and not owr) or focused()!=active:
                send(3);finger=None;second=None
            elif valid and hold_due(now,start,last_hold):
                # Separate heartbeat. Never reissue down, move or release.
                if last_hold==start and os.getenv("TOUCH2AIM_GAME")=="HOD2":
                    print("Hold started",flush=True)
                send(4);last_hold=now
    x.XCloseDisplay(d)

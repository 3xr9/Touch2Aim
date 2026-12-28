"""Read touch screen input while the target process is foreground."""
import ctypes as c
from ctypes import wintypes as w
import struct, sys
P,U,H=c.c_void_p,c.c_uint,c.c_ushort
if sys.platform == 'win32':
    u=c.WinDLL('user32',use_last_error=True)
    hid=c.WinDLL('hid')
    u.GetForegroundWindow.restype=P
    u.CreateWindowExW.restype=P
    u.DispatchMessageW.restype=c.c_ssize_t
    u.SetProcessDpiAwarenessContext(P(-4))

class Registration(c.Structure):
    _fields_=[('page',H),('usage',H),('flags',U),('target',P)]
def check(ok):
    if not ok: raise c.WinError(c.get_last_error())
def foreground(pid):
    hwnd=u.GetForegroundWindow()
    owner=U()
    u.GetWindowThreadProcessId(P(hwnd),c.byref(owner))
    return hwnd if owner.value==pid else None
def geometry(hwnd):
    r=w.RECT();pt=w.POINT()
    if not (u.GetClientRect(P(hwnd),c.byref(r)) and u.ClientToScreen(P(hwnd),c.byref(pt))):return
    if r.right>0 and r.bottom>0:return (pt.x,pt.y,r.right,r.bottom)
# Windows HIDP_CAPS and HIDP_VALUE_CAPS. Keep the Windows field sizes.
class Caps(c.Structure):
    _fields_ = [
        ("usage", H), ("page", H), ("input_size", H), ("output_size", H),
        ("feature_size", H), ("reserved", H*17), ("nodes", H),
        ("buttons", H), ("values", H), ("other_counts", H*7),
    ]

class ValueCaps(c.Structure):
    _fields_ = [
        ("page", H), ("report", c.c_ubyte), ("alias", c.c_ubyte),
        ("flags", H), ("link", H), ("link_usage", H), ("link_page", H),
        ("is_range", c.c_ubyte), ("other_flags", c.c_ubyte*5),
        ("bits", H), ("count", H), ("reserved", H*5),
        ("units_exp", U), ("units", U), ("low", c.c_int32), ("high", c.c_int32),
        ("physical_min", c.c_int32), ("physical_max", c.c_int32),
        ("usage", H), ("usage_max", H), ("other_fields", H*6),
    ]

    def has(self, page, usage):
        last = self.usage_max if self.is_range else self.usage
        return self.page == page and self.usage <= usage <= last

def layouts(values):
    """Find contact IDs and their X and Y limits for each touch report."""
    result = {}
    for report in {v.report for v in values if v.has(13, 0x54)}:
        fields = [v for v in values if v.report == report]
        links = sorted({v.link for v in fields if v.has(13, 0x51)})
        slots = []
        for link in links:
            axes = []
            for usage in (0x30, 0x31):
                axis = next((v for v in fields if v.link == link and v.has(1, usage)), None)
                if axis is None or not 0 <= axis.low < axis.high:
                    break
                axes.append((axis.low, axis.high))
            if len(axes) == 2:
                slots.append((link, *axes))
        if slots and len(slots) == len(links):
            result[report] = slots
    return result

def device(handle):
    size=U()
    u.GetRawInputDeviceInfoW(P(handle),0x20000005,None,c.byref(size))
    if not size.value:return
    pp=c.create_string_buffer(size.value)
    if u.GetRawInputDeviceInfoW(P(handle),0x20000005,pp,c.byref(size))==-1:return
    caps = Caps()
    if hid.HidP_GetCaps(pp, c.byref(caps)) != 0x110000 or caps.page != 13:
        return
    if caps.usage != 4:
        return
    count = H(caps.values)
    values = (ValueCaps * count.value)()
    if hid.HidP_GetValueCaps(0, values, c.byref(count), pp) != 0x110000:
        print("Cannot read touch screen fields", flush=True)
        return
    reports = layouts(values[:count.value])
    if not reports:
        print("Unsupported touch screen report format", flush=True)
        return
    print("Touch screen reports (ID, link, X/Y limits)", reports, flush=True)
    return pp, reports

def normalize(value, limits):
    low, high = limits
    if not low <= value <= high:
        raise ValueError("touch outside HID limits")
    return (value - low) / (high - low)

class Tips(dict):
    """Active contacts plus explicit tip-up IDs in this HID report."""
    def __init__(self):
        super().__init__()
        self.released=set()

def decode(pp,b,slots):
    def value(page,link,usage):
        v=U()
        status=hid.HidP_GetUsageValue(0,page,link,usage,c.byref(v),pp,b,len(b))
        if status!=0x110000:raise ValueError(hex(status & 0xffffffff))
        return v.value
    count=value(13,0,0x54)
    if count>len(slots):raise ValueError('split touch reports are not supported')
    points=Tips()
    for link,x_limits,y_limits in slots[:count]:
        usages=(H*16)();n=U(16)
        status=hid.HidP_GetUsages(0,13,link,usages,c.byref(n),pp,b,len(b))
        if status!=0x110000:raise ValueError(hex(status & 0xffffffff))
        ident=value(13,link,0x51)
        if 0x42 not in usages[:n.value]:
            points.released.add(ident)
        else:
            points[ident]=(normalize(value(1,link,0x30),x_limits),
                           normalize(value(1,link,0x31),y_limits))
    return points
class Reader:
    def __init__(self):
        self.hwnd=u.CreateWindowExW(0,'STATIC','Touch2Aim receiver',0,0,0,0,0,P(-3),None,None,None)
        check(self.hwnd)
        a=(Registration*1)(Registration(13,4,0x100,self.hwnd))
        check(u.RegisterRawInputDevices(a,1,c.sizeof(Registration)))
        self.devices={}
        self.report_errors=set()
    def events(self,pid):
        m=w.MSG()
        while u.PeekMessageW(c.byref(m),None,0,0,1):
            try:
                if m.message!=0xff:continue
                hwnd=foreground(pid)
                if not hwnd:continue
                size=U()
                u.GetRawInputData(P(m.lParam),0x10000003,None,c.byref(size),24)
                if size.value<32 or size.value>65536:continue
                buf=c.create_string_buffer(size.value)
                if u.GetRawInputData(P(m.lParam),0x10000003,buf,c.byref(size),24)==-1:continue
                handle=struct.unpack_from('<Q',buf,8)[0]
                if handle not in self.devices:self.devices[handle]=device(handle)
                dev=self.devices[handle]
                if not dev:continue
                pp,reports=dev
                length,num=struct.unpack_from('<II',buf,24)
                if not length or 32+length*num>size.value:continue
                for i in range(num):
                    b=buf.raw[32+i*length:32+(i+1)*length]
                    if b[0] in reports:
                        try:points=decode(pp,b,reports[b[0]])
                        except ValueError as exc:
                            error = (handle, b[0], str(exc))
                            if error not in self.report_errors:
                                self.report_errors.add(error)
                                print("Touch report error", b[0], str(exc), flush=True)
                            yield hwnd,'error',str(exc)
                        else:yield hwnd,'touch',points
            finally:u.DispatchMessageW(c.byref(m))


if __name__ == "__main__" and "--check" in sys.argv:
    print("registered", Reader().hwnd)

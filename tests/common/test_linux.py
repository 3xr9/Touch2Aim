"""Feed raw XInput events to the Linux reader without a display."""
import ctypes as c
from unittest.mock import Mock, patch
from linux import touch

# Build one device with two axes. Keep the buffers alive for the reader.
limits = [(touch.D * 5)(0, 0, 0, 0, high) for high in (1000, 2000)]
classes = (touch.ptr(touch.I) * 2)()
for axis, data in enumerate(limits):
    classes[axis] = c.cast(data, touch.ptr(touch.I))
    classes[axis][0] = 2
    classes[axis][2] = axis
device = touch.Info(7, b'xwayland-touch:test', 0, 0, 1, 2, classes)
events = [
    (22, 1, 3, 250, 1500),  # down
    (22, 2, 3, 100, 100),   # ignore the other finger
    (24, 2, 0, 0, 0),
    (23, 1, 1, 750, 0),     # X only
    (23, 1, 2, 500, 0),     # Y only
    (24, 1, 0, 0, 0),
    (22, 3, 3, 500, 1000),
    (23, 3, 3, 1100, 0),    # cancel outside the game
    (24, 3, 0, 0, 0),
]
raw = touch.Raw(source=7)
mask = c.c_ubyte()
values = (touch.D * 2)()
raw.size, raw.axes, raw.values = 1, c.pointer(mask), values


def next_event(display, buffer):
    kind, finger, flags, x, y = events.pop(0)
    cookie = touch.Cookie.from_buffer(buffer._obj)
    cookie.type, cookie.kind, cookie.data = 35, kind, c.addressof(raw)
    raw.detail, mask.value = finger, flags
    values[:] = x, y


def geometry(display, window, root, x, y, width, height, *args):
    width._obj.value, height._obj.value = 1280, 720
    return 1


def devices(display, kind, count):
    count._obj.value = 1
    return [device]


x, xi, proc = Mock(), Mock(), Mock()
x.XOpenDisplay.return_value = 1
x.XDefaultRootWindow.return_value = 2
x.XGetInputFocus.side_effect = lambda d, w, i: setattr(w._obj, 'value', 3)
x.XFetchName.side_effect = lambda d, w, name: setattr(name._obj, 'value', b'The House of the Dead Remake') or 1
x.XGetGeometry.side_effect = geometry
x.XPending.side_effect = lambda d: len(events)
x.XNextEvent.side_effect = next_event
xi.XIQueryVersion.return_value = 0
xi.XIQueryDevice.side_effect = devices
original = events.copy()
proc.poll.side_effect = [None, 0]
sent = []
with patch.object(c, 'CDLL', side_effect=[x, xi]), patch.dict(touch.os.environ, TOUCH2AIM_GAME='HOD'):
    touch.run_linux(proc, lambda *args: sent.append(args), lambda *args: False)
assert sent == [(0, .25, .75), (1, .75, .75), (1, .75, .25), (2,), (0, .5, .5), (3,)], sent
print("Linux down, drag, release, second finger and cancel OK")

for window in (b"Operation Wolf Returns First Mission", b"Operation Wolf Returns First Mission VR"):
    events[:] = original
    x.XFetchName.side_effect = lambda d,w,name: setattr(name._obj,'value',window) or 1
    proc.poll.side_effect = [None, 0]
    received = []
    with patch.object(c,'CDLL',side_effect=[x,xi]), patch.dict(touch.os.environ,TOUCH2AIM_GAME='OWR'):
        touch.run_linux(proc,lambda *args: received.append(args),lambda *args: False)
    expected = sent[:1] + [(5,), (6,)] + sent[1:]
    assert received == ([] if window.endswith(b" VR") else expected), received

# A held second finger, its moves and a third contact must not repeat the throw.
# Never turn a remaining finger into the new aim after the first finger lifts.
events[:] = [
    (22,1,3,250,1500), (22,2,3,800,100), (22,2,3,800,100),
    (23,2,3,100,200), (22,3,3,120,100), (24,3,0,0,0),
    (23,1,1,750,0), (24,2,0,0,0), (22,4,3,120,300),
    (24,1,0,0,0), (23,4,3,110,100), (22,5,3,100,100),
    (24,4,0,0,0), (24,5,0,0,0), (22,6,3,500,1000), (24,6,0,0,0),
]
window = b"Operation Wolf Returns: First Mission"
proc.poll.side_effect = [None, 0]
received = []
with patch.object(c,'CDLL',side_effect=[x,xi]), patch.dict(touch.os.environ,TOUCH2AIM_GAME='OWR'):
    touch.run_linux(proc,lambda *args: received.append(args),lambda *args: False)
assert received == [(0,.25,.75),(5,),(1,.75,.75),(6,),(5,),(2,),(6,),(0,.5,.5),(2,)], received
print("OWR second finger only, no repeat or aim switch OK")

# Feed the same alternating lift orders as the Windows contact test.
events[:] = [
    (22,1,3,250,1500), (22,2,3,750,1500), (24,1,0,0,0), (24,2,0,0,0),
    (22,2,3,750,1500), (22,1,3,250,1500), (24,1,0,0,0), (24,2,0,0,0),
] * 20
proc.poll.side_effect = [None, 0]
received = []
with patch.object(c,'CDLL',side_effect=[x,xi]), patch.dict(touch.os.environ,TOUCH2AIM_GAME='OWR'):
    touch.run_linux(proc,lambda *args: received.append(args),lambda *args: False)
assert received == [(0,.25,.75),(5,),(2,),(6,),(0,.75,.75),(5,),(6,),(2,)] * 20
print("Linux OWR 40 alternating contacts and both lift orders OK")

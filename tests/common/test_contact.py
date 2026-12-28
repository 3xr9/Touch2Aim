from windows.win_contact import Contact
from bridge import hold_due
events=[]
g=Contact(lambda *args:events.append(args),hold_due)
def feed(pts,t):g.update(pts,(0,0,1920,1080),(1920,1080),t)
feed({0:(.1,.2)},0)
g.tick(.25)
g.tick(.31)
g.tick(.36)
g.tick(.4)
feed({0:(.9,.8)},.41)
feed({},.5)
assert events==[(0,.1,.2),(4,),(4,),(1,.9,.8),(2,)],events
events.clear()
feed({1:(.5,.5)},1)
g.cancel()
feed({1:(.6,.5)},1.1)
feed({},1.2)
assert events==[(0,.5,.5),(3,)],events
events.clear()
g.update({2:(.5,.5)},(480,270,960,540),(1920,1080),2)
feed({3:(.3,.4)},2.1)
feed({},2.2)
assert events==[(0,.5,.5),(3,)],events
print('contact tests OK')

# Both lift orders, simultaneous contacts, persistent second finger, focus loss.
def scenario(frames,expected):
    output=[]
    state=Contact(lambda *a:output.append(a),hold_due)
    for i,p in enumerate(frames):
        if p=="blur":state.cancel()
        elif p=="timeout":state.tick(31)
        elif p=="hold":state.tick(.6)
        else:state.update(p,(0,0,1920,1080),(1920,1080),i*.01)
    assert [e[0] for e in output]==expected,(output,frames)
    return state,output
a={1:(.2,.3)}
b={2:(.8,.7)}
ab={**a,**b}
ba={**b,**a}
for pair in (ab,ba):
    for start in ([a,pair],[pair]):
        for tail in ([a,{}],[b,{}],[{}]):
            state,out=scenario(start+tail,[0,2])
            assert sum(state.stats.values())==1 and state.stats["single_up"]==0
state,out=scenario([a,ba,b,b,"hold",ab,b,{}],[0,2,0,2])
assert state.stats["multi_primary_first"]==2
assert out[0]==out[2]==(0,.2,.3)
scenario([a,ab,"blur",b,{},a,{}],[0,3,0,2])
scenario([a,ab,"timeout",b,{}],[0,3])
scenario([a,ab,{1:(1.2,.4)},{}],[0,3])
scenario([a,ab,"hold",b,"hold",{}],[0,4,2])
scenario([a,ab,{1:(.6,.5),**b},b,{}],[0,1,2])
scenario([a,ab,b,{}]*100,[0,2]*100)
from windows import rawtouch as raw
snap=raw.Tips()
snap.update(b)
snap.released.add(1)
scenario([a,snap,b,{}],[0,2])
print("multi-touch regression tests OK")

# Check the Windows layout even when the tests run on Linux.
assert raw.c.sizeof(raw.Caps) == 64 and raw.Caps.values.offset == 48
assert raw.c.sizeof(raw.ValueCaps) == 72 and raw.ValueCaps.usage.offset == 56

def fields(report, link, x, y):
    return [
        raw.ValueCaps(report=report, page=13, usage=0x54),
        raw.ValueCaps(report=report, page=13, link=link, usage=0x51),
        raw.ValueCaps(report=report, page=1, link=link, usage=0x30, low=x[0], high=x[1]),
        raw.ValueCaps(report=report, page=1, link=link, usage=0x31, low=y[0], high=y[1]),
    ]

# Use made-up report IDs and axis limits.
single = fields(2, 1, (0,4000), (0,3000))
other = fields(7, 3, (100,1100), (50,2050))
reports = raw.layouts(single + other + fields(7, 6, (100,1100), (50,2050)))
assert reports[2] == [(1,(0,4000),(0,3000))]
assert raw.layouts(other[:-1]) == {}
assert raw.layouts(fields(1,1,(0,0),(0,5))) == {}
assert raw.normalize(4000, reports[2][0][1]) == 1
assert raw.normalize(0, reports[2][0][2]) == 0

class FakeHid:
    def HidP_GetUsageValue(self, kind, page, link, usage, out, pp, data, size):
        out._obj.value = {0x54:2, 0x51:link, 0x30:600, 0x31:550}[usage]
        return 0x110000

    def HidP_GetUsages(self, kind, page, link, out, count, pp, data, size):
        out[0] = 0x42
        count._obj.value = int(link == 3)
        return 0x110000

raw.hid = FakeHid()
tips = raw.decode(None, b'\x07', reports[7])
assert tips == {3:(.5,.25)} and tips.released == {6}
try:
    raw.decode(None, b'\x02', reports[2])
except ValueError as exc:
    assert 'split' in str(exc)
else:
    raise AssertionError("Accepted a partial touch report")
print("HID layout tests OK")

# A new tap can jump across the screen without a move in between.
for width,height in ((1280,720),(1920,1080),(1920,1200)):
    out=[]
    c=Contact(lambda *e:out.append(e),hold_due)
    for i in range(100):
        p=(.8 if i%2 else .2,.5)
        c.update({i:p},(0,0,width,height),(width,height),i)
        c.update({},(0,0,width,height),(width,height),i+.05)
        assert out[2*i:]==[(0,*p),(2,)]
print("Alternating touch positions OK")

# The public reader registers just the touch screen and reads a raw HID report.
from unittest.mock import Mock, patch
import struct
api = Mock()
api.CreateWindowExW.return_value = 11
def next_message(message, *args):
    if api.PeekMessageW.call_count > 1: return False
    message._obj.message = 0xff
    return True

def read_input(handle, command, buf, size, header):
    data = struct.pack("<8xQ8xII", 8, 1, 1) + b"\x07"
    size._obj.value = len(data)
    if buf is not None:
        buf.raw = data
    return len(data)

api.GetRawInputData.side_effect = read_input
with patch.object(raw, "u", api, create=True), patch.object(raw, "foreground", return_value=12), \
        patch.object(raw, "device", return_value=(None, reports)):
    reader = raw.Reader()
    devices, count, size = api.RegisterRawInputDevices.call_args.args
    assert count == 1 and (devices[0].page, devices[0].usage) == (13, 4)
    api.PeekMessageW.side_effect = next_message
    assert list(reader.events(13)) == [(12, "touch", tips)]
print("Touch screen registration and raw input OK")

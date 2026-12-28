"""Run a Unity game on the current GNOME mirror, then restore the previous modes."""
import argparse, re, signal, subprocess, sys, time
import dbus

api = 'org.gnome.Mutter.DisplayConfig'
display = dbus.Interface(dbus.SessionBus().get_object(api, '/org/gnome/Mutter/DisplayConfig'), api)

def state():
    serial, monitors, logical, _ = display.GetCurrentState()
    if len(logical) != 1 or logical[0][2] != 1 or logical[0][3] != 0:
        raise SystemExit('Use one display or mirrored displays at 100% scale with no rotation.')
    modes = {tuple(device): choices for device, choices, _ in monitors}
    layout = logical[0]
    active = {tuple(d): next(x[0] for x in modes[tuple(d)] if x[6].get('is-current')) for d in layout[5]}
    return serial, layout, modes, active

def apply(target):
    serial, layout, _, active = state()
    if active.keys() != target.keys():
        raise RuntimeError('Display settings changed. Stopped switching modes.')
    outputs = [(d[0], mode, dbus.Dictionary({},signature='sv')) for d,mode in target.items()]
    for method in (0,1): # verify, temporary
        display.ApplyMonitorsConfig(serial, method, [(*layout[:5], outputs)], {})
    for _ in range(30):
        time.sleep(.1)
        if state()[3] == target:
            print('Display:', *map(str,target.values()), flush=True)
            return
    raise RuntimeError('Could not verify the display mode.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--resolution', required=True)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if not re.fullmatch('[1-9][0-9]{2,4}x[1-9][0-9]{2,4}',args.resolution) or not args.command:
        parser.error('--resolution WIDTHxHEIGHT command ...')
    w,h=map(int,args.resolution.split('x'))
    _,_,modes,old=state()
    new={}
    for dev,mode in old.items():
        options=[x for x in modes[dev] if x[1:3]==(w,h) and 1. in x[5]]
        if not options: parser.error(f'{dev[0]}: unsupported {w}x{h}')
        new[dev]=max(options,key=lambda x:(x[0]==mode,x[3]))[0]
    child=None
    def stop(sig, frame):
        if child is None: raise SystemExit(128+sig)
        if child.poll() is None: child.send_signal(sig)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,stop)
    try:
        if old!=new:apply(new)
        child=subprocess.Popen(args.command+['-screen-width',str(w),'-screen-height',str(h)])
        return child.wait()
    finally:
        if old!=new and state()[3]==new:apply(old)

if __name__=='__main__':sys.exit(main())

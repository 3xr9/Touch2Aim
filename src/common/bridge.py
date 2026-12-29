"""Start the game and send touch events over a local socket."""
import os, secrets, socket, struct, subprocess, sys, time

# Hold is based on the current contact ID only, independent of game state.
def hold_due(now,started,previous):
    return now-started>=.30 and now-previous>=.08

def bridge(proc, sock, port, key):
    def send(phase, x=0, y=0):
        # Both games read the same 49 bytes. Time is in milliseconds.
        packet = struct.pack("<32sqBff", key.encode(), time.time_ns() // 1000000, phase, x, y)
        sock.sendto(packet, ("127.0.0.1", port))

    if sys.platform == "win32":
        from windows.win_contact import run_windows
        return run_windows(proc, send, hold_due)
    from linux.touch import run_linux
    return run_linux(proc, send, hold_due)


if __name__=='__main__':
    key=secrets.token_hex(16)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        proc=subprocess.Popen(sys.argv[1:],env=dict(os.environ,TOUCHGAME_KEY=key,TOUCHGAME_PORT=str(port),
                                            TOUCH2AIM_WINDOWS_TOUCH="1" if sys.platform=="win32" else "0"))
        try:bridge(proc,sock,port,key)
        except Exception:
            import traceback
            traceback.print_exc()
        sys.exit(proc.wait())

"""Check both input paths without opening a device or a game."""
from unittest.mock import Mock, patch
import struct
import bridge

for platform, reader in (("linux", "linux.touch.run_linux"),
                         ("win32", "windows.win_contact.run_windows")):
    sock = Mock()
    with patch(reader) as run, patch.object(bridge.sys, "platform", platform):
        bridge.bridge(None, sock, 12345, "x" * 32)
        proc, send, due = run.call_args.args
        assert due is bridge.hold_due
        with patch.object(bridge.time, "time_ns", return_value=1234567890):
            send(1, 0.25, 0.75)
        packet, address = sock.sendto.call_args.args
        assert address == ("127.0.0.1", 12345)
        assert len(packet) == 49
        assert struct.unpack("<32sqBff", packet) == (b"x"*32, 1234, 1, 0.25, 0.75)
print("Linux and Windows touch packet tests OK")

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

import runpy
import io
from contextlib import redirect_stderr

# The host must override inherited flags even when Wine runs a Windows EXE.
import os
for platform, reader, flag in (("linux", "linux.touch.run_linux", "0"),
                               ("win32", "windows.win_contact.run_windows", "1")):
    with patch("subprocess.Popen") as start, patch("socket.socket"), patch(reader), \
            patch.object(bridge.sys, "platform", platform), \
            patch.dict(os.environ, TOUCH2AIM_WINDOWS_TOUCH=str(1-int(flag))):
        start.return_value.wait.return_value = 0
        try:
            runpy.run_path(bridge.__file__, run_name="__main__")
        except SystemExit as result:
            assert result.code == 0
        assert start.call_args.kwargs["env"]["TOUCH2AIM_WINDOWS_TOUCH"] == flag
print("Linux and Windows input flags OK")

# K4: The bridge reports the game's exit code even after an input error.
errors = io.StringIO()
with patch("subprocess.Popen") as start, patch("socket.socket"), \
        patch.object(bridge.sys, "platform", "linux"), \
        patch("linux.touch.run_linux", side_effect=RuntimeError("test input failed")), \
        redirect_stderr(errors):
    start.return_value.wait.return_value = 0
    try:
        runpy.run_path(bridge.__file__, run_name="__main__")
    except SystemExit as result:
        assert result.code == 0, "K4 changed: review bridge exit status"
    else:
        raise AssertionError("Missing bridge exit status")
    start.return_value.wait.assert_called_once()
    assert "RuntimeError: test input failed" in errors.getvalue()
print("[KNOWN K4] Input error logged but a successful game exit still gives code 0.")

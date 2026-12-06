"""The PIME Key Bridge entry point.

The bridge watches the keyboard, forwards the keys of the windows it is told
about to the PIME backend, and puts the committed text back into the focused
control.

The backend decides what every key means, exactly as it does for a host the
C++ client owns: the bridge asks it, and the answer says whether the key
belongs to the backend or to the application.  The bridge therefore waits for
that answer before the key reaches the application.

Architecture and design by asdf80730.  Implementation generated with AI
assistance from omp (MiniMax-M3.1-Flash).
SPDX-License-Identifier: LGPL-2.1-or-later
"""

import argparse
import sys
import threading
import time

from . import overlay as overlay_module
from . import protocol
from . import win32
from .bridge import DEFAULT_ANSWER_TIMEOUT, KeyBridge, describe_mode
from .echo import EchoWriter
from .keyevent import KeyEvent

# The Windows 11 taskbar search flyout: the island itself lives in
# SearchHost.exe, the window that owns it in TextInputHost.exe.
DEFAULT_TARGETS = ("searchhost.exe", "textinputhost.exe")

# The virtual key codes of the characters the probe types.
PROBE_KEYS = {"j": 0x4A, "i": 0x49, "5": 0x35, " ": 0x20, "\r": 0x0D}

# How long the hook waits for the backend's answer to a key before it gives
# up on the backend and lets the keys of the target reach the application.
ANSWER_TIMEOUT = DEFAULT_ANSWER_TIMEOUT

# The clock the debug output counts from.
T0 = time.time()


def stamp():
    """The time since the bridge started, for the debug output."""
    return "[%7.3f]" % (time.time() - T0)


# The hook thread and the worker thread both write to the trace, so a line
# has to go out in one write: two threads that print in parts cut each
# other's lines in half.
_trace_lock = threading.Lock()


def log(message):
    """Write one line of trace output, whole."""
    with _trace_lock:
        print(message, flush=True)


class ForegroundFilter:
    """Decides whether the keyboard hook should swallow a key.

    Only the keys of the target executables are forwarded; every other key
    goes to the application untouched.
    """

    def __init__(self, targets, debug=False):
        self._targets = set(target.lower() for target in targets)
        self._names = {}
        self._debug = debug
        self._last_foreground = None

    @property
    def targets(self):
        return sorted(self._targets)

    def _observe_foreground(self, process, class_name, title):
        current = (process or "", class_name or "", title or "")
        if current == self._last_foreground:
            return None
        self._last_foreground = current
        return current

    def matches(self):
        hwnd = win32.user32.GetForegroundWindow()
        if not hwnd:
            if self._debug:
                if self._observe_foreground("", "", "") is not None:
                    log(stamp() + " foreground: none matched=False")
            return False
        name = self._name_of(hwnd)
        matched = name is not None and name.lower() in self._targets
        if self._debug:
            process, class_name, title = win32.window_info(hwnd)
            changed = self._observe_foreground(process or name or "", class_name,
                                               title)
            if changed is not None:
                log(stamp() +
                    " foreground: process=%s class=%s title=%r matched=%s" %
                    (changed[0], changed[1], changed[2], matched))
        return matched

    def _name_of(self, hwnd):
        """The executable that owns `hwnd`, cached per window."""
        name = self._names.get(hwnd)
        if name is None:
            name = win32.process_name_for_window(hwnd)
            if len(self._names) > 64:
                self._names.clear()
            self._names[hwnd] = name
        return name


def synthetic_event(character):
    """A key event for a character, as the hook would report it."""
    virtual_key = PROBE_KEYS[character]
    return KeyEvent(virtual_key, 0, False, False, ord(character),
                    win32.key_state_array(virtual_key))


def run_probe(args):
    """Type a syllable into the backend and print what it answers."""
    with protocol.LauncherPipe().connect() as pipe:
        pipe.handshake(args.profile)
        command_id, _ = describe_mode(pipe.activate())
        log("mode command: %s" % command_id)
        for character in "ji5 \r":
            reply = pipe.key_down(synthetic_event(character))
            log("%r -> %s" % (character, "the backend's" if reply is not None
                              else "the application's"))
            log("    %s" % (reply,))
        if command_id is None:
            log("the backend offers no mode switch")
            return 0
        reply = pipe.command(command_id)
        _, mode = describe_mode(reply)
        log("toggle -> %s" % mode)
        log("    %s" % (reply,))
        pipe.terminate_composition()
        after = pipe.key_down(synthetic_event("j"))
        log("'j' after the toggle -> %s" %
            ("the backend's" if after is not None else "the application's"))
    return 0


def run(args):
    """Run the bridge until it is interrupted."""
    targets = args.target or list(DEFAULT_TARGETS)
    foreground = ForegroundFilter(targets, debug=args.debug)

    pipe = protocol.LauncherPipe().connect()
    pipe.handshake(args.profile)
    activate_reply = pipe.activate()
    command_id, initial_mode = describe_mode(activate_reply)
    overlay = overlay_module.CandidateOverlay().start()
    echo = EchoWriter(win32.inject_text, win32.inject_backspaces)

    log("PIME key bridge: profile %s, targets %s" %
        (args.profile, ", ".join(foreground.targets)))
    log("PIME key bridge: %s mode" % (initial_mode or "unknown"))
    if command_id is None:
        log("PIME key bridge: the backend offers no mode switch; "
            "Ctrl+Space belongs to the application")

    bridge = KeyBridge(
        pipe,
        is_target_foreground=foreground.matches,
        echo=echo,
        overlay=overlay,
        command_id=command_id,
        answer_timeout=ANSWER_TIMEOUT,
        log=log,
        debug=args.debug,
    )
    hook = win32.KeyboardHook(bridge.on_key)
    hook.start()
    try:
        bridge.serve()
    except KeyboardInterrupt:
        log("")
    finally:
        bridge.stop()
        hook.stop()
        overlay.stop()
        try:
            pipe.deactivate()
        except protocol.PipeError:
            pass
        pipe.close()
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="pime-keybridge",
        description="Forward the keys of a window TSF never reaches to the "
                    "PIME backend, and type the composed text back into it.")
    parser.add_argument("--profile", default=protocol.DEFAULT_PROFILE,
                        help="the language profile GUID of the backend "
                             "(default: the chewing module)")
    parser.add_argument("--target", action="append", default=[], metavar="EXE",
                        help="an executable whose keys are forwarded; "
                             "repeatable (default: %s)" %
                             ", ".join(DEFAULT_TARGETS))
    parser.add_argument("--debug", action="store_true",
                        help="print every key event and every reply")
    parser.add_argument("--probe", action="store_true",
                        help="send a synthetic key sequence to the backend and "
                             "print the replies, without touching the keyboard")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.probe:
        return run_probe(args)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())

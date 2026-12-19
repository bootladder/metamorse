"""Linux key input against a fake evdev: device selection, unplugging. Stdlib only."""
import errno
import types
import unittest

from metamorse.inputs.key import linux

KEY_A, KEY_Z, KEY_SPACE, KEY_LEFTMETA, EV_KEY = 30, 44, 57, 125, 1


class FakeDevice:
    def __init__(self, path, name, keys, fd, read=None):
        self.path, self.name, self._keys, self.fd = path, name, keys, fd
        self._read, self.closed = read, False

    def capabilities(self):
        return {EV_KEY: self._keys}

    def close(self):
        self.closed = True

    def read(self):
        return self._read()


def fake_evdev(devices):
    by_path = {d.path: d for d in devices}
    ecodes = types.SimpleNamespace(KEY_A=KEY_A, KEY_Z=KEY_Z, KEY_SPACE=KEY_SPACE, EV_KEY=EV_KEY)
    return types.SimpleNamespace(list_devices=lambda: list(by_path),
                                 InputDevice=lambda path: by_path[path], ecodes=ecodes)


ALPHABET = [KEY_A, KEY_Z, KEY_SPACE, KEY_LEFTMETA]


class TestFindKeyboards(unittest.TestCase):
    def test_skips_our_own_sink(self):
        real = FakeDevice("/dev/input/event3", "AT Translated Set 2 keyboard", ALPHABET, 3)
        sink = FakeDevice("/dev/input/event9", linux.SINK_NAME, ALPHABET, 9)
        mouse = FakeDevice("/dev/input/event5", "mouse", [272], 5)
        found = linux.find_keyboards(fake_evdev([real, sink, mouse]))
        self.assertEqual(found, [real])
        self.assertTrue(sink.closed and mouse.closed)


class TestUnplug(unittest.TestCase):
    def setUp(self):
        self.select = linux.select.select
        linux.select.select = lambda fds, *_: (list(fds), [], [])

    def tearDown(self):
        linux.select.select = self.select

    @staticmethod
    def gone():
        raise OSError(errno.ENODEV, "No such device")

    def test_last_keyboard_gone_exits(self):
        only = FakeDevice("p", "kbd", ALPHABET, 3, read=self.gone)
        stream = linux.events(fake_evdev([only]), [only], KEY_LEFTMETA, 0)
        with self.assertRaises(SystemExit):
            next(stream)

    def test_other_errors_still_raise(self):
        def broken():
            raise OSError(errno.EIO, "I/O error")
        only = FakeDevice("p", "kbd", ALPHABET, 3, read=broken)
        with self.assertRaises(OSError):
            next(linux.events(fake_evdev([only]), [only], KEY_LEFTMETA, 0))

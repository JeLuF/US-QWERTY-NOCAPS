"""Check the built DLLs: load each one in a CPU emulator, call its entry point, read the
tables the way Windows does, and type on the result.

    python -m pip install -r requirements.txt -r requirements-test.txt
    python build.py
    python -m unittest discover tests
"""
import struct, sys, unittest
import unicodedata as ud
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_ARM64, UC_ARCH_X86, UC_MODE_32, UC_MODE_64, UC_MODE_ARM
from unicorn import arm64_const as arm, x86_const as x86

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build

SHIFT, CTRL, ALT = 0x10, 0x11, 0x12
CAPS, RIGHT_ALT = 0xDF, 0xE1                           # VK_OEM_8 and VK_OEM_AX
ALTGR = (RIGHT_ALT,)
STACK, STOP = 0x70008000, 0x70000000


class Layout:
    def __init__(self, folder):
        pe = pefile.PE(ROOT / "build" / folder / "kbduscap.dll")
        self.base = 0x10000000 if folder == "wow64" else 0x200000000
        export = pe.DIRECTORY_ENTRY_EXPORT.symbols[0]
        assert (export.ordinal, export.name) == (1, b"KbdLayerDescriptor")
        data = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".data")
        self.low = self.base + data.VirtualAddress
        self.high = self.low + data.Misc_VirtualSize
        pe.relocate_image(self.base)
        image = pe.get_memory_mapped_image()
        self.image = image.ljust((len(image) + 0xFFFF) & ~0xFFFF, b"\0")
        self.parse(self.call(folder, self.base + export.address))

    def call(self, folder, entry):
        """Run KbdLayerDescriptor() and return the address of the main table."""
        cpu = Uc(*{"x64": (UC_ARCH_X86, UC_MODE_64), "wow64": (UC_ARCH_X86, UC_MODE_32),
                   "arm64": (UC_ARCH_ARM64, UC_MODE_ARM)}[folder])
        cpu.mem_map(self.base, len(self.image))
        cpu.mem_write(self.base, bytes(self.image))
        cpu.mem_map(STOP, 0x10000)
        cpu.mem_write(STACK, struct.pack("<Q", STOP))
        if folder == "arm64":
            cpu.reg_write(arm.UC_ARM64_REG_LR, STOP)
            cpu.reg_write(arm.UC_ARM64_REG_SP, STACK)
            cpu.emu_start(entry, STOP)
            return cpu.reg_read(arm.UC_ARM64_REG_X0)
        if folder == "x64":
            cpu.reg_write(x86.UC_X86_REG_RSP, STACK)
            cpu.emu_start(entry, STOP)
            return cpu.reg_read(x86.UC_X86_REG_RAX)
        cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
        cpu.emu_start(entry, STOP)
        return cpu.reg_read(x86.UC_X86_REG_EAX) | cpu.reg_read(x86.UC_X86_REG_EDX) << 32

    def read(self, address, fmt):
        size = struct.calcsize("<" + fmt)
        assert self.low <= address and address + size <= self.high, "Windows only reads the .data section"
        return struct.unpack("<" + fmt, self.image[address - self.base:address - self.base + size])

    def rows(self, address, fmt, step):
        """Yield table rows up to the all-zero one."""
        while any(row := self.read(address, fmt)):
            yield row
            address += step

    def parse(self, main):
        t = self.read(main, "QQQQQQQB7xQQIBB2xQII")
        self.extended = dict(self.rows(t[8], "BxH", 4))
        self.flags, self.modifiers = t[10], dict(self.rows(self.read(t[0], "Q")[0], "BB", 2))
        count = self.read(t[0] + 8, "H")[0] + 1
        self.columns = self.read(t[0] + 10, f"{count}B")
        self.chars, self.dead = {}, {}
        for address, columns, size in self.rows(t[1], "QBB", 16):
            assert size == 2 + 2 * columns
            for vk, _, *row in self.rows(address, f"BB{columns}H", size):
                if vk == 0xFF:
                    self.dead[previous] = row
                else:
                    self.chars.setdefault(vk, row)
                    previous = vk
        self.compose = {(accent, char): out for char, accent, out, _ in self.rows(t[2], "HHHH", 8)}
        self.scancodes = self.read(t[6], f"{t[7]}H")
        assert t[12] == 8
        self.ligatures = {(vk, column): struct.pack("<2H", *pair).decode("utf-16-le")
                          for vk, column, *pair in self.rows(t[13], "BxHHH", 8)}

    def press(self, vk, *held):
        """Return (text, is dead key) for one key press."""
        bits = 0
        for key in held:
            bits |= self.modifiers[key]
        column = self.columns[bits]
        char = 0xF000 if column == 15 else self.chars[vk][column]
        if char == 0xF000:
            return "", False
        if char == 0xF001:
            return chr(self.dead[vk][column]), True
        return (self.ligatures[vk, column] if char == 0xF002 else chr(char)), False

    def type(self, *presses):
        """Type a sequence of (vk, *held modifiers)."""
        text, pending = "", None
        for vk, *held in presses:
            out, dead = self.press(vk, *held)
            if out and pending:
                composed = self.compose.get((ord(pending), ord(out))) if len(out) == 1 else None
                text += chr(composed) if composed else pending + out
                pending = None
            elif dead:
                pending = out
            else:
                text += out
        return text


def letter(char):
    return (ord(char.upper()), SHIFT) if char.isupper() else (ord(char.upper()),)


class TestLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layouts = {name: Layout(name) for name in ("x64", "arm64", "wow64")}
        cls.k = cls.layouts["x64"]

    def test_all_builds_have_the_same_tables(self):
        for name in ("arm64", "wow64"):
            for field in ("flags", "modifiers", "columns", "chars", "dead", "compose", "scancodes", "ligatures", "extended"):
                self.assertEqual(getattr(self.layouts[name], field), getattr(self.k, field), (name, field))

    def test_caps_lock_is_a_modifier(self):
        self.assertEqual(self.k.scancodes[0x3A], CAPS)
        self.assertEqual(self.k.modifiers, {SHIFT: 1, CTRL: 2, ALT: 4, CAPS: 8, RIGHT_ALT: 16})

    def test_right_alt_is_not_ctrl_alt(self):
        self.assertEqual(self.k.extended[0x38] & 0xFF, RIGHT_ALT)
        self.assertEqual(self.k.flags & 0xFFFF, 0, "the AltGr flag makes Windows add Ctrl to right Alt")
        for vk in self.k.chars:
            self.assertEqual(self.k.press(vk, CTRL, ALT), ("", False))
            self.assertEqual(self.k.press(vk, CTRL, ALT, CAPS), ("", False))

    def test_every_mapping(self):
        keys, pad = build.load_layout()
        held = [(), (SHIFT,), (CTRL,), (CTRL, SHIFT), ALTGR, (*ALTGR, SHIFT), (CAPS,), (CAPS, SHIFT),
                (*ALTGR, CAPS), (*ALTGR, CAPS, SHIFT)]
        for vk, (_, columns) in {**keys, **pad}.items():
            for modifiers, want in zip(held, columns):
                dead = want in build.DEAD
                expected = (build.DEAD[want][0] if dead else want or "", dead)
                self.assertEqual(self.k.press(vk, *modifiers), expected, (hex(vk), modifiers))

    def test_plain_typing_is_us_qwerty(self):
        for base, shift in ("`~", "1!", "2@", "3#", "4$", "5%", "6^", "7&", "8*", "9(", "0)", "-_", "=+",
                            "[{", "]}", "\\|", ";:", "'\"", ",<", ".>", "/?", "aA", "zZ"):
            vk = build.PUNCTUATION.get(base) or ord(base.upper())
            self.assertEqual(self.k.type((vk,), (vk, SHIFT)), base + shift)

    def test_accents(self):
        dead = {"\u0301": (0xDE, *ALTGR), "\u0308": (0xDE, *ALTGR, SHIFT), "\u0300": (0xC0, *ALTGR),
                "\u030c": (ord("V"), *ALTGR), "\u030a": (ord("O"), *ALTGR)}
        for char in "áéíóúýčďěňřšťžůäëïöüÿàèìòùåẘẙ" "ÁÉÍÓÚÝČĎĚŇŘŠŤŽŮÄËÏÖÜŸÀÈÌÒÙÅ":
            base, mark = ud.normalize("NFD", char)
            self.assertEqual(self.k.type(dead[mark], letter(base)), char)
        self.assertEqual(self.k.type(dead["\u030a"], (0x20,)), "°")
        self.assertEqual(self.k.type((ord("X"),), dead["\u0301"], dead["\u0301"]), "x\u0301")

    def test_blackboard_bold(self):
        text = "".join(self.k.press(ord(c), *ALTGR, CAPS)[0] for c in "ABCNRZ019")
        self.assertEqual(text, "𝔸𝔹ℂℕℝℤ𝟘𝟙𝟡")


if __name__ == "__main__":
    unittest.main()

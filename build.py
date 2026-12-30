"""Build the keyboard layout DLLs, and optionally the MSI installers.

    python -m pip install -r requirements.txt
    python build.py             build/{x64,arm64,wow64}/kbduscap.dll
    python build.py --msi       also dist/*.msi (needs wixl and msibuild, Linux only)

The DLLs can be built on Windows, Linux or macOS. Needs Python 3.11 or later.
"""
import argparse, shutil, tomllib
import subprocess, sys, uuid
import unicodedata as ud
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC, OUT, DIST = ROOT / "src", ROOT / "build", ROOT / "dist"
VERSION = (ROOT / "VERSION").read_text().strip()
NONE = None
# DLL columns:  base, Shift, Ctrl, Shift+Ctrl, AltGr, Shift+AltGr, Caps, Shift+Caps,
#               Caps+AltGr, Shift+Caps+AltGr
# Dead keys: name -> (character shown on its own, combining mark)
DEAD = {"dead:acute": ("\u00b4", "\u0301"), "dead:caron": ("\u02c7", "\u030c"), "dead:ring": ("\u00b0", "\u030a"),
        "dead:diaeresis": ("\u00a8", "\u0308"), "dead:grave": ("`", "\u0300")}
PUNCTUATION = {";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
               "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE}


def blackboard(c):
    """Blackboard bold capital or digit, e.g. R -> U+211D and A -> U+1D538."""
    special = dict(zip("CHNPQRZ", "\u2102\u210d\u2115\u2119\u211a\u211d\u2124"))
    if c in special:
        return special[c]
    return chr(0x1D7D8 + int(c)) if c.isdigit() else chr(0x1D538 + ord(c) - 65)


def units(text):
    """UTF-16 code units of a string."""
    raw = text.encode("utf-16-le")
    return [raw[i] | raw[i + 1] << 8 for i in range(0, len(raw), 2)]


def compositions(keys):
    """Return {(dead character, next character): result} for every dead key."""
    typed = {c for _, cols in keys.values() for c in cols if c and c not in DEAD and len(units(c)) == 1 and ord(c) > 32}
    # What a letter key types while AltGr (or Caps) is still held after the dead key -> its plain letter
    held = {}
    for vk, (_, cols) in keys.items():
        for plain, other in ((cols[0], cols[4]), (cols[1], cols[5]), (cols[0], cols[6]), (cols[1], cols[7])):
            if 65 <= vk <= 90 and other and other != plain and (other in DEAD or len(units(other)) == 1):
                held.setdefault(DEAD[other][0] if other in DEAD else other, plain)
    result = {}
    for name, (dead, mark) in DEAD.items():
        def compose(c):
            out = ud.normalize("NFC", c + mark)
            return out if len(units(out)) == 1 else None
        for c in typed:
            if out := compose(c):
                result[dead, c] = out
        for c, plain in held.items():
            if (dead, c) not in result and (out := compose(plain)):
                result[dead, c] = out
        result[dead, " "] = dead
        result[dead, dead] = mark                   # dead key twice: combining mark
    return result


def us_base():
    """Standard US keys as {vk: (attribute, [10 columns])}, plus the number pad."""
    keys = {}

    def add(vk, base, shift, ctrl=NONE, shctrl=NONE, caps=0):
        # Keys without a mapping of their own still type normally while Caps is held.
        keys[vk] = (caps, [base, shift, ctrl, shctrl, NONE, NONE, base, shift, NONE, NONE])
        if 48 <= vk <= 57 or 65 <= vk <= 90:
            keys[vk][1][8:] = [blackboard(chr(vk))] * 2

    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        add(ord(c), c.lower(), c, caps=1)
    for c, s in zip("1234567890", "!@#$%^&*()"):
        add(ord(c), c, s, *{"2": (NONE, "\0"), "6": (NONE, "\x1e")}.get(c, ()))
    for vk, *cols in [
        (0xC0, "`", "~"), (0xBD, "-", "_", NONE, "\x1f"), (0xBB, "=", "+"),
        (0xDB, "[", "{", "\x1b"), (0xDD, "]", "}", "\x1d"), (0xDC, "\\", "|", "\x1c"),
        (0xE2, "\\", "|", "\x1c"), (0xBA, ";", ":"), (0xDE, "'", '"'),
        (0xBC, ",", "<"), (0xBE, ".", ">"), (0xBF, "/", "?"),
        (0x08, "\b", "\b", "\x7f"), (0x09, "\t", "\t"), (0x0D, "\r", "\r", "\n"),
        (0x1B, "\x1b", "\x1b", "\x1b"), (0x20, " ", " ", " "), (0x03, "\3", "\3", "\3"),
        (0x6A, "*", "*"), (0x6B, "+", "+"), (0x6D, "-", "-"), (0x6E, ".", "."), (0x6F, "/", "/"),
    ]:
        add(vk, *cols)
    pad = {0x60 + n: (0, [str(n), NONE, NONE, NONE, NONE, NONE, str(n), NONE, NONE, NONE]) for n in range(10)}
    return keys, pad


def load_layout():
    """US QWERTY plus the mappings from layout.toml: ({vk: (attribute, columns)}, number pad)."""
    keys, pad = us_base()
    for key, entries in tomllib.loads((ROOT / "layout.toml").read_text(encoding="utf-8"))["keys"].items():
        vk = PUNCTUATION.get(key) or (ord(key) if len(key) == 1 and key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" else None)
        if vk is None or len(entries) != 4:
            sys.exit(f"layout.toml: key {key!r} is unknown or does not have four entries")
        for entry in entries:
            if entry not in DEAD and len(units(entry)) > 2:
                sys.exit(f"layout.toml: {entry!r} on key {key!r} is not a dead key and is longer than two UTF-16 units")
        caps, shift_caps, altgr, shift_altgr = (entry or NONE for entry in entries)
        keys[vk][1][4:8] = altgr, shift_altgr, caps, shift_caps
    return keys, pad


def write_header():
    keys, pad = load_layout()
    ligatures = []

    def cell(vk, column, c):
        if c is NONE:
            return "NONE  "
        if c in DEAD:
            return "DEAD  "
        if len(units(c)) == 2:
            ligatures.append((vk, column, units(c)))
            return "LGTR  "
        return f"0x{ord(c):04X}"

    def table(name, rows):
        out = [f"static VK_TO_WCHARS10 {name}[] = {{",
               "/*    key  attr      base   Shift  Ctrl   S+Ctrl AltGr  S+AltGr Caps  S+Caps C+AltGr S+C+AltGr */"]
        for vk, (attr, cols) in rows.items():
            cells = ", ".join(cell(vk, i, c) for i, c in enumerate(cols))
            shown = " ".join(c for c in cols if c is not NONE and c.isprintable() and c not in "\\ */")
            out.append(f"    {{ 0x{vk:02X}, {'CAPLOK' if attr else '0     '}, {{ {cells} }} }}, /* {shown} */")
            if any(c in DEAD for c in cols):
                cells = ", ".join(f"0x{ord(DEAD[c][0]):04X}" if c in DEAD else "NONE  " for c in cols)
                out.append(f"    {{ 0xFF, 0     , {{ {cells} }} }},")
        return out + ["    { 0, 0, { 0 } }", "};", ""]

    text = ["/* Generated by build.py from layout.toml - do not edit. */"]
    text += table("aVkToWch", keys) + table("aVkToWchPad", pad)
    text += ["/* { next character, dead key, result } */", "static DEADKEY aDeadKey[] = {"]
    for (dead, c), out in sorted(compositions(keys).items()):
        text.append(f"    {{ 0x{ord(c):04X}, 0x{ord(dead):04X}, 0x{ord(out):04X}, 0 }}, /* {ud.name(out)} */")
    text += ["    { 0, 0, 0, 0 }", "};", "", "/* { key, column, two UTF-16 units } */", "static LIGATURE2 aLigature[] = {"]
    text += [f"    {{ 0x{vk:02X}, {col}, {{ 0x{u[0]:04X}, 0x{u[1]:04X} }} }}," for vk, col, u in sorted(ligatures, key=lambda x: x[:2])]
    text += ["    { 0, 0, { 0, 0 } }", "};", "", "static NAME aKeyNamesDead[] = {"]
    text += [f'    {{ {{ (WCHAR *)L"\\x{ord(d):04x}" L"{ud.name(d)}" }} }},' for d, _ in DEAD.values()]
    text += ["    { { 0 } }", "};", ""]
    (OUT / "chars.h").write_text("\n".join(text), encoding="utf-8")


def zig(*args):
    subprocess.run([sys.executable, "-m", "ziglang", *map(str, args)], check=True, cwd=OUT)


def build_dlls():
    OUT.mkdir(exist_ok=True)
    write_header()
    rc = (SRC / "kbduscap.rc.in").read_text()
    (OUT / "kbduscap.rc").write_text(rc.replace("@COMMAS@", VERSION.replace(".", ",")).replace("@VERSION@", VERSION))
    zig("rc", "/:no-preprocess", "kbduscap.rc", "kbduscap.res")
    for folder, target, machine, flags, link in [
        ("x64", "x86_64-windows-gnu", "x64", [], []),
        ("arm64", "aarch64-windows-gnu", "arm64", [], []),
        ("wow64", "x86-windows-gnu", "x86", ["-DBUILD_WOW6432"], ["/safeseh:no"]),
    ]:
        (OUT / folder).mkdir(exist_ok=True)
        obj = OUT / f"{folder}.obj"
        zig("cc", "-target", target, "-c", "-O1", "-ffreestanding", "-nostdinc", "-fno-sanitize=all",
            "-fno-stack-protector", "-g0", "-Wall", "-Wno-braced-scalar-init", "-Wno-missing-braces",
            f"-I{OUT}", *flags, SRC / "kbduscap.c", "-o", obj)
        # Windows reads the tables from the .data section only, so everything goes there.
        zig("lld-link", "/nologo", "/dll", "/noentry", "/nodefaultlib", f"/machine:{machine}",
            "/subsystem:native", "/merge:.rdata=.data", "/merge:.bss=.data", "/Brepro",
            "/export:KbdLayerDescriptor,@1", *link, obj, "kbduscap.res",
            f"/out:{OUT / folder / 'kbduscap.dll'}")
        for junk in (OUT / folder).glob("*.lib"):
            junk.unlink()
        print(f"built build/{folder}/kbduscap.dll")


def build_msis():
    for tool in ("wixl", "msibuild"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found. On Ubuntu 24.04: sudo apt install wixl msitools")
    DIST.mkdir(exist_ok=True)
    for arch in ("x64", "arm64"):
        msi = DIST / f"US-QWERTY-Caps-Layer-{VERSION}-{arch}.msi"
        msi.unlink(missing_ok=True)
        subprocess.run(["wixl", "--arch", "x64", "--ext", "ui", "-D", f"Version={VERSION}", "-D", f"Target={arch}",
                        "-D", f"Build={OUT}", "-o", msi, ROOT / "installer" / "kbduscap.wxs",
                        ROOT / "installer" / "ui.wxs"], check=True)
        if arch == "arm64":
            # wixl cannot target ARM64. The package only differs in this summary field.
            subprocess.run(["msibuild", msi, "-s", "US QWERTY (Caps layer)", "kbduscap", "Arm64;1033",
                            f"{{{str(uuid.uuid4()).upper()}}}"], check=True)
        print(f"built dist/{msi.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the keyboard layout.")
    parser.add_argument("--msi", action="store_true", help="also build the MSI installers")
    options = parser.parse_args()
    build_dlls()
    if options.msi:
        build_msis()

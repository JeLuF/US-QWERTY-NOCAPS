"""Draw the PNGs in docs/ from layout.toml. Needs rsvg-convert and the DejaVu Sans font
(Ubuntu: sudo apt install librsvg2-bin fonts-dejavu)."""
import subprocess, sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build

U, GAP, PAD, TOP = 72, 6, 28, 84                      # key size, gap, margin, title height
INK, FAINT, KEY, EDGE, MOD, BACK = "#1f2430", "#9097a5", "#ffffff", "#c9ced8", "#dfe3ea", "#eef0f4"
SUPERSCRIPTS, SUBSCRIPTS, GHOST = "⁰¹²³⁴⁵⁶⁷⁸⁹", "₀₁₂₃₄₅₆₇₈₉", "#b9bfca"
BLUE, ORANGE, GREEN, PURPLE, DEADFILL = "#1d5fd1", "#b34700", "#137547", "#7a2e9e", "#fff0dc"
ROWS = [
    ["`", *"1234567890", "-", "=", ("Backspace", 2)],
    [("Tab", 1.5), *"QWERTYUIOP", "[", "]", ("\\", 1.5)],
    [("Caps", 1.75), *"ASDFGHJKL", ";", "'", ("Enter", 2.25)],
    [("Shift", 2.25), *"ZXCVBNM", ",", ".", "/", ("Shift", 2.75)],
    [("Ctrl", 1.25), ("Win", 1.25), ("Alt", 1.25), ("", 6.25), ("AltGr", 1.25), ("Win", 1.25), ("Menu", 1.25), ("Ctrl", 1.25)],
]
KEYS, _ = build.load_layout()
COMPOSED = build.compositions(KEYS)
# Columns in the DLL tables
PLAIN, SHIFT, ALTGR, SHIFT_ALTGR, CAPS, SHIFT_CAPS, CAPS_ALTGR = 0, 1, 4, 5, 6, 7, 8


def text(x, y, content, size, color, anchor="middle", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(content)}</text>')


def glyph(x, y, entry, size, color):
    """The character on a key. Dead keys show a large accent, raised numbers and indices an x for scale."""
    if entry in build.DEAD:
        accent = build.DEAD[entry][0].replace("\u00b0", "\u02da")
        return text(x, y + size * 0.5, accent, round(size * 1.6), color, weight="bold")
    if entry in SUPERSCRIPTS or entry in SUBSCRIPTS:
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="middle">'
                f'<tspan fill="{GHOST}">x</tspan><tspan fill="{color}">{entry}</tspan></text>')
    return text(x, y, entry, size, color)


def draw(name, title, subtitle, held, key_face, legend=(), space=None):
    width, height = 15 * U + 2 * PAD, 5 * U + TOP + PAD
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="DejaVu Sans">',
           f'<rect width="{width}" height="{height}" fill="{BACK}"/>',
           text(PAD + 3, 40, title, 24, INK, "start", "bold"), text(PAD + 3, 66, subtitle, 15, "#555c6b", "start")]
    x = width - PAD - 3
    for label, color in reversed(legend):
        out.append(text(x, 40, label, 15, color, "end", "bold"))
        x -= 10 * len(label) + 26
    for r, row in enumerate(ROWS):
        x, y = PAD, TOP + r * U
        for key in row:
            label, units = key if isinstance(key, tuple) else (key, 1)
            w, h = units * U - GAP, U - GAP
            vk = build.PUNCTUATION.get(label) or (ord(label) if len(label) == 1 else None)
            columns = KEYS[vk][1] if vk else None
            fill, face = key_face(columns, x + GAP / 2, y + GAP / 2, w, h) if vk else (MOD, "")
            if label in held:
                fill, face = INK, text(x + GAP / 2 + w / 2, y + U / 2 + 5, label, 15, "#ffffff", weight="bold")
            elif units > 6 and space:                                    # the space bar
                fill, face = KEY, glyph(x + w / 2, y + 45, space, 26, PURPLE)
            elif not vk and label:
                face = text(x + GAP / 2 + w / 2, y + U / 2 + 5, label, 14, "#555c6b")
            out.append(f'<rect x="{x + GAP / 2}" y="{y + GAP / 2}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{EDGE}"/>')
            out.append(face)
            x += units * U
    out.append("</svg>")
    (ROOT / "docs").mkdir(exist_ok=True)
    png = ROOT / "docs" / f"{name}.png"
    subprocess.run(["rsvg-convert", "--zoom", "2", "-o", png], input="\n".join(out).encode(), check=True)
    print(f"docs/{png.name}")


def overview_face(c, x, y, w, h):
    face = []
    if c[PLAIN].isalpha():
        face.append(text(x + 16, y + 28, c[SHIFT], 19, INK))
    else:
        face += [text(x + 16, y + 26, c[SHIFT], 18, INK), text(x + 16, y + 54, c[PLAIN], 18, INK)]
    if c[CAPS] != c[PLAIN]:
        face.append(glyph(x + w - 19, y + 55, c[CAPS], 19, BLUE))
    if c[ALTGR]:
        if c[ALTGR] in build.DEAD:
            face.append(f'<rect x="{x + w - 32}" y="{y + 6}" width="26" height="26" rx="5" fill="{DEADFILL}"/>')
        face.append(glyph(x + w - 19, y + 26, c[ALTGR], 19, ORANGE))
    return KEY, "".join(face)


def layer_face(main, shifted, color):
    def face(c, x, y, w, h):
        plain = c[SHIFT] if c[PLAIN].isalpha() else c[PLAIN]
        parts = [text(x + 12, y + 18, plain, 12, FAINT)]
        special = c[main] and c[main] != c[PLAIN]
        if special:
            parts.append(glyph(x + w / 2, y + 54, c[main], 26, color))
        if shifted and c[shifted] and c[shifted] != c[SHIFT]:
            parts.append(glyph(x + w - 17, y + 21, c[shifted], 16, color))
            special = True
        dead = c[main] in build.DEAD or (shifted and c[shifted] in build.DEAD)
        return (DEADFILL if dead else KEY if special else "#f6f7f9"), "".join(parts)
    return face


draw("overview", "US QWERTY (Caps layer)", "Hold Caps Lock or AltGr (right Alt) for the coloured characters. Shaded accents are dead keys.",
     ("Caps", "AltGr"), overview_face, [("AltGr", ORANGE), ("Caps", BLUE)])
draw("layer-caps", "Caps Lock held", "Top right of a key: with Shift. The other keys type as usual.",
     ("Caps",), layer_face(CAPS, SHIFT_CAPS, BLUE))
draw("layer-altgr", "AltGr held", "Top right of a key: with Shift. Shaded keys are dead keys: they add their accent to the next letter.",
     ("AltGr",), layer_face(ALTGR, SHIFT_ALTGR, ORANGE))
draw("layer-caps-altgr", "Caps Lock + AltGr held", "Blackboard bold capitals and digits.",
     ("Caps", "AltGr"), layer_face(CAPS_ALTGR, None, GREEN))


def dead_face(entry):
    """What each key types after the dead key: the plain letter large, the capital top right."""
    accent = build.DEAD[entry][0]

    def face(c, x, y, w, h):
        plain = c[SHIFT] if c[PLAIN].isalpha() else c[PLAIN]
        parts = [text(x + 12, y + 18, plain, 12, FAINT)]
        lower, upper = (chr_or_none(accent, c[i]) for i in (PLAIN, SHIFT))
        if lower:
            parts.append(glyph(x + w / 2, y + 54, lower, 26, PURPLE))
        if upper:
            parts.append(glyph(x + w - 17, y + 24, upper, 17, PURPLE))
        if entry in (c[ALTGR], c[SHIFT_ALTGR]):
            return DEADFILL, "".join(parts)
        return (KEY if lower or upper else "#f6f7f9"), "".join(parts)
    return face


def chr_or_none(accent, char):
    # Letters only: the grave key would otherwise show a bare combining mark.
    return COMPOSED.get((accent, char)) if char.isalpha() else None


for entry, keys in [("dead:acute", "AltGr+'"), ("dead:diaeresis", "AltGr+Shift+'"), ("dead:grave", "AltGr+`"),
                    ("dead:caron", "AltGr+V"), ("dead:ring", "AltGr+O")]:
    name = entry.removeprefix("dead:")
    draw(f"dead-{name}", f"After {keys} ({name})",
         "Top right of a key: with Shift. Space types the accent itself. The shaded key is the dead key.",
         (), dead_face(entry), space=entry)

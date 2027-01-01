# US QWERTY (Caps layer)

A Windows keyboard layout: standard US QWERTY, with Caps Lock turned into an extra modifier for umlauts, superscripts, symbols and blackboard bold letters. AltGr adds dead keys for accents.

It is a native layout DLL, so nothing runs in the background.

![Overview of the layout](docs/overview.png)

## Install

1. Download the MSI from the releases page: `x64` for most PCs, `arm64` for Windows on ARM.
2. Run it. The installer is not signed, so Windows may show a warning.
3. Restart Windows.
4. Open Settings > Time & language > Language & region > English (United States) > … > Language options > Add a keyboard, and choose **US QWERTY (Caps layer)**.
5. Switch layouts with Win+Space.

**Upgrading:** run the new MSI and restart. The layout stays in your keyboard list.

**Coming from version 1.3 or older** (installed with `install.cmd`): remove the layout in Settings, run the old `uninstall.cmd`, then install the MSI.

**Uninstalling:** remove the layout in Settings first, then uninstall it under Settings > Apps > Installed apps, and restart.

## Layout

### Caps Lock

![Characters with Caps Lock held](docs/layer-caps.png)

There is no normal Caps Lock function in this layout.

### AltGr (right Alt)

Unlike the usual AltGr, this one is not Ctrl+Alt, so it does not clash with the Ctrl+Alt shortcuts of other programs. Left Ctrl+Alt does not work as AltGr.

![Characters with AltGr held](docs/layer-altgr.png)

| Dead key | Accent | Examples |
|---|---|---|
| AltGr+' | acute | á é í ó ú ý |
| AltGr+Shift+' | diaeresis | ä ë ï ö ü ÿ |
| AltGr+\` | grave | à è ì ò ù |
| AltGr+V | caron | č ď ě ň ř š ť ž |
| AltGr+O | ring | å ů ẘ ẙ |

- Press the dead key, release AltGr, then type the letter.
- Dead key, then Space: the accent on its own (° for the ring).
- Letter, then the dead key twice: puts the accent on any letter, such as x́.

These maps show what each key types after a dead key:

![Characters after the acute dead key](docs/dead-acute.png)

![Characters after the diaeresis dead key](docs/dead-diaeresis.png)

![Characters after the grave dead key](docs/dead-grave.png)

![Characters after the caron dead key](docs/dead-caron.png)

![Characters after the ring dead key](docs/dead-ring.png)

### Caps Lock + AltGr

![Characters with Caps Lock and AltGr held](docs/layer-caps-altgr.png)

## Troubleshooting

- **Caps Lock does nothing:** another program or setting may be catching the key. Check PowerToys, AutoHotkey, EPKL and SharpKeys. A `Scancode Map` value in the registry under `HKLM\SYSTEM\CurrentControlSet\Control\Keyboard Layout` applies even when no program is running.
- **AltGr or Caps characters do not work in a remote desktop or virtual machine:** both keys are special modifiers that some of these programs do not pass on. Try installing the layout inside the remote system as well.

## Change the layout

Edit [`layout.toml`](layout.toml), then build. Every key not listed there is standard US QWERTY.

```
python -m pip install -r requirements.txt
python build.py
```

This needs Python 3.11 or later and works on Windows, Linux and macOS. The DLLs end up in `build/`. No Visual Studio or Windows SDK is needed.

To build the MSIs as well (Ubuntu 24.04, or WSL):

```
sudo apt install wixl msitools
python build.py --msi
```

To run the tests and redraw the images:

```
python -m pip install -r requirements-test.txt
python -m unittest discover tests
python tools/draw_layout.py
```

A dead key can only produce a single 16-bit character. That is why g̊ and most blackboard bold letters have keys of their own.

## Release

The [workflow](.github/workflows/build.yml) builds and tests every push, and keeps the MSIs as an artifact of the run. It also installs and uninstalls them on Windows.

To publish a release:

1. Set the new number in `VERSION`, for example `1.5.0`, then commit and push.
2. On GitHub, create a release with a matching new tag, for example `v1.5.0`, and publish it.

The workflow then builds and tests that version and attaches the MSIs to the release. This takes a few minutes. If a test fails, nothing is attached.

## Files

| Path | Contents |
|---|---|
| `layout.toml` | Character mappings |
| `build.py` | Builds the DLLs and MSIs |
| `src/` | Layout DLL source |
| `installer/` | MSI definition |
| `tests/` | DLL tests, and the install test for Windows |
| `tools/draw_layout.py` | Draws the images in `docs/` |

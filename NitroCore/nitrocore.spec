# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all

block_cipher = None

# tkinter is imported lazily (main.py _import_gui), so modulegraph
# treats a missing tkinter as non-fatal and the 1.1.6 build shipped
# with no Tcl/Tk at all when the build Python lacked it. Force the
# whole tkinter payload (package, _tkinter.pyd, Tcl/Tk DLLs and the
# Tcl/Tk script libraries) into the bundle explicitly.
tk_datas, tk_binaries, tk_hiddenimports = collect_all('tkinter')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=tk_binaries,
    datas=[
        ('assets/icon.ico', 'assets'),
    ] + tk_datas,
    hiddenimports=['psutil', 'win32service', 'win32serviceutil', 'pywintypes', 'tkinter'] + tk_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['pytest', 'black', 'flake8'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='NitroCoreOptimizer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # M-7: UPX packing disabled — UPX is a known AV-heuristic trigger and can
    # break PyInstaller onefile binaries. Slightly larger exe, far fewer
    # false positives.
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    # M-7: no code signature yet. Releases are verified via the published
    # SHA256SUMS.txt. Signing (even an OV cert) is a manual release step —
    # see SECURITY.md "Release signing". Until then, SmartScreen will warn
    # on first run; that is expected.
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',
    # asInvoker on purpose (v1.1.5 field fix): a requireAdministrator
    # manifest makes CreateProcess-based launchers (Technician's
    # Toolkit, schedulers) fail with WinError 740 before the program
    # runs. main.py raises the UAC prompt itself at startup instead —
    # the program still runs fully elevated, it just asks itself.
    uac_admin=False,
)

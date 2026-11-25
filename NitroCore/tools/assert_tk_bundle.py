"""Post-build bundle assertion: the Tcl/Tk payload must be in the build.

The 1.1.6 release shipped with no tkinter at all: the build Python
lacked Tcl/Tk, modulegraph treated the lazy GUI import in main.py as
non-fatal, and the --self-check release gate never imports the GUI,
so a bundle that dies at launch passed every proof. This assertion
runs after every PyInstaller build (and on the assembled portable
zip) and fails the build unless the frozen output carries:

  * _tkinter.pyd          (the extension module)
  * tcl86t.dll, tk86t.dll (the Tcl/Tk runtime libraries)
  * the Tcl script library data (_tcl_data / tcl8.6 entries)
  * the Tk script library data (_tk_data / tk8.6 entries)

Usage:
    python tools/assert_tk_bundle.py <path> [<path> ...]

Each path may be a one-folder build directory, a portable .zip, or
a one-file PyInstaller .exe (inspected via the CArchive reader).
Exit code 0 = every target carries the full Tcl/Tk payload.
"""

import os
import sys
import zipfile

REQUIRED_FILES = ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll")
TCL_DATA_HINTS = ("_tcl_data/", "_tcl_data\\", "tcl8.6/", "tcl8.6\\")
TK_DATA_HINTS = ("_tk_data/", "_tk_data\\", "tk8.6/", "tk8.6\\")


def _check_names(names, label):
    lowered = [n.replace("\\", "/").lower() for n in names]
    basenames = [os.path.basename(n) for n in lowered]
    missing = []
    for req in REQUIRED_FILES:
        if req not in basenames:
            missing.append(req)
    if not any(hint in n for n in lowered for hint in TCL_DATA_HINTS):
        missing.append("tcl data dir (_tcl_data/ or tcl8.6/)")
    if not any(hint in n for n in lowered for hint in TK_DATA_HINTS):
        missing.append("tk data dir (_tk_data/ or tk8.6/)")
    if missing:
        print(f"FAIL {label}: missing {', '.join(missing)}")
        return False
    found = [req for req in REQUIRED_FILES if req in basenames]
    print(f"PASS {label}: {', '.join(found)} + tcl/tk data dirs present")
    return True


def _names_from_dir(path):
    names = []
    for root, _dirs, files in os.walk(path):
        for name in files:
            names.append(os.path.relpath(os.path.join(root, name), path))
    return names


def _names_from_exe(path):
    from PyInstaller.archive.readers import CArchiveReader

    reader = CArchiveReader(path)
    toc = reader.toc
    if isinstance(toc, dict):
        return list(toc.keys())
    # PyInstaller 6: toc is a list of tuples whose last item is the name.
    return [entry[-1] if not isinstance(entry, str) else entry for entry in toc]


def check(path):
    if os.path.isdir(path):
        return _check_names(_names_from_dir(path), path)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            return _check_names(zf.namelist(), path)
    return _check_names(_names_from_exe(path), path)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    ok = True
    for path in argv[1:]:
        try:
            ok = check(path) and ok
        except Exception as exc:  # unreadable target = failed assertion
            print(f"FAIL {path}: could not inspect ({exc})")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

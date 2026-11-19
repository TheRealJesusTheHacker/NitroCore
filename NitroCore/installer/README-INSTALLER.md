# NitroCore installer (NSIS)

`nitrocore.nsi` builds **NitroCoreSetup.exe** — the proper Windows
installer for NitroCore (owner work order 2026-11-19: a real installer,
not just the source zip or the bare portable `.exe`).

What it does, following the house pattern set by the Ogre desktop
installers:

- Per-machine install to `%ProgramFiles%\NitroCore` (admin required).
- Payload is the PyInstaller **one-folder** build (the same layout the
  portable edition ships: `NitroCoreOptimizer.exe` + `_internal\`),
  plus the repo `LICENSE`.
- Start Menu entry under the **Sentinel Safeguard** group, a desktop
  shortcut, and an `Uninstall NitroCore.exe` uninstaller.
- Add/Remove Programs entry (`Uninstall\NitroCore`) with DisplayName,
  DisplayVersion, Publisher (Sentinel Safeguard LLC), DisplayIcon,
  UninstallString / QuietUninstallString, InstallLocation,
  NoModify / NoRepair.
- The installer `.exe` itself is version-stamped
  (FileVersion 1.1.6.0, ProductVersion 1.1.6, CompanyName
  Sentinel Safeguard LLC) and carries a fixed UpgradeUuid
  (`fda62be2-f51a-4a63-9b1b-ad1f2d30db9c`) for upgrade continuity.
- Silent install/uninstall supported (`/S`), as NSIS provides.

## Build

1. Build the one-folder edition (Windows, or the estate Wine route —
   see `.github/workflows/release.yml` for the canonical command):

   ```
   cd NitroCore
   pyinstaller --noconfirm --distpath dist-portable \
       --workpath build-portable nitrocore-portable.spec
   ```

2. Compile the installer (NSIS 3.x; on Linux the system `makensis`
   works — paths below are the layout relative to this folder):

   ```
   makensis -DPAYLOAD=<folder holding NitroCoreOptimizer.exe + _internal> \
            -DOUTFILE=<where NitroCoreSetup.exe should land> \
            nitrocore.nsi
   ```

   Without `-D` overrides, PAYLOAD defaults to
   `..\dist-portable\NitroCoreOptimizer` and OUTFILE to
   `..\dist\NitroCoreSetup.exe`.

Unsigned, like every current Sentinel release — verify against the
release `SHA256SUMS.txt` (see SECURITY.md, "Release signing").

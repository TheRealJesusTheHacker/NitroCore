; NitroCore 1.1.6 — NSIS installer (owner work order 2026-11-19: a proper
; .exe installer, not just the source zip / bare portable .exe).
; Wraps the PyInstaller one-folder build (nitrocore-portable.spec — the
; same layout the portable edition ships) with the house install
; semantics set by the Ogre desktop installers: per-machine install,
; Start Menu group "Sentinel Safeguard", desktop shortcut, vendor
; "Sentinel Safeguard LLC", Add/Remove Programs entry with a real
; uninstaller, version-stamped installer metadata.
;
; Build (Linux, system makensis — the estate Wine-route pattern):
;   1. Build the one-folder edition first (see .github/workflows/release.yml):
;        pyinstaller --noconfirm --distpath dist-portable \
;            --workpath build-portable nitrocore-portable.spec
;   2. Stage its contents as the payload and point PAYLOAD at it, then:
;        makensis -DPAYLOAD=<folder with NitroCoreOptimizer.exe + _internal> \
;                 -DOUTFILE=<path for NitroCoreSetup.exe> nitrocore.nsi
; PAYLOAD / OUTFILE default to the in-repo release layout below.
Unicode true
ManifestDPIAware true
RequestExecutionLevel admin
; Compressor: plain (non-solid) lzma. Deviation from the Ogre pattern
; (/SOLID lzma, 64 MB dict), made 2026-11-19 with the reason on record:
; solid-LZMA initialization under the estate Wine route did not reach
; first-file extraction in 25 minutes across two attempts (the stream
; init crawls under Wine on this cell), so the solid build could not
; be install-proven here at all. For this 18 MB payload the ratio cost
; is a few hundred KB; the shipped installer is the one whose install
; was exercised end-to-end (install -> self-check -> uninstall).
SetCompressor lzma

!define APPNAME "NitroCore"
!define APPVERSION "1.1.6"
!define VENDOR "Sentinel Safeguard LLC"
!define UPGRADE_UUID "fda62be2-f51a-4a63-9b1b-ad1f2d30db9c"
!ifndef PAYLOAD
  !define PAYLOAD "..\dist-portable\NitroCoreOptimizer"
!endif
!ifndef OUTFILE
  !define OUTFILE "..\dist\NitroCoreSetup.exe"
!endif
!define ICONFILE "..\assets\icon.ico"

Name "${APPNAME}"
OutFile "${OUTFILE}"
InstallDir "$PROGRAMFILES64\NitroCore"
InstallDirRegKey HKLM "Software\Sentinel Safeguard\NitroCore" "InstallDir"
Icon "${ICONFILE}"
UninstallIcon "${ICONFILE}"

VIProductVersion "1.1.6.0"
VIAddVersionKey "ProductName" "NitroCore"
VIAddVersionKey "CompanyName" "Sentinel Safeguard LLC"
VIAddVersionKey "FileDescription" "NitroCore - Windows system optimizer from Sentinel Safeguard LLC"
VIAddVersionKey "FileVersion" "1.1.6.0"
VIAddVersionKey "ProductVersion" "1.1.6"
VIAddVersionKey "LegalCopyright" "Sentinel Safeguard LLC"

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "NitroCore" SecMain
  SetOutPath "$INSTDIR"
  File /r "${PAYLOAD}\*.*"
  File "..\LICENSE"
  ; Install identity (upgrade continuity via the fixed UUID)
  WriteRegStr HKLM "Software\Sentinel Safeguard\NitroCore" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\Sentinel Safeguard\NitroCore" "Version" "${APPVERSION}"
  WriteRegStr HKLM "Software\Sentinel Safeguard\NitroCore" "UpgradeUuid" "${UPGRADE_UUID}"
  ; Start Menu group "Sentinel Safeguard"
  CreateDirectory "$SMPROGRAMS\Sentinel Safeguard"
  CreateShortcut "$SMPROGRAMS\Sentinel Safeguard\NitroCore.lnk" "$INSTDIR\NitroCoreOptimizer.exe" "" "$INSTDIR\NitroCoreOptimizer.exe" 0
  ; Desktop shortcut
  CreateShortcut "$DESKTOP\NitroCore.lnk" "$INSTDIR\NitroCoreOptimizer.exe" "" "$INSTDIR\NitroCoreOptimizer.exe" 0
  ; Uninstaller + Add/Remove Programs entry
  WriteUninstaller "$INSTDIR\Uninstall NitroCore.exe"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "DisplayName" "NitroCore"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "DisplayVersion" "${APPVERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "Publisher" "${VENDOR}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "DisplayIcon" "$INSTDIR\NitroCoreOptimizer.exe"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "UninstallString" '"$INSTDIR\Uninstall NitroCore.exe"'
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "QuietUninstallString" '"$INSTDIR\Uninstall NitroCore.exe" /S'
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "InstallLocation" "$INSTDIR"
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "NoModify" 1
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\Sentinel Safeguard\NitroCore.lnk"
  RMDir "$SMPROGRAMS\Sentinel Safeguard"
  Delete "$DESKTOP\NitroCore.lnk"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NitroCore"
  DeleteRegKey HKLM "Software\Sentinel Safeguard\NitroCore"
  RMDir /r "$INSTDIR"
SectionEnd

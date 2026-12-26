Unicode true
Name "CAP"
OutFile "CAP-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\CAP"
Page instfiles
ShowInstDetails show
Section
  SetOutPath "$INSTDIR\source"
  File /r "payload\*"
  DetailPrint "Installing the voice engine and microphone support…"
  nsExec::ExecToLog 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\source\packaging\setup.ps1" -InstallDir "$INSTDIR"'
  Pop $0
  StrCmp $0 0 ready
  MessageBox MB_ICONSTOP "CAP setup could not finish. Check your internet connection and the installation details."
  SetErrorLevel 1
  Abort
  ready:
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\CAP.lnk" "$INSTDIR\venv\Scripts\pythonw.exe" "-m cap"
  CreateDirectory "$SMPROGRAMS\CAP"
  CreateShortcut "$SMPROGRAMS\CAP\CAP.lnk" "$INSTDIR\venv\Scripts\pythonw.exe" "-m cap"
  CreateShortcut "$SMPROGRAMS\CAP\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  Exec '"$INSTDIR\venv\Scripts\pythonw.exe" -m cap'
SectionEnd
Section "Uninstall"
  Delete "$DESKTOP\CAP.lnk"
  Delete "$SMPROGRAMS\CAP\CAP.lnk"
  Delete "$SMPROGRAMS\CAP\Uninstall.lnk"
  RMDir "$SMPROGRAMS\CAP"
  RMDir /r "$INSTDIR\venv"
  RMDir /r "$INSTDIR\source"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd

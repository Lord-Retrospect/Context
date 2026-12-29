!macro NSIS_HOOK_PREINSTALL
  ; Keep the Context 1.1 install directory when the product display name changes.
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Context 1.1" "InstallLocation"
  StrCpy $0 $0 -1 1
  StrCmp $0 "" context_upgrade_install_dir_done
  IfFileExists "$0\Context.exe" 0 context_upgrade_install_dir_done
  StrCpy $INSTDIR $0
  SetOutPath $INSTDIR
context_upgrade_install_dir_done:
!macroend

!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\Context.lnk" "$INSTDIR\Context.exe"
  Delete "$DESKTOP\Context 1.1.1.lnk"
  Delete "$DESKTOP\Context 1.1.lnk"
  Delete "$SMPROGRAMS\Context 1.1\Context 1.1.1.lnk"
  Delete "$SMPROGRAMS\Context 1.1\Context 1.1.lnk"
  RMDir "$SMPROGRAMS\Context 1.1"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Context 1.1"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$DESKTOP\Context.lnk"
  Delete "$DESKTOP\Context 1.1.1.lnk"
  Delete "$DESKTOP\Context 1.1.lnk"
!macroend

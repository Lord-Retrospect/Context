!macro NSIS_HOOK_PREINSTALL
  ; Context 1.2 uses the version-independent current-user install directory.
  ; User data and WebView2 profile remain under the stable com.context.osint identifier.
!macroend

!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\\Context.lnk" "$INSTDIR\\Context.exe"
  Delete "$DESKTOP\\Context 1.1.1.lnk"
  Delete "$DESKTOP\\Context 1.1.lnk"
  Delete "$DESKTOP\\Context 1.2.lnk"
  Delete "$SMPROGRAMS\\Context 1.1\\Context 1.1.1.lnk"
  Delete "$SMPROGRAMS\\Context 1.1\\Context 1.1.lnk"
  RMDir "$SMPROGRAMS\\Context 1.1"
  DeleteRegKey HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Context 1.1.1"
  DeleteRegKey HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Context 1.1"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$DESKTOP\\Context.lnk"
  Delete "$DESKTOP\\Context 1.1.1.lnk"
  Delete "$DESKTOP\\Context 1.1.lnk"
  Delete "$DESKTOP\\Context 1.2.lnk"
!macroend

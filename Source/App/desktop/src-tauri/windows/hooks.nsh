!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\Context 1.1.lnk" "$INSTDIR\Context 1.1.exe"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$DESKTOP\Context 1.1.lnk"
!macroend

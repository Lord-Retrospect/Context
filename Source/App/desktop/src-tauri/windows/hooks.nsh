!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\Context 1.1.1.lnk" "$INSTDIR\Context.exe"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$DESKTOP\Context 1.1.1.lnk"
!macroend

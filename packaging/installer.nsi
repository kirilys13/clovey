Unicode True
RequestExecutionLevel user
SetCompressor /SOLID lzma

Name "cloveY"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\clovey"
Icon "${APP_ICON}"
UninstallIcon "${APP_ICON}"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "cloveY"
    SetOutPath "$INSTDIR"
    File /r "${APP_DIR}\*.*"
    WriteUninstaller "$INSTDIR\uninstall.exe"
    CreateShortcut "$SMPROGRAMS\cloveY.lnk" "$INSTDIR\clovey.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\clovey" "DisplayName" "cloveY"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\clovey" "DisplayIcon" "$INSTDIR\clovey.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\clovey" "UninstallString" '"$INSTDIR\uninstall.exe"'
SectionEnd

Section "Uninstall"
    Delete "$SMPROGRAMS\cloveY.lnk"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\clovey"
    Delete "$INSTDIR\clovey.exe"
    Delete "$INSTDIR\uninstall.exe"
    RMDir /r "$INSTDIR\_internal"
    RMDir "$INSTDIR"
SectionEnd

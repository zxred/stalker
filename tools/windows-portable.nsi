; Compile with NSIS 3 and an amd64-unicode target. This is a portable extractor only.
Target amd64-unicode
Unicode true
RequestExecutionLevel user
SetCompressor zlib
CRCCheck force
Name "Прометей 0.3.1"
!ifndef PACKAGE
  !define PACKAGE "..\Prometheus-0.3.1-win-x64.exe"
!endif
OutFile "${PACKAGE}"
InstallDir "$PROFILE\Games\Prometheus-0.3.1"
ShowInstDetails nevershow
!include "MUI2.nsh"

!define MUI_DIRECTORYPAGE_TEXT_TOP "Выберите пустую папку. Все файлы игры останутся в ней. Изменения в реестр не вносятся. Чтобы удалить игру, удалите эту папку."
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Прометей готов к запуску"
!define MUI_FINISHPAGE_TEXT "Игра находится в $INSTDIR. Для запуска откройте GameProject.exe. Управление описано в README.txt, условия использования — в TERMS.txt."
!define MUI_FINISHPAGE_RUN "$INSTDIR\GameProject.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Запустить игру"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "Russian"

Section
    IfFileExists "$INSTDIR\*.*" 0 empty
    MessageBox MB_ICONSTOP "Для распаковки выберите пустую папку." /SD IDOK
    SetErrorLevel 2
    Abort
    empty:
    SetOutPath "$INSTDIR"
    SetOverwrite off
    File /r "..\Windows-x64\*"
SectionEnd

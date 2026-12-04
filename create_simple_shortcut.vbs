' SIG Cadastral Burundi v1.1 - Simple Shortcut Creator (VBScript)
' No admin rights required - User level

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Paths
projectPath = "e:\Cours ENS EZE\GestionImmobiliere"
launchBat = projectPath & "\launch_simple.bat"
desktopPath = objShell.SpecialFolders("Desktop")
shortcutPath = desktopPath & "\SIG Cadastral Burundi.lnk"

' Create shortcut
Set objShortcut = objShell.CreateShortcut(shortcutPath)
objShortcut.TargetPath = launchBat
objShortcut.WorkingDirectory = projectPath
objShortcut.WindowStyle = 1
objShortcut.Description = "SIG Cadastral Burundi v1.1 - Gestion Fonciere et Cadastrale"
objShortcut.Save

' Message
MsgBox "Raccourci cree avec succes !" & vbCrLf & vbCrLf & _
        "Localisation : " & shortcutPath & vbCrLf & vbCrLf & _
        "Double-cliquez le raccourci pour demarrer l'application.", _
        vbInformation, "SIG Cadastral Burundi v1.1"

'-----------------------------------------------------------------
' SIG Cadastral Burundi v1.1 - Lanceur VBScript
' Pas de droits admin, pas de PowerShell
'-----------------------------------------------------------------

Dim pythonExe, projectDir, appPy
Dim shell, fso, http
Dim i, url, ready

pythonExe  = "C:\Users\SERVICE INFORMATIQUE\AppData\Local\Programs\Python\Python314\python.exe"
projectDir = "e:\Cours ENS EZE\GestionImmobiliere"
appPy      = projectDir & "\app.py"
url        = "http://127.0.0.1:5000"

Set shell = CreateObject("WScript.Shell")
Set fso   = CreateObject("Scripting.FileSystemObject")

' --- Verifier que Python existe ---
If Not fso.FileExists(pythonExe) Then
    MsgBox "Python introuvable :" & vbCrLf & pythonExe & vbCrLf & vbCrLf & _
           "Installez Python 3.9+ depuis https://www.python.org/", _
           vbCritical, "SIG Cadastral Burundi"
    WScript.Quit 1
End If

' --- Verifier que app.py existe ---
If Not fso.FileExists(appPy) Then
    MsgBox "app.py introuvable :" & vbCrLf & appPy, _
           vbCritical, "SIG Cadastral Burundi"
    WScript.Quit 1
End If

' --- Lancer Flask dans une nouvelle fenetre CMD visible ---
' WindowStyle 1 = fenetre normale visible
shell.Run "cmd.exe /c cd /d """ & projectDir & """ && """ & pythonExe & """ app.py", 1, False

' --- Attendre que le port 5000 reponde (max 40 secondes) ---
Set http = CreateObject("WinHttp.WinHttpRequest.5.1")
http.Option(4) = 0  ' pas de redirection auto
ready = False

For i = 1 To 40
    WScript.Sleep 1000  ' attendre 1 seconde

    On Error Resume Next
    http.Open "GET", url, False
    http.SetTimeouts 1000, 1000, 1000, 1000
    http.Send
    If Err.Number = 0 Then
        ready = True
        On Error GoTo 0
        Exit For
    End If
    On Error GoTo 0
Next

' --- Ouvrir le navigateur quand Flask est pret ---
If ready Then
    shell.Run url, 1, False
Else
    MsgBox "Le serveur n'a pas repondu en 40 secondes." & vbCrLf & vbCrLf & _
           "Verifiez la fenetre noire (CMD) pour les erreurs.", _
           vbExclamation, "SIG Cadastral Burundi"
End If

Set shell = Nothing
Set fso   = Nothing
Set http  = Nothing

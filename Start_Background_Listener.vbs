Set WshShell = CreateObject("WScript.Shell")
scriptDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

' This command runs the Python script in the background completely invisibly
WshShell.Run "cmd /c python """ & scriptDir & "\jarvis.py""", 0, False

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Detecta automaticamente a pasta do projeto (onde este arquivo .vbs está)
ProjectDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Inicia o servidor em background (janela oculta)
WshShell.Run "cmd /c cd /d """ & ProjectDir & """ && .venv\Scripts\python.exe -m uvicorn backend_app:app --host 127.0.0.1 --port 8080", 0, False

' Aguarda o servidor subir
WScript.Sleep 3000

' Abre o navegador
WshShell.Run "http://localhost:8080/app/"

@echo off
chcp 65001 >nul
title PrevEstoque
cd /d "%~dp0prevestoque-backend"

where py >nul 2>nul
if errorlevel 1 (
    echo Python nao encontrado. Instale o Python 3.10 ou mais novo em https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Criando o ambiente virtual...
    py -m venv .venv || goto erro
    echo Instalando as dependencias...
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto erro
)

set "PYTHONPATH=%~dp0prevestoque-ia"

".venv\Scripts\python.exe" app.py %*
pause
exit /b 0

:erro
echo Ocorreu um erro na instalacao.
pause
exit /b 1

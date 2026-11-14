@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 iniciar.py
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    python iniciar.py
  ) else (
    echo Python nao encontrado. Instale o Python 3.12 em https://www.python.org/downloads/
    echo IMPORTANTE: marque a opcao "Add Python to PATH" durante a instalacao.
  )
)
echo.
pause

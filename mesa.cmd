@echo off
rem mesa <comando>: o "python -m mesa" de qualquer pasta (docs/MESA_PAGINA.md)
setlocal
set "MESA_PYTHON=python"
python -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1
if errorlevel 1 (
    set "MESA_PYTHON="
    for /d %%P in ("%LocalAppData%\Programs\Python\Python3*") do (
        if exist "%%~fP\python.exe" (
            "%%~fP\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1
            if not errorlevel 1 set "MESA_PYTHON=%%~fP\python.exe"
        )
    )
)
if not defined MESA_PYTHON (
    echo A Mesa precisa de Python 3.12 ou mais novo.
    exit /b 1
)
pushd "%~dp0worldgen"
"%MESA_PYTHON%" -m mesa %*
set "RC=%errorlevel%"
popd
exit /b %RC%

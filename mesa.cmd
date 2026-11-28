@echo off
rem mesa <comando>: o "python -m mesa" de qualquer pasta (docs/MESA_PAGINA.md)
setlocal
pushd "%~dp0worldgen"
python -m mesa %*
set "RC=%errorlevel%"
popd
exit /b %RC%

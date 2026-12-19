@echo off
rem Atalho do laboratorio de combate: "lab" em qualquer terminal (tools no PATH do usuario). Ver tools\lab.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0lab.ps1" %*

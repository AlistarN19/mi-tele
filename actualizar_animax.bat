@echo off
cd /d "%~dp0"
echo Actualizando canales Animax...
python animax.py --merge mi_lista.m3u
if errorlevel 1 (
  echo.
  echo No se pudo actualizar. Revisa tu conexion a internet.
) else (
  echo.
  echo Listo: mi_lista.m3u actualizada.
)
pause

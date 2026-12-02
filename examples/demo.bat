@echo off
rem Примеры конфигураций: текст и полученный XML.
cd /d "%~dp0.."
for %%F in (examples\*.conf) do (
  echo ===== %%F
  type %%F
  echo.
  python -m src.main -o output\%%~nF.xml < %%F
  type output\%%~nF.xml
)

@echo off
rem По одному примеру на каждую ошибку.
cd /d "%~dp0.."
for %%F in (examples\errors\*.conf) do (
  echo ===== %%F
  python -m src.main -o output\error.xml < %%F
)

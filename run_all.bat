@echo off
setlocal EnableExtensions
rem ============================================================================================
rem  PulseBridge: from the raw files to Bronze, Silver, Gold and the reports, one command.
rem    run_all.bat          rebuild everything (the audit history is kept)
rem    run_all.bat fresh    drop the database first, rebuild from empty, and save one backup per layer
rem  Stops on the first error. Raw output of every step: outputs\
rem ============================================================================================
cd /d "%~dp0"
set "MODE=%~1"
set "SERVER=localhost\SQLEXPRESS"
set "DB=pulsebridge"
set "LANDING=C:\PulseBridgeData\csv"
set "BACKUP=C:\PulseBridgeData\backup\pulsebridge"
set "OUT=%~dp0outputs"
set "PY=%USERPROFILE%\anaconda3\python.exe"
if not exist "%PY%" set "PY=python"
set "SQLCMD=C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\170\Tools\Binn\SQLCMD.EXE"
if not exist "%SQLCMD%" set "SQLCMD=sqlcmd"
if not exist "%OUT%" mkdir "%OUT%"
if not exist "%BACKUP%" mkdir "%BACKUP%"
set "T0=%TIME%"
echo PulseBridge  server=%SERVER%  database=%DB%  mode=%MODE%

echo [1/8] Extract: raw files to small CSV files (only the columns we use)
set "LAST=%OUT%\01_extract.txt"
"%PY%" -X utf8 1_extract\extract.py --landing "%LANDING%" > "%LAST%" 2>&1 || goto :fail

if /i "%MODE%"=="fresh" (
  echo [fresh] Dropping database %DB%
  "%SQLCMD%" -S %SERVER% -E -b -Q "IF DB_ID('%DB%') IS NOT NULL BEGIN ALTER DATABASE %DB% SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE %DB%; END" > "%OUT%\00_drop.txt" 2>&1 || goto :fail
)

echo [2/8] Setup: database, schemas, audit, sources, files, rules
set "LAST=%OUT%\02_setup.txt"
call :sql master 2_sql\00_setup.sql "%LAST%" || goto :fail

echo [3/8] Bronze: 21 tables, load twice (same counts), publisher check
set "LAST=%OUT%\03_bronze.txt"
call :sql %DB% "2_sql\10_bronze.sql,2_sql\40_dictionary.sql" "%LAST%" || goto :fail
set "LAST=%OUT%\04_bronze_load.txt"
call :query "EXEC bronze.load_bronze @landing = N'%LANDING%'; EXEC bronze.load_bronze @landing = N'%LANDING%'; EXEC bronze.check_publisher;" "%LAST%" || goto :fail
call :backup Bronze "%OUT%\20_backup_bronze.txt" || goto :fail

echo [4/8] Silver: 6 clean tables in one transaction, quality gates, reconciliation
set "LAST=%OUT%\05_silver.txt"
call :sql %DB% 2_sql\20_silver.sql "%LAST%" || goto :fail
set "LAST=%OUT%\06_silver_load.txt"
call :query "EXEC silver.load_silver; EXEC audit.run_silver_gates; SELECT * FROM audit.vw_reconciliation ORDER BY ord;" "%LAST%" || goto :fail

echo [5/8] Rollback demo, then the final Silver load and its gates
set "LAST=%OUT%\07_rollback_demo.txt"
call :sql %DB% 2_sql\25_failure_demo.sql "%LAST%" || goto :fail
set "LAST=%OUT%\08_silver_final.txt"
call :query "EXEC silver.load_silver; EXEC audit.run_silver_gates; SELECT * FROM audit.vw_reconciliation ORDER BY ord;" "%LAST%" || goto :fail
call :backup Silver "%OUT%\21_backup_silver.txt" || goto :fail

echo [6/8] Gold: star schema, summary per person, quality gates, column meanings
set "LAST=%OUT%\09_gold.txt"
call :sql %DB% "2_sql\30_gold.sql" "%LAST%" || goto :fail
set "LAST=%OUT%\10_gold_load.txt"
call :query "EXEC gold.load_gold; EXEC gold.load_gold; EXEC audit.run_gold_gates;" "%LAST%" || goto :fail
set "LAST=%OUT%\11_dictionary.txt"
call :sql %DB% 2_sql\40_dictionary.sql "%LAST%" || goto :fail
call :backup Gold "%OUT%\22_backup_gold.txt" || goto :fail

echo [7/8] Reports (English and Arabic): Bronze, Silver, Gold, lineage, data journey; Gold data dictionary
set "LAST=%OUT%\12_reports.txt"
"%PY%" -X utf8 3_reports\reports.py --server "%SERVER%" > "%LAST%" 2>&1 || goto :fail
type "%LAST%"
"%PY%" -X utf8 -W ignore 4_deliver\gold_dictionary.py >> "%LAST%" 2>&1 || goto :fail

echo [8/8] Machine learning: feature view, EDA and models notebooks (results saved in the ml schema)
set "LAST=%OUT%\13_ml.txt"
call :sql %DB% "2_sql\50_ml.sql,2_sql\40_dictionary.sql" "%LAST%" || goto :fail
set "LAST=%OUT%\14_notebooks.txt"
"%PY%" -X utf8 7_ml\build_notebooks.py > "%LAST%" 2>&1 || goto :fail
type "%LAST%" | findstr /b /c:"ran and wrote"
set "LAST=%OUT%\15_eda_report.txt"
"%PY%" -X utf8 3_reports\eda_report.py > "%LAST%" 2>&1 || goto :fail
type "%LAST%" | findstr /b /c:"wrote"

echo.
echo DONE (started %T0%, finished %TIME%)
exit /b 0

:sql
"%SQLCMD%" -S %SERVER% -d %1 -E -b -I -f 65001 -W -s "|" -i %~2 -o %3
exit /b %ERRORLEVEL%

:query
"%SQLCMD%" -S %SERVER% -d %DB% -E -b -I -f 65001 -W -s "|" -Q %1 -o %2
exit /b %ERRORLEVEL%

:backup
if /i not "%MODE%"=="fresh" exit /b 0
echo        backup: %BACKUP%\PulseBridge_%~1.bak
"%SQLCMD%" -S %SERVER% -d master -E -b -I -f 65001 -W -s "|" -v layer="%~1" backup_dir="%BACKUP%" -i 2_sql\90_backup_layer.sql -o %2
exit /b %ERRORLEVEL%

:fail
echo.
echo FAILED. Last output: %LAST%
if exist "%LAST%" powershell -NoProfile -Command "Get-Content -Tail 25 '%LAST%'"
exit /b 1

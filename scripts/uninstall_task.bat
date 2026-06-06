@echo off
REM 高考选校助手 — 删除定时任务
REM 请以管理员身份运行

schtasks /DELETE /TN "GaokaoHelperDaily" /F 2>nul
schtasks /DELETE /TN "GaokaoHelperWeekly" /F 2>nul

echo 定时任务已删除(GaokaoHelperDaily / GaokaoHelperWeekly)
pause

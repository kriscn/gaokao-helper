' 高考选校助手 — 定时任务安装脚本
' 由 auto_crawl.py --setup-task 自动生成
' 注册爬虫: 6 个
'   [daily] 新闻联播
'   [daily] 新闻AI分析
'   [daily] 录取数据
'   [on_demand] 政府工作报告(摘要)
'   [weekly] 政府工作报告全文
'   [weekly] 大学数据

Set S = CreateObject("Schedule.Service")
S.Connect
Dim T_GaokaoHelperDaily, C_GaokaoHelperDaily, R_GaokaoHelperDaily
Set T_GaokaoHelperDaily = S.NewTask(0)
T_GaokaoHelperDaily.RegistrationInfo.Description = "高考选校助手每日爬虫"
Set C_GaokaoHelperDaily = T_GaokaoHelperDaily.Settings
C_GaokaoHelperDaily.Enabled = True
C_GaokaoHelperDaily.StartWhenAvailable = True
C_GaokaoHelperDaily.Hidden = False
C_GaokaoHelperDaily.RunOnlyIfNetworkAvailable = True
C_GaokaoHelperDaily.ExecutionTimeLimit = "PT2H"

Set R_GaokaoHelperDaily = T_GaokaoHelperDaily.Triggers
Dim W_GaokaoHelperDaily
Set W_GaokaoHelperDaily = R_GaokaoHelperDaily.Create(2)
W_GaokaoHelperDaily.StartBoundary = "2026-05-28T20:30:00"
W_GaokaoHelperDaily.Enabled = True

Dim A_GaokaoHelperDaily, X_GaokaoHelperDaily
Set A_GaokaoHelperDaily = T_GaokaoHelperDaily.Actions
Set X_GaokaoHelperDaily = A_GaokaoHelperDaily.Create(0)
X_GaokaoHelperDaily.Path = "F:\TraeProject\gaokao-helper\.venv\Scripts\python.exe"
X_GaokaoHelperDaily.Arguments = '"F:\TraeProject\gaokao-helper\scripts\auto_crawl.py" '

Call S.RootFolder.RegisterTaskDefinition("GaokaoHelperDaily", T_GaokaoHelperDaily, 6, , , 3)
WScript.Echo "OK: GaokaoHelperDaily 每天 20:30"
Dim T_GaokaoHelperWeekly, C_GaokaoHelperWeekly, R_GaokaoHelperWeekly
Set T_GaokaoHelperWeekly = S.NewTask(0)
T_GaokaoHelperWeekly.RegistrationInfo.Description = "高考选校助手每周全量爬虫"
Set C_GaokaoHelperWeekly = T_GaokaoHelperWeekly.Settings
C_GaokaoHelperWeekly.Enabled = True
C_GaokaoHelperWeekly.StartWhenAvailable = True
C_GaokaoHelperWeekly.Hidden = False
C_GaokaoHelperWeekly.RunOnlyIfNetworkAvailable = True
C_GaokaoHelperWeekly.ExecutionTimeLimit = "PT2H"

Set R_GaokaoHelperWeekly = T_GaokaoHelperWeekly.Triggers
Dim W_GaokaoHelperWeekly
Set W_GaokaoHelperWeekly = R_GaokaoHelperWeekly.Create(7)
W_GaokaoHelperWeekly.StartBoundary = "2026-05-28T02:00:00"
W_GaokaoHelperWeekly.DaysOfWeek = 64
W_GaokaoHelperWeekly.Enabled = True

Dim A_GaokaoHelperWeekly, X_GaokaoHelperWeekly
Set A_GaokaoHelperWeekly = T_GaokaoHelperWeekly.Actions
Set X_GaokaoHelperWeekly = A_GaokaoHelperWeekly.Create(0)
X_GaokaoHelperWeekly.Path = "F:\TraeProject\gaokao-helper\.venv\Scripts\python.exe"
X_GaokaoHelperWeekly.Arguments = '"F:\TraeProject\gaokao-helper\scripts\auto_crawl.py" --full'

Call S.RootFolder.RegisterTaskDefinition("GaokaoHelperWeekly", T_GaokaoHelperWeekly, 6, , , 3)
WScript.Echo "OK: GaokaoHelperWeekly 每周日 2:00"
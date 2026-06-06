
Set S = CreateObject("Schedule.Service")
S.Connect
Dim T, C, R
Set T = S.NewTask(0)
T.RegistrationInfo.Description = "高考选校助手自动爬虫 - 每周增量抓取"
Set C = T.Settings
C.Enabled = True
C.StartWhenAvailable = True
C.Hidden = False
C.RunOnlyIfNetworkAvailable = True
C.ExecutionTimeLimit = "PT2H"

' 触发器：每周日 2:00
Set R = T.Triggers
Dim W
Set W = R.Create(7)  ' TASK_TRIGGER_WEEKLY
W.StartBoundary = "2026-05-27T02:00:00"
W.DaysOfWeek = 64    ' 64 = Sunday
W.Enabled = True

' 操作
Dim A, X
Set A = T.Actions
Set X = A.Create(0)  ' TASK_ACTION_EXEC
X.Path = "F:\TraeProject\gaokao-helper\.venv\Scripts\python.exe"
X.Arguments = '"F:\TraeProject\gaokao-helper\scripts\auto_crawl.py" --batch 5'

' 注册
Call S.RootFolder.RegisterTaskDefinition("GaokaoHelperAutoCrawl", T, 6, , , 3)
WScript.Echo "OK: 任务 GaokaoHelperAutoCrawl 已创建"

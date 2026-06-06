# 高考选校助手 - Gaokao Career Navigator

## 项目定位
**从高考起点出发的 4-10 年职业生涯规划平台。** 不只是帮人选学校，更是帮人选未来10年的人生路径。

目标用户：提前1-3年准备高考志愿的家庭。用户孩子将于2029年高考。
核心逻辑：路径决定专业，专业决定学校。先想清楚就业/考研/考公哪条路，再倒推选什么专业。

## 当前状态 (2026-06-04)
- 工程框架：Python + SQLite + Streamlit，运行在 http://localhost:8501
- 配色：莫兰迪暖米色调（#f2efe8 背景，#faf8f3 卡片，#ded9d0 边框）
- app.py 约 5440+ 行
- 大学数据：144所双一流入库，133所有学院/专业数据
- 学科评估：530条（第四轮完整版 + 第五轮部分）
- 天津录取位次：83条（44所，2024-2025年，大学投档线级别，非专业级） — **核心缺口**
- 保研率：52所（2024届）
- 大学标签：78条（选调生34所、国家电网校招19所、华为校招25所）
- 企业库：299家（央企137+国企75+民企75+独角兽11+合资1），含校招目标院校/专业数据
- 新闻联播：data/news_transcripts.json，147天2026年全覆盖，通过 akshare 每日采集
- 新闻AI分析：data/news_analysis/{date}.json，DeepSeek API 提取政策信号（147天全量回填）
- 政策-学科映射：data/policy_discipline_map.json，50+政策关键词→86个学科
- 政策-股市映射：data/policy_sector_map.json，20+政策关键词→A股板块/ETF/龙头股
- 政府工作报告：data/gov_reports.json，10省市×2024-2026年
- 爬虫产出：data/moe_policy.json（教育部政策）, data/frontier_tech.json（产业前沿）, data/gaokao_intel.json（高考情报）, data/talent_market.json（人才供需）
- 数据文件：一分一段表(天津2024/2025)、考公专业目录、行业趋势、军队文职、强基计划
- **校招企业反向索引**：UNI_RECRUITERS 全局变量，大学详情页显示目标企业（按央企/国企/民企/独角兽/合资分组）
- **教师数据**：爬虫 scripts/crawl_professors.py，支持144所高校批量抓取 + 个人主页详情解析
  - 含招聘信息抓取（hr/rsc 子域名）
  - 教师完整档案 profile_json（个人简介/教育经历/研究方向/科研项目等）
  - FacultyRecruitment 模型存储招聘信息

## 分析引擎

### core/analysis.py — 传统录取分析
- **ProbabilityCalculator**: 基于正态分布CDF(Abramowitz&Stegun)的录取概率模型
- **RankTrendAnalyzer**: 历年位次波动/趋势分析
- **PlanGenerator**: 冲稳保方案生成 + 风险评估
- **ScoreConverter**: 一分一段表等效分换算
- **match_subject_requirement**: 选科要求匹配

### core/future_outlook.py — 前景预测引擎
- 七维加权评分：企业需求25% / 政策热度25% / 行业增长20% / 考公友好10% / 深造压力8% / AI替代风险7% / 薪资潜力5%
- **三场景切换**：今年上/3年后上(2029)/考研上，每个场景有独立权重配置
  - 今年上：AI替代风险权重16%，行业增长只看上升期，AI评分更激进
  - 3年后上(2029)：默认均衡配置，用户真实时间线
  - 考研上：深造压力反转为"深造回报"，企业需求打8折，AI更乐观
- 每个因子有专门的评分器（EnterpriseDemandScorer, PolicyHeatScorer 等），评分器接收 scenario 参数
- 数据来源：企业校招库(299家) + 新闻联播AI分析(147天) + 行业趋势 + 考公目录 + 保研率/学科评估
- 预测窗口 2029-2036 年
- 模块级单例模式：`get_outlook()` / `refresh_outlook()` 缓存管理
- 批量计算 `compute_all()` 支持表格展示

### core/career_indicators.py — 天坑专业检测器
- 三项指标：**企业需求度**（企业校招库） / **考公友好度**（考公目录岗位数） / **深造压力**（学科评估+保研率）
- 综合风险评级：低风险/中等风险/高风险
- 模块级单例：`get_indicators()`

### core/ai_advisor.py — AI 分析接口
- `call_deepseek(system_prompt, user_message)` — HTTP POST 调用 DeepSeek API
- `ask_advisor(rank, subjects, plan_summary, ...)` — 统一接口
- API 密钥从 `.env` 文件读取

## 已实现的页面
- **📊 数据看板**: 仪表盘入口卡片，含全局搜索
- **🤖 智能填报**: 输入位次+选科 → 概率计算→冲稳保方案→特色标签过滤→CSV导出
- **🔄 分数换算**: 天津一分一段表，位次↔分数跨年换算
- **🏛️ 大学库**: 搜索/筛选+详情(含选调生/国网/华为标签)
- **🏢 企业库**: 95家企业搜索/筛选/分类查看，含校招信息
- **📋 录取明细**: 仿商用Excel格式的全专业录取数据表
- **🕷️ 爬虫管理**: 爬虫概览/运行日志/定时任务管理
- **🔮 专业前景预测**: 七维加权评分 + 三场景切换 + 可点击表格 + 天坑检测 + AI 前景分析

## 技术栈
- Python 3.11 + SQLite + Streamlit
- 运行在 http://localhost:8501
- 项目路径: F:\TraeProject\gaokao-helper

## 项目结构
```
gaokao-helper/
├── app/app.py              # Streamlit Web界面入口 (5440+行)
├── core/                   # Python包
│   ├── analysis.py         # 位次分析/录取概率/冲稳保
│   ├── future_outlook.py   # 七维加权前景预测引擎
│   ├── career_indicators.py# 天坑专业检测（企业需求/考公/深造压力）
│   ├── ai_advisor.py       # DeepSeek API 调用
│   ├── models.py           # SQLAlchemy数据模型
│   ├── crawler/            # 爬虫系统
│   │   ├── __init__.py     # 调度器 + @register装饰器
│   │   ├── generic.py      # 通用爬虫
│   │   ├── fallback.py     # 11所已知数据回退爬虫
│   │   └── {school}.py     # 16所定制爬虫
├── data/                   # JSON + SQLite
│   ├── gaokao.db           # SQLite数据库
│   └── *.json              # 各类数据文件
├── scripts/
│   ├── seed_data.py        # 初始化/重新导入全部数据
│   ├── seed_tags.py        # 导入大学标签
│   ├── crawl.py            # 运行爬虫
│   ├── crawl_professors.py # 教师/招聘信息爬虫
│   └── init_db.py          # 仅建表
└── .venv/                  # 虚拟环境
```

## 数据库模型 (core/models.py)
- **University**: 大学基本信息（层次、省份、官网）
- **Department**: 学院/系
- **Professor**: 教师（教授/副教授/博导/硕导 + 研究方向 + profile_json）
- **FacultyRecruitment**: 高校招聘信息
- **SubjectEvaluation**: 学科评估结果（第四/五轮）
- **UndergradMajor**: 本科招生专业
- **GraduateMajor**: 研究生招生专业
- **EmploymentReport**: 就业/保研数据
- **AdmissionScore**: 各省录取分数线
- **UniversityTag**: 大学特色标签(选调生/国网/华为)
- **CrawlConfig**: 爬虫配置
- **CrawlLog**: 爬虫运行日志

## 数据状态
- 已入库: 144所双一流高校基本信息
- 学科评估: 530+条
- 录取数据: 83条天津数据(大学投档线级，非专业级) — **核心缺口**
- 保研率: 52所
- 大学标签: 78条
- 教师数据: 591条（含profile_json），覆盖10所高校；128条有院系归属
- 招聘信息: 282条（9所学校：中央民族大学111条/北京大学14条等）
- 全量爬取：已跑103/144所，成功97次；profile_json空字典需修复

## 近期计划
1. ~~未来就业预测（七维加权+AI分析+天坑检测）~~ ✅ 2026-06-02
2. ~~天坑专业检测器 UI 接入~~ ✅ 2026-06-02
3. ~~三场景切换（今年上/3年后上/考研上）~~ ✅ 2026-06-03
4. 招聘报告爬虫（智联/BOSS/人社部）— 补充就业市场供需数据
5. AI 选校顾问（新页面：输入位次+选科+偏好 → AI 生成选校分析）

## 爬虫系统
### 架构
- `core/crawler/__init__.py` - 调度器，管理爬虫注册和运行
- `core/crawler/generic.py` - 通用爬虫（试探常见URL模式+SSL降级+正则回退）
- `core/crawler/{school}.py` - 学校定制爬虫

### 规则
- 每个爬虫用 `@register("大学名称")` 注册
- 请求间隔3-8秒随机，防封
- 自动清理旧数据后写入
- CrawlLog记录每次运行结果
- 30天内已成功的跳过，--force可强制重跑

## 常用命令
```bash
# 启动界面
.venv/Scripts/streamlit run app/app.py

# 初始化数据
.venv/Scripts/python scripts/seed_data.py

# 导入大学标签
.venv/Scripts/python scripts/seed_tags.py

# 抓取指定学校
.venv/Scripts/python scripts/crawl.py --name "天津大学" --force

# 教师爬虫
.venv/Scripts/python scripts/crawl_professors.py --name "中南大学" --force
.venv/Scripts/python scripts/crawl_professors.py --batch=20
.venv/Scripts/python scripts/crawl_professors.py --force

# 查看抓取日志
.venv/Scripts/python scripts/crawl.py --log --days 30
```

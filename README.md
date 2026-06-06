# 高考选校助手 - Gaokao University Navigator

为高考志愿填报收集和分析大学、专业、导师、就业数据。
目标用户：提前1-3年准备高考志愿的家庭。

## 功能

- 大学库：985/211/双一流，学科评估结果
- 专业对比：按专业横向对比各校实力
- 导师画像：研究方向、校企合作、保研通道
- 就业追踪：保研率、深造率、就业去向
- 历年分数：各省录取线和排名

## 快速开始

```bash
pip install -r requirements.txt
python scripts/init_db.py      # 初始化数据库
python scripts/seed_data.py     # 填充种子数据
streamlit run app/app.py        # 启动Web界面
```

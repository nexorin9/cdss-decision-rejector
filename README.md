# CDSS决策拒绝权演示器

## 项目介绍

CDSS（临床决策支持系统）决策拒绝权演示器，用于展示CIS临床信息系统中AI辅助结论的「可拒绝权」与「可追溯性」设计。

目标用户：
- **医生**：合理用药Override操作（合理用药警告响应）
- **护士**：ICU预警NEWS/SOFA评分响应
- **质控办**：审计查阅（Override记录与ICU预警记录）

## 核心功能

### 1. 合理用药Override流程

医生在使用抗菌药物、高级抗生素等时，AI系统会给出审核结论（拦截/警告/仅记录）。医生可以选择Override（覆盖AI建议）并填写理由。Override操作会被记录在JSONL审计日志中，供飞检和内审查阅。

### 2. ICU预警NEWS/SOFA评分与置信度分布

护士站场景下，输入患者各项生理指标后，系统计算NEWS和SOFA评分，并展示置信度分布而非单一阈值触发。置信度分布将预警分为危急/高/中/低四个区间，辅助护士做出响应决策。

### 3. CDSS场景配置查询

信息科可查看各CDSS场景的配置，包括强制人工确认条件（天数/剂量/评分阈值）和AI审核严格度。

## 技术架构

- **后端**：Python FastAPI
- **前端**：Vue3单文件组件（HTML/JS）
- **数据**：JSON格式模拟数据
- **审计**：JSONL格式日志追加写入

## 安装步骤

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn main:app --reload
```

## 演示路径

### 1. 合理用药Override交互

启动服务后访问：`http://127.0.0.1:8000/static/index.html`

流程：
1. 查看AI警告展示区（药品名称、剂量、AI建议内容、审核级别）
2. 选择Override理由分类（预设分类+自由文本）
3. 提交Override，生成审计报告预览
4. 导出审计报告为JSONL文件

### 2. ICU预警置信度面板

访问：`http://127.0.0.1:8000/static/icu-panel.html`

流程：
1. 输入NEWS评分各因子（呼吸频率、SpO2、吸氧、精神状态、体温、收缩压）
2. 查看置信度分布柱状图（危急/高/中/低四区间）
3. 选择护士响应动作（暂缓确认/响应）

### 3. CDSS配置查询

访问：`http://127.0.0.1:8000/static/config-query.html`

查看各CDSS场景配置（抗菌药、高级抗生素、化疗药、输血反应、中药注射剂）。

### 4. 审计日志查询

访问：`http://127.0.0.1:8000/static/audit-query.html`

按时间范围、科室、医生ID过滤查询Override记录，并支持导出JSONL。

## API说明

### POST /override
提交Override记录

```bash
curl -X POST http://127.0.0.1:8000/override \
  -H "Content-Type: application/json" \
  -d '{"doctor_id":"D001","order_id":"O12345","ai_conclusion":"拦截","override_reason":"患者个体差异","confidence_change":"无变化"}'
```

### GET /override
查询Override记录（支持时间范围、科室、医生ID过滤）

### POST /icu-alert
提交ICU评分数据，计算置信度分布

### GET /icu-alert/{patient_id}
查询指定患者的最新评分和置信度分布

### GET /config
获取所有CDSS场景配置

### GET /config/{scene_id}
获取指定场景配置

## 目录结构

```
cdss-decision-rejector/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── main.py                 # FastAPI主入口
├── src/
│   ├── api/
│   │   ├── models.py       # Pydantic模型
│   │   ├── routes.py       # API路由
│   │   └── __init__.py
│   ├── engine/
│   │   ├── audit_logger.py # JSONL审计日志
│   │   ├── icu_scorer.py   # NEWS/SOFA评分
│   │   └── confidence.py   # 置信度分布
│   └── data/
│       ├── mock_orders.py  # 模拟医嘱数据
│       ├── mock_icu.py     # 模拟ICU数据
│       └── mock_config.py  # CDSS配置数据
├── static/
│   ├── index.html          # 合理用药Override页面
│   ├── icu-panel.html      # ICU置信度面板
│   ├── config-query.html   # 配置查询页面
│   ├── audit-query.html    # 审计日志查询页面
│   └── css/
│       └── style.css       # 样式文件
├── data/                   # 运行时数据（audit_logs.jsonl）
└── tests/                  # 单元测试
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
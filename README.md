# 用户洞察 · Dify 工作流

基于 [Dify](https://dify.ai) 的批量用户反馈分析工作流：上传 CSV 反馈文件，自动完成意图路由、四条链路结构化分析、语义聚类 / 统计聚合 / 风险用户聚合，最终输出 Markdown 洞察报告。

![工作流全览](screenshots/workflow-overview.png)

![报告样例](screenshots/report-sample.png)

## 项目亮点

- **多标签意图路由**：一条反馈可同时进入需求、问题、观点、风险多条分析链路
- **四条并行分析链路**：Feature / Issue / Opinion / Risk，各有独立 Prompt 与聚合逻辑
- **语义聚类外挂**：A/B 链路通过本地 HTTP 服务做 Embedding + HDBSCAN 聚类（Dify Code 沙箱无法装 sklearn）
- **洞察融合**：跨链路交叉判断，识别「需求 + 问题 + 负面认知 + 风险」叠加的高优先级主题
- **others 旁路导出**：无法归类的反馈单独导出 CSV，便于人工回看

## 工作流概览

```
上传 CSV → 解析/清洗 → 意图路由 → 多标签分拆
    → ④A/B/C/D 结构化抽取 → ⑤ 聚类/聚合
    → ⑥ 洞察融合 → 输出 report + others_csv
```

## 快速开始

完整操作见 **[docs/他人使用操作手册.md](docs/他人使用操作手册.md)**，核心步骤：

1. 注册 Dify（云端或本地），配置 LLM + Embedding 模型 API Key
2. 导入 `workflow/用户洞察.yml`
3. 启动语义聚类外挂服务，并修改工作流中 A/B 的 HTTP 节点 URL
4. 将测试数据另存为 **CSV UTF-8**，上传运行
5. 查看输出：`report`（洞察报告）、`others_csv`（未归类反馈）

> 首次跑通建议用 `test_data/user_feedback_绝区零_20.xlsx` 转 CSV，约 20 条，成本可控。

## 仓库结构

```
user-insight-dify/
├── README.md                      # 本文件
├── workflow/
│   └── 用户洞察.yml                # Dify 工作流 DSL，可直接导入
├── docs/
│   └── 他人使用操作手册.md          # 导入、配置、运行、排错
├── test_data/
│   ├── scrape_appstore_reviews.py # App Store 评论抓取脚本（可选）
│   └── user_feedback_绝区零_20.xlsx # 示例数据（20 条）
└── screenshots/
    ├── workflow-overview.png
    └── report-sample.png
```

## 输入数据格式

推荐 **CSV UTF-8**，三列：

```csv
user_id,timestamp,text
u1001,2026-07-01,希望支持批量导出报表
u1002,2026-07-02,保存客户标签一直转圈，最后提示网络异常
```

- `user_id`：用户标识，用于去重与风险聚合
- `timestamp`：日期，用于观点趋势分析（可空）
- `text`：反馈正文

不建议直接上传 xlsx（文档提取器易出现列错位）。Excel 请 **另存为 → CSV UTF-8**。

## 输出说明

| 变量 | 类型 | 说明 |
| ---- | ---- | ---- |
| `report` | String | Markdown 洞察报告（Top 需求/问题/认知/风险 + 机会点） |
| `others_csv` | String | 未归类反馈的 CSV 文本，可另存为 `.csv` |
| `others_count` | Number | 未归类反馈条数 |

## 技术栈

- **编排**：Dify Workflow
- **模型**：LLM（意图识别 / 结构化抽取 / 洞察生成）+ Embedding（语义聚类）
- **聚类服务**：Python + Flask + sentence-transformers + HDBSCAN（本地外挂）
- **示例数据来源**：App Store 用户评论（绝区零）

## 前置依赖

| 依赖 | 必须 | 说明 |
| ---- | ---- | ---- |
| Dify 账号 | 是 | [cloud.dify.ai](https://cloud.dify.ai) 或本地部署 |
| LLM API Key | 是 | 推荐能力较强的模型（如 Claude Sonnet、GPT-4o、DeepSeek 等） |
| Embedding API Key | 是 | 聚类外挂服务向量化用（如 OpenAI `text-embedding-3-small`） |
| 聚类外挂服务 | 是 | 本工作流 A/B 链路依赖 HTTP 聚类；见操作手册 |
| Python 3.9+ | 可选 | 仅跑聚类服务或抓取脚本时需要 |

## 可选：抓取 App Store 评论

```bash
cd test_data
pip install openpyxl
python scrape_appstore_reviews.py "绝区零" -n 20
# 生成 user_feedback_绝区零_20.xlsx，再另存为 CSV UTF-8 上传 Dify
```

## 注意事项

- 导入 DSL 后，**务必替换** A/B 链路 HTTP 节点中的聚类服务 URL（导出文件里可能是作者本地 ngrok 地址，他人无法访问）
- Dify 云端对 Code 节点 **Array 输出有 ~30 条限制**；大批量数据需 JSON 字符串中转或分批处理
- 工作流含多次 LLM 调用，条数越多费用越高；Demo 建议 ≤ 25 条

## License

MIT

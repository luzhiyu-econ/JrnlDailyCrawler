<div align="center">
  <img src="icon.png" alt="JrnlDaily Icon" width="330" height="120">

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Data Source](https://img.shields.io/badge/Source-OpenAlex-orange.svg)](https://openalex.org/)

</div>

## 项目简介

**JrnlDaily Crawler** 是 JrnlDaily 平台的开源数据采集核心。这是一款面向经济学与管理学领域的自动化文献追踪工具，旨在通过 OpenAlex API 定向获取指定期刊的最新发表数据，并集成大语言模型（LLM）实现从英文摘要到中文关键信息的自动化编译。

本项目既支持独立部署作为个人文献管理系统的后端，也可集成至现有的数据管道中，为学术研究提供结构化的元数据支持。

如需直接浏览可视化文献流或订阅推送，请访问在线服务实例：[JrnlDaily.com](https://jrnldaily.com)。

## 核心功能

* **多源数据采集**：基于 OpenAlex 知识图谱，支持对任意指定期刊进行日度增量爬取。
* **LLM 翻译管道**：内置 DeepSeek 与 OpenAI 接口适配器，支持高并发的异步文本翻译与摘要生成。
* **结构化输出**：支持导出 XLSX、CSV 及 JSON 格式，字段包含 DOI、OpenAlex ID、作者机构及中英对照摘要，便于后续计量分析。
* **高度可配置**：支持通过 YAML 配置文件自定义回溯时间、批处理大小及并发速率。

## 系统架构

本系统采用模块化设计，主要由数据采集层、处理层与输出层组成：

```mermaid
graph LR
    A[OpenAlex API] -->|JSON Stream| B(Crawler Engine)
    B --> C{Metadata Parser}
    C -->|Raw Text| D[LLM Translator]
    D -->|Translated Data| E[Data Exporter]
    E --> F[XLSX/CSV/JSON]
```

* **Crawler Engine**: 负责 API 请求调度与限流控制。
* **Translator**: 基于异步 IO 的 LLM 调用模块。
* **Exporter**: 格式化数据持久化模块。

## 安装说明

### 环境依赖

* Python 3.8+
* pip

### 部署步骤

1. **克隆仓库**
```bash
git clone https://github.com/luzhiyu-econ/JrnlDailyCrawler.git
cd JrnlDailyCrawler
```

2. **安装依赖包**
```bash
pip install -r requirements.txt
```

3. **环境配置**
复制示例环境变量文件并配置 API 密钥：
```bash
cp .env.example .env
```

在 `.env` 文件中配置 LLM 服务商密钥（DeepSeek 或 OpenAI）：
```bash
# LLM Provider Configuration
DEEPSEEK_API_KEY=sk-xxxxxx
# OPENAI_API_KEY=sk-xxxxxx
```

## 使用指南

### 基础数据抓取

若无需翻译功能，仅获取原始英文元数据，可使用以下命令：

```bash
# 获取最近 3 天的期刊数据
python -m jrnldaily_crawler.cli --days-back 3 --output-format xlsx
```

产出文件将存储于 `data/output/` 目录下。

### 启用 AI 增强模式

确保 `.env` 已正确配置后，运行以下命令开启自动翻译：

```bash
python -m jrnldaily_crawler.cli \
  --days-back 7 \
  --output-format xlsx
```

该模式下，输出文件将包含 `Title_CN`（中文标题）与 `Abstract_CN`（中文摘要）字段。

### 命令行参数参考

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--start-date` | String | 起始日期 (YYYY-MM-DD) | None |
| `--end-date` | String | 结束日期 (YYYY-MM-DD) | None |
| `--days-back` | Integer | 自动回溯天数 | 3 |
| `--output-format` | String | 输出格式 (xlsx/csv/json) | xlsx |
| `--output-dir` | Path | 输出文件路径 | ./data/output |

## 高级配置

### 配置文件 (settings.yaml)

位于 `config/settings.yaml` 的配置文件允许对爬虫行为进行微调：

```yaml
crawler:
  openalex_email: "researcher@university.edu"  # 建议填写，以提升 API 限额
  batch_size: 25                               # 单次请求期刊数
  per_page: 200                                # 分页大小

translation:
  enabled: true
  api_provider: "deepseek"                     # 可选: deepseek, openai
  model: "deepseek-chat"
  temperature: 0.3                             # 降低温度以确保学术翻译的严谨性
  max_concurrent: 5                            # 并发请求上限
```

### Python SDK 调用

本项目可作为 Python 库集成至其他脚本中：

```python
from jrnldaily_crawler import OpenAlexCrawler

# Initialize crawler instance
crawler = OpenAlexCrawler()

# Execute fetch task
df_results = crawler.run(start_date="2026-01-01", end_date="2026-01-31")

# Export data
output_path = crawler.export(df_results, output_format="json")
print(f"Data processing complete. Saved to: {output_path}")
```

## 贡献与反馈

本项目采用 [MIT License](LICENSE) 开源。

* **Issues**: 欢迎通过 GitHub Issues 提交 Bug 报告或功能建议。
* **Contact**: zhiyu.lu.econ@icloud.com

---

Copyright © 2026 JrnlDaily.com
<div align="center">

[English](README.md) | [简体中文](README_zh.md) | [日本語](README_ja.md) | [한국어](README_ko.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Русский](README_ru.md)

</div>

<p align="center">
  <img src="docs/images/docsentinel-mascot.png" width="220" alt="DocSentinel mascot logo"/>
</p>

<p align="center">
  <strong>DocSentinel</strong><br/>
  <em>AI 驱动的 SSDLC 平台 — 从需求到运维，全生命周期守护软件安全</em>
</p>

<p align="center">
  <a href="https://github.com/arthurpanhku/DocSentinel/releases"><img src="https://img.shields.io/github/v/release/arthurpanhku/DocSentinel?include_prereleases" alt="Latest release"/></a>
  <a href="https://github.com/arthurpanhku/DocSentinel/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"/></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+"/></a>
  <a href="https://github.com/arthurpanhku/DocSentinel"><img src="https://img.shields.io/badge/GitHub-arthurpanhku%2FDocSentinel--Agent-24292e?logo=github" alt="GitHub repo"/></a>
  <a href="docs/06-agent-integration.md"><img src="https://img.shields.io/badge/MCP-Ready-green?logo=anthropic" alt="MCP Ready"/></a>
  <a href="https://python.langchain.com/"><img src="https://img.shields.io/badge/LangChain-Powered-orange" alt="LangChain"/></a>
  <a href="https://langchain-ai.github.io/langgraph/"><img src="https://img.shields.io/badge/LangGraph-Orchestrated-blue" alt="LangGraph"/></a>
</p>

<p align="center">
  <a href="https://glama.ai/mcp/servers/arthurpanhku/DocSentinel">
    <img width="380" height="200" src="https://glama.ai/mcp/servers/arthurpanhku/DocSentinel/badge" />
  </a>
</p>

---

## DocSentinel 是什么？

**DocSentinel** 是面向安全团队的、以证据为中心的 **AI SSDLC 控制平面**。它把宿主机 Claude Code、Codex 与已配置的模型 API 作为受约束的执行器，通过可配置、可映射国际标准的安全保障流程工作。Agent 输出只是建议；DocSentinel 负责验证机器证据、执行确定性策略、保存审计记录，并把发布授权留给具备权限的人。

不再只是上线前审阅文档，DocSentinel 从第一天起就嵌入安全：

| 安全保障 Gate | DocSentinel 能力 |
| :--- | :--- |
| **设计风险** | 建立风险上下文、信任边界、威胁模型与可测试的安全需求 |
| **验证** | 将安全需求与真实代码、测试、扫描、SBOM 和构建证据对照 |
| **发布决策** | 通过确定性证据策略计算 Gate 结果，并将条件通过交给人工审批 |
| **自定义 Profile** | 自由增减和排序 Gate，并映射 NIST SSDF、OWASP SAMM、ISO/IEC 27034、SLSA 或组织策略 |

以 **Headless API + MCP 服务** 形式构建，可集成到 CI/CD 管道、AI 智能体（Claude Desktop、Cursor、OpenClaw）及现有安全工作流中。

---

## 为什么选择 DocSentinel？

| 痛点 | DocSentinel 方案 |
| :--- | :--- |
| **SSDLC 覆盖碎片化**<br>大多数工具只覆盖单一检查点。 | 版本化工作流连接设计风险、验证证据和发布决策。 |
| **无自动化威胁建模**<br>威胁模型临时创建，缺乏结构化。 | **设计阶段 Agent** 从架构文档自动生成 STRIDE/DREAD 威胁模型。 |
| **问卷流程繁重**<br>多轮往返审阅。 | **自动化初评**与差距分析，减少人工审阅轮次。 |
| **SAST/DAST 报告泛滥**<br>发现太多，上下文太少。 | **测试阶段 Agent** 分拣、排序并关联到威胁模型。 |
| **上线前集中压力**<br>所有安全审查压到最后。 | **左移**策略在需求和设计阶段就发现问题。 |
| **规模与一致性矛盾**<br>人工评估因审阅者不同而不一致。 | 结构化产物与确定性 Gate 让决策可复现、可审计。 |
| **Agent 信任边界不足**<br>编码 Agent 可能越权或过度断言。 | 只读脱敏快照、能力路由、Schema 验证、证据隔离和人工审批约束每个执行器。 |

*完整 SSDLC 阶段说明见 [SPEC.md](./SPEC.md)。*

---

## 控制台实测截图

AI SSDLC 控制台提供运行历史分页、按需加载的运行详情、证据门禁和人工审批。

![AI SSDLC 控制台与运行历史](docs/images/react-console-dashboard.png)

![阶段结果、证据门禁与人工审批](docs/images/ai-ssdlc-review.png)

截图来自真实浏览器测试，使用临时 SQLite 数据库及标为 `browser-test` 的
模拟 AI 执行器。测试覆盖登录、分页、创建运行、批准、拒绝、取消、刷新后持久化
和手机布局，前端通过真实 REST API 操作数据库。

安装 Google Chrome 后，可在仓库根目录重跑并更新截图。

```bash
pip install playwright
npm ci --prefix frontend
npm run build --prefix frontend
python scripts/test_console_browser.py
```

## 架构

DocSentinel 将 FastAPI 控制平面、持久化工作流、执行器网关、证据模型和人工 Gate 组合在一起。旧的文档评估 API 继续兼容；新的仓库保障流程由 Claude Code、Codex 或 API 执行器完成。

![DocSentinel 架构图](docsentinel_architecture.png)

```mermaid
flowchart TB
    subgraph User["用户 / 安全团队"]
    end
    subgraph Access["接入层"]
        API["REST API / MCP"]
    end
    subgraph Orchestration["AI SSDLC 控制平面"]
        Profile["标准映射 Workflow Profile"]
        Gateway["执行器网关"]
        Evidence["证据与确定性 Gate"]
        Approval["人工审批"]
    end
    subgraph Core["核心服务"]
        KB["知识库 (RAG)"]
        Parser["解析器"]
        Skill["技能"]
        Mem["记忆"]
    end
    subgraph LLM["LLM 层 (LangChain)"]
        Abst["LLM 抽象"]
    end
    subgraph Backends["LLM 后端"]
        Cloud["模型 API"]
        Local["Claude Code / Codex / Ollama"]
    end

    User --> API
    API --> Profile --> Gateway
    Gateway --> KB & Parser & Skill
    Gateway --> Abst
    Gateway --> Evidence --> Approval
    Abst --> Cloud & Local
```

**数据流（简要）：**

1.  用户选择 Workflow Profile 与允许访问的工作区。
2.  DocSentinel 创建脱敏、只读的临时仓库快照。
3.  执行器网关按能力和优先级选择 Claude Code、Codex 或模型 API。
4.  每个 Gate 只接受符合统一 JSON Schema 的结构化产物。
5.  DocSentinel 独立收集并验证测试报告、SARIF、SBOM 等真实机器证据。
6.  确定性策略生成发布 Gate 结果，并在需要时等待人工审批。

*详细架构见 [ARCHITECTURE.md](./ARCHITECTURE.md) 与 [docs/01-architecture-and-tech-stack.md](./docs/01-architecture-and-tech-stack.md)。*

---

## 核心能力

### 可配置的 SSDLC 安全保障流程
默认闭环包含设计风险、验证和发布决策三个 Gate；组织可通过 YAML Profile 增减阶段并映射自己的工程流程与标准。原有六阶段文档评估技能继续作为兼容能力存在，但不再定义系统架构边界。

### 受治理的 Agent 编排
- **执行器无关**：Claude Code、Codex 和模型 API 使用同一任务与产物契约
- **最小权限**：宿主机执行器只读取脱敏快照，不直接操作真实仓库
- **跨 Gate 追溯**：设计风险、验证发现和发布证据保存在同一运行记录中
- **失败关闭**：缺少真实机器证据时不会被 AI 摘要替代
- **持久化与恢复**：长时间运行可取消，并在服务重启后从已完成 Gate 继续

### RAG 驱动的知识库
上传组织内部安全策略、标准和历史审计报告。阶段专属集合确保每个 Agent 检索最相关的上下文：
- 需求阶段：合规框架、安全策略
- 设计阶段：威胁目录、安全模式
- 开发阶段：安全编码标准（OWASP）
- 测试阶段：漏洞数据库、修复指南
- 部署阶段：CIS 基线、加固指南
- 运维阶段：CVE 数据库、应急手册

### 治理与合规工作流
DocSentinel 已合并 PallasGuard 治理能力：以 `generic-ssdlc` 与 8 套公开合规 overlay
驱动项目控制生成、Gate 1/3 问卷、提交审批、审计、证据跟踪和 Pallas Lens
就绪度评分。治理门户与原有评估控制台共用 FastAPI、LangGraph、RAG、JWT
和 Alembic 持久层。

### API 优先 & MCP 就绪
Headless 服务设计。通过 REST API 集成到 CI/CD 管道，或通过 MCP 作为 AI 智能体（Claude Desktop、Cursor、OpenClaw）的技能使用。

---

## Agent 集成 (MCP)

将 DocSentinel 连接到 **Claude Desktop**、**Cursor** 或 **OpenClaw**，作为强大的 SSDLC 安全技能使用。

### Claude Desktop
编辑 `claude_desktop_config.json`：
```json
{
  "mcpServers": {
    "docsentinel": {
      "command": "/path/to/DocSentinel/.venv/bin/python",
      "args": ["/path/to/DocSentinel/app/mcp_server.py"],
      "env": { "OPENAI_API_KEY": "sk-..." }
    }
  }
}
```

### Cursor
1. 进入 **Settings > Features > MCP**。
2. 点击 **+ Add New MCP Server**。
   - **Name**: `docsentinel`
   - **Type**: `stdio`
   - **Command**: `/path/to/DocSentinel/.venv/bin/python`
   - **Args**: `/path/to/DocSentinel/app/mcp_server.py`

*详细指南见 [docs/06-agent-integration.md](docs/06-agent-integration.md)。*

---

## 快速开始

### 方式 A: 一键部署（推荐）

```bash
git clone https://github.com/arthurpanhku/DocSentinel.git
cd DocSentinel
chmod +x deploy.sh
./deploy.sh
```

-   **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

### 方式 B: 手动部署

**前置条件**: **Python 3.10+**. 可选: [Ollama](https://ollama.ai) (`ollama pull llama2`).

```bash
git clone https://github.com/arthurpanhku/DocSentinel.git
cd DocSentinel
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # 编辑配置: LLM_PROVIDER=ollama or openai
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

-   **API docs**: [http://localhost:8000/docs](http://localhost:8000/docs) · **Health**: [http://localhost:8000/health](http://localhost:8000/health)

---

### 示例：提交 SSDLC 评估

```bash
# 运行设计阶段评估（威胁建模）
curl -X POST "http://localhost:8000/api/v1/assessments" \
  -F "files=@examples/architecture-doc.pdf" \
  -F "phase=design" \
  -F "scenario_id=threat-modeling"

# 响应：{ "task_id": "...", "status": "accepted" }
curl "http://localhost:8000/api/v1/assessments/TASK_ID"
```

### 示例：上传知识库并检索

```bash
# 上传安全策略到需求阶段知识库集合
curl -X POST "http://localhost:8000/api/v1/kb/documents" \
  -F "file=@examples/sample-policy.txt" \
  -F "collection=kb_requirements"

# 检索（RAG）
curl -X POST "http://localhost:8000/api/v1/kb/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "访问控制有哪些要求?", "top_k": 5}'
```

---

## 项目结构

```text
DocSentinel/
├── app/                  # 应用代码
│   ├── api/              # REST 路由：评估、知识库、健康检查、技能
│   ├── agent/            # LangGraph 编排器、阶段 Agent、技能
│   │   ├── orchestrator.py    # LangGraph 状态机与阶段路由
│   │   ├── agents/            # 阶段专用 Agent 实现
│   │   ├── skills_registry.py # 各 SSDLC 阶段内置技能
│   │   └── skills_service.py  # 技能 CRUD 管理
│   ├── core/             # 配置、防护栏、安全、DB
│   ├── kb/               # 知识库 (Chroma + LightRAG 图 RAG)
│   ├── llm/              # LangChain LLM 抽象 (OpenAI, Ollama)
│   ├── parser/           # 文档解析 (Docling + SAST/DAST + 后备)
│   ├── models/           # Pydantic / SQLModel 模型
│   ├── main.py           # FastAPI 入口
│   └── mcp_server.py     # MCP Server
├── tests/                # 自动化测试 (pytest)
├── examples/             # 示例文件
├── docs/                 # 设计与规格文档
├── .github/              # Issue/PR 模板、CI (Actions)
├── SPEC.md               # PRD，含 SSDLC 阶段定义
├── ARCHITECTURE.md        # 系统架构，含 LangGraph 设计
├── CHANGELOG.md
├── requirements.txt
└── .env.example
```

---

## 配置

| 变量 | 说明 | 默认 |
| :--- | :--- | :--- |
| `LLM_PROVIDER` | `ollama` 或 `openai` | `ollama` |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | 本地 LLM | `http://localhost:11434` / `llama2` |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | OpenAI | -- |
| `CHROMA_PERSIST_DIR` | 向量库路径 | `./data/chroma` |
| `PARSER_ENGINE` | 解析器: `auto`, `docling`, `legacy` | `auto` |
| `ENABLE_GRAPH_RAG` | 启用 LightRAG 图检索 | `true` |
| `LANGGRAPH_CHECKPOINT_DIR` | LangGraph 检查点存储 | `./data/checkpoints` |
| `SSDLC_DEFAULT_PHASES` | 全评估默认阶段 | `requirements,design,development,testing,deployment,operations` |
| `UPLOAD_MAX_FILE_SIZE_MB` / `UPLOAD_MAX_FILES` | 上传限制 | `50` / `10` |

*完整选项见 [.env.example](./.env.example) 与 [docs/05-deployment-runbook.md](./docs/05-deployment-runbook.md)。*

---

## 技术栈

| 层 | 技术 | 用途 |
| :--- | :--- | :--- |
| **Agent 编排** | LangGraph | 有状态的图形化 SSDLC 工作流引擎 |
| **LLM 框架** | LangChain | 统一 LLM 抽象、提示词、工具、RAG |
| **Web/API** | FastAPI | 异步 REST API，自动 OpenAPI |
| **向量库** | ChromaDB + LightRAG | 混合向量 + 图 RAG |
| **解析** | Docling + 后备解析器 | 多格式文档解析 |
| **LLM 提供商** | OpenAI, Ollama | 云端与本地 LLM |
| **语言** | Python 3.10+ | 主开发语言 |

---

## 文档与 PRD

-   **[ARCHITECTURE.md](./ARCHITECTURE.md)** — 系统架构：LangGraph 设计、SSDLC Agent、数据流、部署。
-   **[SPEC.md](./SPEC.md)** — 产品需求：SSDLC 阶段、功能、安全控制。
-   **[CHANGELOG.md](./CHANGELOG.md)** — 版本历史；[发布](https://github.com/arthurpanhku/DocSentinel/releases)。
-   **设计文档** [docs/](./docs/)：架构、API 规范、合约、集成指南、部署手册。

---

## 开发与测试

### 方式 A: 一键测试（推荐）
```bash
chmod +x test_integration.sh
./test_integration.sh
```

### 方式 B: 手动
```bash
pip install -r requirements-dev.txt
pytest
pytest tests/test_skills_api.py   # 运行特定测试
```

## 参与贡献

欢迎提交 Issue 与 Pull Request。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解开发环境、测试与提交规范。参与即视为同意 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) 行为准则。

AI 辅助贡献：我们鼓励使用 AI 工具参与贡献！请查看 [CONTRIBUTING_WITH_AI.md](CONTRIBUTING_WITH_AI.md)。

贡献技能模板：有适用于某个 SSDLC 阶段的安全角色？提交 [技能模板 Issue](https://github.com/arthurpanhku/DocSentinel/issues/new?template=new_skill_template.md) 或添加到 `examples/templates/`。

---

## 安全

-   **漏洞报告**：负责任披露请见 [SECURITY.md](./SECURITY.md)。
-   **安全需求**：项目遵循 [SPEC §7.2](./SPEC.md) 中的安全控制。

---

## 许可证

本项目采用 **MIT License**，详见 [LICENSE](./LICENSE) 文件。

---

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=arthurpanhku/DocSentinel&type=Date)](https://star-history.com/#arthurpanhku/DocSentinel&Date)

---

## 作者与链接

-   **作者**: PAN CHAO (Arthur Pan)
-   **仓库**: [github.com/arthurpanhku/DocSentinel](https://github.com/arthurpanhku/DocSentinel)

若你在组织中使用 DocSentinel 或希望参与贡献，欢迎通过 GitHub Discussions 或 Issues 联系我们。

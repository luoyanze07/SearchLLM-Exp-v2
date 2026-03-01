# SearchLLM-Exp

一个实验性的 LLM 智能搜索工具，通过 Bing 网页搜索、嵌入模型语义重排序和大语言模型生成答案，支持多轮对话、思考标签折叠、来源链接和复制功能。

## 核心功能

- **智能问答**：支持多轮对话，结合搜索上下文生成连贯答案。
- **信息聚合**：从多个搜索结果中聚合信息，综合生成回答。
- **思考标签折叠**：模型回答中的 `<tool_call>` 标签内容在折叠区域内以灰色字体显示，回答正文正常渲染。
- **来源链接**：答案中的引用序号（如 `[1]`）可点击跳转，底部折叠区域展示带标题的链接列表。
- **复制功能**：助手回答下方提供"复制纯文本"和"复制 Markdown"按钮（错误消息不显示），点击后按钮左侧出现"已复制"提示。
- **实时搜索**：每次提问实时抓取 Bing 搜索结果，并通过嵌入模型（Model2Vec）进行语义重排序。
- **灵活配置**：侧边栏可调整抓取结果数、重排序保留数、OpenAI Base URL、API Key、模型名称、温度、最大生成令牌数。
- **清空对话**：侧边栏提供清空对话按钮。

## 技术栈

- **后端**：FastAPI、Uvicorn、httpx、BeautifulSoup4、Model2Vec、NumPy、openai 库
- **前端**：Streamlit、httpx
- **嵌入模型**：使用本地 `potion-base-8M` 模型（**已内置在 `models/potion-base-8M/` 目录下，无需额外下载**）

## 项目结构

```
SearchLLM-Exp/
├── backend/               # 后端代码
│   ├── main.py            # FastAPI 应用入口
│   ├── search.py          # 核心逻辑（抓取、重排序、生成）
│   ├── models.py          # Pydantic 模型
│   ├── config.py          # 配置文件
│   ├── requirements.txt   # 后端依赖
│   └── Dockerfile         # 后端 Docker 配置
├── frontend/              # 前端代码
│   ├── app.py             # Streamlit 主程序
│   ├── templates/         # HTML 模板（复制按钮）
│   │   ├── copy_buttons.html
│   │   └── user_copy_button.html
│   ├── requirements.txt   # 前端依赖
│   └── Dockerfile         # 前端 Docker 配置
├── models/                # 本地嵌入模型存放目录
│   └── potion-base-8M/    # 模型文件（已包含在项目中）
├── docker-compose.yml     # Docker Compose 配置
├── requirements.txt       # 依赖清单（本地运行用）
├── run.py                 # 一键启动脚本
└── README.md              # 本文档
```

## 安装与配置

### 方式一：本地运行

#### 1. 环境要求

- Python 3.12+
- pip

#### 2. 克隆仓库

```bash
git clone <repository-url>
cd SearchLLM-Exp
```

#### 3. 安装依赖

```bash
pip install -r requirements.txt
```

#### 4. 嵌入模型

**项目已内置 `potion-base-8M` 模型文件于 `models/potion-base-8M/` 目录，无需额外下载。**

模型包含以下文件：
- `model.safetensors` - 模型权重
- `config.json` - 模型配置
- `tokenizer.json` - 分词器
- `tokenizer_config.json` - 分词器配置
- `special_tokens_map.json` - 特殊标记映射
- `vocab.txt` - 词汇表
- `modules.json` - 模块配置

#### 5. 启动服务

**一键启动（推荐）**：

```bash
python run.py
```

该脚本会同时启动后端和前端服务，按 `Ctrl+C` 可停止所有服务。

**分别启动**：

```bash
# 终端1：启动后端
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 终端2：启动前端
cd frontend
streamlit run app.py
```

启动后访问前端地址：`http://localhost:8501`

### 方式二：Docker 部署

#### 1. 环境要求

- Docker
- Docker Compose

#### 2. 构建并启动

```bash
docker-compose up --build
```

首次构建会使用**中科大 PyPI 镜像**加速依赖下载，模型文件已内置到镜像中。

#### 3. 访问服务

- 前端：`http://localhost:8501`
- 后端：`http://localhost:8000`

#### 4. 停止服务

```bash
docker-compose down
```

#### 5. 使用宿主机 Ollama

如需在 Docker 容器中访问宿主机运行的 Ollama 服务，请在侧边栏配置：

- **OpenAI Base URL**：`http://host.docker.internal:11434/v1`

容器已配置 `host.docker.internal` 域名，可正常访问宿主机服务。

## 使用指南

1. **打开页面**：访问 `http://localhost:8501`

2. **侧边栏配置**：
   - **抓取结果数**：从 Bing 抓取的搜索结果数量（默认 10）
   - **重排序后保留数**：语义重排序后保留的结果数量（默认 5）
   - **OpenAI Base URL**：API 地址（默认 `http://localhost:11434/v1`，适用于 Ollama）
   - **OpenAI API Key**：API 密钥（本地部署可留空）
   - **模型名称**：使用的模型名称（默认 `deepseek-r1:latest`）
   - **温度**：生成温度，越高越随机（默认 0.7）
   - **最大生成令牌数**：生成答案的最大令牌数量（默认 2048）

3. **输入问题**：在聊天输入框输入问题，按回车发送。

4. **查看结果**：
   - 思考内容会折叠在"思考过程"内，以灰色字体显示
   - 回答正文正常渲染，引用序号（如 `[1]`）可点击跳转到来源

5. **查看来源**：点击"来源链接"折叠区域查看所有参考来源。

6. **复制答案**：点击助手消息下方的"复制纯文本"或"复制 Markdown"按钮。

7. **清空对话**：通过侧边栏的"清空对话"按钮重置对话。

## 注意事项

### Bing 抓取限制

请勿频繁请求，代码中已添加 `asyncio.sleep(1)` 控制频率。若 IP 被封，可考虑：
- 使用代理
- 减少抓取数量
- 增加请求间隔

### 本地 LLM 支持（Ollama）

若使用 Ollama，请确保：
1. Ollama 服务运行在默认地址 `http://localhost:11434`
2. 前端 Base URL 配置为 `http://localhost:11434/v1`
3. API Key 留空
4. 模型已下载（如 `ollama pull deepseek-r1`）

**Docker 环境下**：Base URL 需配置为 `http://host.docker.internal:11434/v1`

### OpenAI API

如需使用 OpenAI：
1. Base URL 填写 `https://api.openai.com/v1`
2. 填入有效的 API Key
3. 模型名称填写如 `gpt-4`、`gpt-3.5-turbo` 等

### 错误处理

- 网络错误或后端异常会在聊天中显示错误消息
- 错误消息不会显示复制按钮
- 可通过浏览器开发者工具（F12）查看详细错误信息

### 模型文件

嵌入模型已内置，无需额外操作。若需更新模型，请确保 `models/potion-base-8M/` 目录结构完整。

### Docker 环境变量

前端容器通过 `BACKEND_URL` 环境变量连接后端，默认值为 `http://backend:8000`，无需手动配置。

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 健康检查 |
| `/models/default` | GET | 查询本地 Ollama 可用模型 |
| `/search` | POST | 搜索并生成答案 |

### 请求示例

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "什么是机器学习？",
    "history": [],
    "fetch_count": 10,
    "rerank_top_k": 5,
    "openai_base_url": "http://localhost:11434/v1",
    "openai_api_key": null,
    "model_name": "deepseek-r1:latest",
    "temperature": 0.7,
    "max_tokens": 2048
  }'
```

## 演示截图

![主界面](screenshots/main.jpeg)

## 贡献

本项目为实验性质，欢迎提交 Issue 和 Pull Request 进行改进。

## 许可

MIT License

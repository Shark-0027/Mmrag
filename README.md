# RAG 知识库

基于 LLM 的 RAG (Retrieval-Augmented Generation) 知识库 Web 应用，支持文档上传、智能问答和对话历史管理。

## 特点

- **文档上传与问答**：支持 PDF 和 TXT 文件，自动切片并生成向量嵌入，基于文档内容进行智能问答
- **知识库管理**：可视化文档列表，支持文档删除（同步删除向量数据）
- **对话历史**：自动保存所有问答记录，可随时查看历史对话
- **流式回答**：实时流式输出 AI 回答，体验更流畅
- **双模式 Embedding**：支持 Ollama 本地开源模型（免费）或 OpenAI API
- **灵活配置**：支持在界面直接切换聊天模型和向量模型，无需修改配置文件

## 技术栈

### 后端
- Python 3.11
- FastAPI - Web 框架
- ChromaDB - 向量数据库
- SQLite - 关系数据库
- OpenAI API / Ollama - LLM 和 Embedding

### 前端
- React 18
- Vite - 构建工具
- Tailwind CSS - 样式框架
- Axios - HTTP 客户端

### 部署
- Docker
- Nginx

## 快速开始

### 前置要求

- Docker Desktop (Windows/Mac/Linux)
- 如果使用 OpenAI API，需要 OpenAI 账号和 API Key

### 部署步骤

1. **克隆项目**

2. **配置环境变量**

   复制 `.env` 文件并配置：

   ```bash
   # 方式一：使用 Ollama 本地模型（免费，默认）
   # 确保 Ollama 已安装并运行
   OPENAI_API_KEY=
   OLLAMA_BASE_URL=http://host.docker.internal:11434
   OLLAMA_MODEL=mxbai-embed-large

   # 方式二：使用 OpenAI API
   OPENAI_API_KEY=your-api-key-here
   ```

   如果使用 Ollama，请先在本地安装并启动：
   ```bash
   # 安装 Ollama
   curl -fsSL https://ollama.com/install.sh | sh

   # 拉取 Embedding 模型
   ollama pull mxbai-embed-large

   # 拉取 LLM 模型（可选，用于本地回答生成）
   ollama pull llama3.2
   ```

3. **启动服务**

   ```bash
   docker-compose up --build
   ```

4. **访问应用**

   打开浏览器访问 http://localhost

## 使用方法

### 1. 上传文档

1. 点击顶部导航栏「文档管理」
2. 点击上传区域，选择 PDF 或 TXT 文件
3. 等待上传完成，文档将自动处理并生成向量

### 2. 提问

1. 点击顶部导航栏「问答」
2. 选择要查询的文档
3. 输入问题并点击发送
4. 等待 AI 生成回答

### 3. 查看历史

1. 点击顶部导航栏「历史记录」
2. 点击任意对话查看详情

### 4. 删除文档

1. 点击顶部导航栏「文档管理」
2. 点击对应文档的「删除」按钮

### 5. 设置模型

1. 点击顶部导航栏「设置」
2. 填写以下配置：
   - **API Key**：你的 API 密钥（留空则不更改）
   - **Base URL**：API 端点地址（如使用阿里云：https://dashscope.aliyuncs.com/compatible-mode/v1）
   - **聊天模型**：用于回答的 LLM 模型名称（如 qwen3.5-plus）
   - **向量模型**：用于 Embedding 的模型名称（如 qwen3-vl-embedding）
3. 点击「保存」

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/upload` | POST | 上传文档 |
| `/api/documents` | GET | 获取文档列表 |
| `/api/documents/{id}` | DELETE | 删除文档 |
| `/api/chat` | POST | 问答（非流式） |
| `/api/chat/stream` | POST | 问答（流式） |
| `/api/history` | GET | 获取对话历史 |
| `/api/history/{id}` | GET | 获取对话详情 |
| `/api/settings` | GET | 获取当前设置 |
| `/api/settings` | POST | 更新设置 |

## 项目结构

```
rag-app/
├── backend/
│   ├── main.py              # FastAPI 主入口
│   ├── routers/             # API 路由
│   │   ├── upload.py
│   │   ├── chat.py
│   │   ├── history.py
│   │   └── settings.py
│   ├── services/            # 业务逻辑
│   │   ├── db.py
│   │   └── rag.py
│   └── requirements.txt
├── frontend/                # React 前端
│   ├── src/
│   │   ├── components/
│   │   │   └── Settings.jsx   # 设置弹窗组件
│   │   ├── pages/
│   │   │   ├── Chat.jsx
│   │   │   ├── Documents.jsx
│   │   │   └── History.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── nginx.conf               # Nginx 配置
├── Dockerfile.backend       # 后端 Dockerfile
├── Dockerfile.frontend      # 前端 Dockerfile
├── docker-compose.yml       # Docker Compose 配置
├── .env                     # 环境变量
└── README.md
```

## 常见问题

### 1. Ollama 无法连接

如果使用 Ollama 确保：
- Ollama 服务正在运行
- 主机端口 11434 可访问
- Docker 容器可以访问宿主机

Windows/Mac 使用 `host.docker.internal` 访问宿主机
Linux 可能需要配置网络

### 2. 上传文件失败

- 检查文件格式是否支持（PDF、TXT）
- 检查文件大小是否过大
- 检查 Docker 容器是否有写入权限

### 3. 问答没有返回结果

- 确认文档已上传成功
- 检查 Embedding 模型是否正常工作
- 尝试使用英文问题测试


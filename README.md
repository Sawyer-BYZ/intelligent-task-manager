# Intelligent Task Manager（AI/LLM 方向）

这是一个轻量级的任务管理系统，包含：
- ✅ 基础 CRUD（增删改查）
- ✅ SQLite 持久化存储
- ✅ AI/LLM 能力（基于通义千问 Qwen 的 OpenAI 兼容接口）
  - 自然语言创建任务（解析 title/priority/tags/due_at 等）
  - 任务拆解（breakdown）
  - 任务汇总（summary）
  - 语义搜索 / 相似任务推荐（smart_search / similar）

---

角色方向（Role Track）
AI / LLM Developer Track

---

技术栈（Tech Stack）
- 语言：Python
- Web 框架：FastAPI + Uvicorn
- 数据库：SQLite（SQLAlchemy）
- 配置：python-dotenv（.env）
- 大模型：通义千问 Qwen（DashScope OpenAI-compatible API）

功能清单（Features）

一、题目要求的基础能力（必做）
- [x] Task CRUD：创建/查询/更新/删除
- [x] Task 字段：
  - `id`（唯一标识）
  - `title`（必填）
  - `description`（可选）
  - `status`：`pending | in_progress | completed`
  - `priority`：`low | medium | high`
  - `tags`：字符串数组（可选）
  - `created_at / updated_at` 时间戳
  - `due_at`（扩展字段，用于自然语言时间解析）
- [x] 数据持久化：SQLite（tasks.db）
- [x] 输入校验 + 基础错误处理
- [x] 文档与可测试接口：Swagger `/docs`

二、AI/LLM 加分能力（AI 方向）
- [x] 自然语言创建任务：`POST /tasks/nl`
  - 示例：`"明天下午3点提醒我买菜，优先级高，标签：生活"`
- [x] 任务拆解：`POST /tasks/{id}/breakdown`
- [x] 任务汇总：`GET /tasks/summary`
- [x] 语义搜索：`GET /tasks/smart_search`
- [x] 相似任务：`GET /tasks/{id}/similar`

---

项目结构（Project Structure）
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
└── src/
├── main.py      # FastAPI 路由入口
├── db.py        # 数据库连接/Session
├── models.py    # ORM 模型
├── schemas.py   # Pydantic Schema
├── crud.py      # CRUD 逻辑
└── ai.py        # AI/LLM 能力（Qwen + fallback）

---

运行与部署
1）环境要求
- Python更稳定）
- 已安装 pip

---

2）安装依赖
在项目根目录执行：
pip install -r requirements.txt

---

3）配置通义千问（Qwen / DashScope）
本项目通过 .env 读取 API Key
3.1 生成 .env
cp .env.example .env
编辑 .env，填写你API Key：
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx

3.2 base_url（国际站 / 国内站）
Qwen 使用 DashScope 的 OpenAI 兼容接口，不同地域 base_url 不同：
	•	国内/北京：https://dashscope.aliyuncs.com/compatible-mode/v1

---

4）启动服务
在项目根目录运行：
uvicorn src.main:app --reload
启动成功后访问：
	•Swagger 文档与调试：http://127.0.0.1:8000/docs
	•健康检查：http://127.0.0.1:8000/health

---

CRUD 接口
1）创建任务
POST /tasks
请求示例：
{
  "title": "Write report",
  "description": "finish by tonight",
  "status": "pending",
  "priority": "high",
  "tags": ["work"],
  "due_at": null
}
2）查询任务列表
GET /tasks?skip=0&limit=50
3）查询单个任务
GET /tasks/{task_id}
示例：
	•/tasks/1
4）更新任务（局部更新）
PATCH /tasks/{task_id}
示例：
{
  "status": "in_progress",
  "priority": "medium",
  "tags": ["work", "urgent"]
}
5）删除任务
DELETE /tasks/{task_id}

---

AI/LLM 接口（AI Track）
1）自然语言创建任务
POST /tasks/nl
请求示例：
{"text":"明天下午3点提醒我买菜，优先级高，标签：生活"}
2）任务拆解（breakdown）
POST /tasks/{task_id}/breakdown
返回示例：
{
  "task_id": 1,
  "subtasks": [
    {"title":"xxx - step 1", "description": null},
    {"title":"xxx - step 2", "description": null}
  ]
}
3）任务汇总（summary）
GET /tasks/summary
返回示例：
{
  "summary": "Total tasks: 8\nStatus: pending=6, in_progress=1, completed=1\nPriority: low=1, medium=5, high=2"
}
4）语义搜索（smart_search）
GET /tasks/smart_search?query=明天生活提醒&k=5
返回：
	•task_ids：相关任务 id（按相关度排序）
	•tasks：对应任务详情（便于演示）
5）相似任务推荐（similar）
GET /tasks/{task_id}/similar?k=5
返回：
	•similar_task_ids
	•tasks
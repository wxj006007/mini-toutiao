# Mini Toutiao

一个基于 FastAPI + Vue.js 3 开发的仿今日头条新闻应用

---

## 功能特性

- **新闻浏览** - 分类展示新闻列表，支持点击查看详情
- **新闻搜索** - 支持关键词搜索新闻内容
- **收藏功能** - 用户可以收藏喜欢的新闻
- **浏览历史** - 自动记录用户浏览历史
- **用户系统** - 完整的用户注册、登录、个人中心
- **AI 对话** - 集成 AI 聊天功能
- **多语言支持** - 支持中英文切换
- **主题切换** - 支持暗黑/明亮模式
- **限流保护** - 后端接口限流，防止恶意请求

## 技术栈

### 后端 (Backend)

| 技术 | 说明 |
|------|------|
| [FastAPI](https://fastapi.tiangolo.com/) | 高性能 Python Web 框架 |
| [SQLAlchemy](https://www.sqlalchemy.org/) | ORM 数据库工具 |
| [JWT](https://jwt.io/) | 用户认证 |
| [Redis](https://redis.io/) | 缓存与限流 |
| [Celery](https://docs.celeryq.dev/) | 异步任务队列 |

### 前端 (Frontend)

| 技术 | 说明 |
|------|------|
| [Vue.js 3](https://vuejs.org/) | 渐进式 JavaScript 框架 |
| [Vite](https://vitejs.dev/) | 前端构建工具 |
| [Pinia](https://pinia.vuejs.org/) | 状态管理 |
| [Vue Router](https://router.vuejs.org/) | 路由管理 |
| [Vant](https://vant-ui.github.io/vant/) | 移动端 UI 组件库 |
| [Vue I18n](https://vue-i18n.intlify.dev/) | 多语言支持 |

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+
- Redis

### 安装步骤

#### 1. 克隆项目

```bash
git clone https://github.com/yourusername/mini-toutiao.git
cd mini-toutiao
```

#### 2. 后端配置

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
# 复制 .env.example 为 .env 并修改配置
cp .env.example .env

# 启动服务
uvicorn main:app --reload
```

后端服务默认运行在 `http://localhost:8000`

#### 3. 前端配置

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务默认运行在 `http://localhost:5173`

## 项目结构

```
mini-toutiao/
├── backend/                 # 后端代码
│   ├── config/             # 配置文件
│   ├── crud/               # 数据库 CRUD 操作
│   ├── middleware/         # 中间件
│   ├── models/             # 数据模型
│   ├── routers/            # API 路由
│   ├── schemas/            # Pydantic 模型
│   ├── utils/              # 工具函数
│   └── main.py             # 应用入口
│
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── components/     # 组件
│   │   ├── config/         # 配置文件
│   │   ├── i18n/           # 国际化
│   │   ├── router/         # 路由配置
│   │   ├── store/          # Pinia 状态管理
│   │   ├── views/          # 页面视图
│   │   ├── App.vue
│   │   └── main.js
│   ├── index.html
│   └── package.json
│
└── README.md
```

## API 接口

### 用户相关

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/users/register` | 用户注册 |
| POST | `/users/login` | 用户登录 |
| GET | `/users/me` | 获取当前用户信息 |
| PUT | `/users/profile` | 更新用户信息 |

### 新闻相关

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/news` | 获取新闻列表 |
| GET | `/news/{id}` | 获取新闻详情 |
| GET | `/news/category/{category}` | 按分类获取新闻 |
| GET | `/news/search` | 搜索新闻 |

### 收藏相关

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/favorite` | 获取收藏列表 |
| POST | `/favorite` | 添加收藏 |
| DELETE | `/favorite/{id}` | 取消收藏 |

### 历史相关

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/history` | 获取浏览历史 |
| DELETE | `/history/{id}` | 删除单条历史 |
| DELETE | `/history` | 清空历史 |

## 页面预览

| 页面 | 描述 |
|------|------|
| 首页 | 新闻列表展示，支持分类切换 |
| 新闻详情 | 富文本内容展示 |
| 收藏 | 用户收藏的新闻列表 |
| 历史 | 浏览历史记录 |
| 我的 | 个人中心，设置入口 |
| AI 对话 | 智能聊天界面 |

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建你的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交你的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开一个 Pull Request

## 开源协议

本项目基于 [MIT](LICENSE) 协议开源。

## 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 优秀的 Python Web 框架
- [Vue.js](https://vuejs.org/) - 渐进式 JavaScript 框架
- [Vant](https://vant-ui.github.io/vant/) - 轻量、可靠的移动端组件库

---

Made by [Your Name](https://github.com/yourusername)

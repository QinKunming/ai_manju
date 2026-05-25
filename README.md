# AI漫剧工坊 (AI Manga Drama)

AI全自动漫剧生成应用 - 输入一个主题，AI自动规划故事、生成分镜、生成视频并完成拼接。

## 目录

- [项目概述](#项目概述)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [部署指南](#部署指南)
- [使用指南](#使用指南)
- [API接口文档](#api接口文档)
- [配置说明](#配置说明)
- [技术栈](#技术栈)

---

## 项目概述

AI漫剧工坊是一个端到端的视频生成平台，用户输入一个主题（如"一个小男孩离家出走后经历各种遭遇又回到家中"），系统自动：

1. 使用LLM生成故事脚本（角色、场景、分镜）
2. 为每个角色生成视觉锚点(Visual Anchor)确保一致性
3. 使用图生视频(i2v)技术生成视频片段
4. 使用TTS生成对话配音
5. 自动拼接视频、添加字幕、混合BGM

---

## 功能特性

- **智能故事规划**: 输入主题，AI自动生成完整故事大纲、角色描述、场景设置
- **角色一致性**: Visual Anchor技术 + 图生视频(i2v)确保角色跨镜头一致性
- **场景一致性**: 场景视觉锚点确保背景跨镜头一致性
- **自动视频生成**: 支持火山引擎(Seedance)、即梦、可灵等多种视频生成API
- **语音合成**: 阿里云TTS生成对话和旁白配音
- **智能转场**: 确保分镜间转场自然衔接
- **自动拼接**: FFmpeg完成视频拼接、字幕合成、音视频混合

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         前端 (Vue 3)                            │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐           │
│  │ 主题输入 │→ │ 故事预览 │→ │视频生成 │→ │ 最终视频 │           │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘           │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                         后端 (FastAPI)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ Story Planner │→ │ Shot Gen    │→ │Video Composer│           │
│  │   (LLM)      │  │  (i2v)      │  │  (FFmpeg)    │           │
│  └──────────────┘  └──────────────┘  └──────────────┘           │
│         │                │                │                        │
│         ▼                ▼                ▼                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │   TTS        │  │ VolcEngine   │  │   BGM       │           │
│  │  (Aliyun)    │  │ (i2v)        │  │  (Mock)     │           │
│  └──────────────┘  └──────────────┘  └──────────────┘           │
└─────────────────────────────────────────────────────────────────┘
```

### 视频生成流程

```
1. 故事规划 → 生成角色参考图（基于visual_anchor）
                         ↓
2. 分镜1首帧 → 图生图(基于参考图) → 首帧1
                         ↓
3. 分镜1视频 → 图生视频(基于首帧1) → 视频1
                         ↓
4. 分镜2首帧 → 图生图(基于参考图) → 首帧2
                         ↓
5. 分镜2视频 → 图生视频(基于首帧2) → 视频2
                         ↓
                        ...
                         ↓
6. 视频拼接 → FFmpeg按shot顺序拼接
                         ↓
7. 音频混合 → TTS音频 + BGM混合
                         ↓
8. 字幕烧录 → SRT字幕烧录到视频
                         ↓
9. 最终视频 → 输出到 temp/videos/
```

---

## 项目结构

```
ai_manga_drama/
├── backend/                         # Python FastAPI 后端
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/            # API路由
│   │   │       ├── story.py        # 故事相关API
│   │   │       ├── video.py        # 视频生成API
│   │   │       ├── tts.py          # TTS相关API
│   │   │       └── compose.py      # 合成相关API
│   │   ├── core/
│   │   │   ├── config.py          # 配置管理
│   │   │   ├── llm.py             # LLM客户端
│   │   │   └── video_factory.py  # 视频提供商工厂
│   │   ├── services/
│   │   │   ├── story_planner.py   # 故事规划服务
│   │   │   ├── shot_generator.py  # 分镜生成服务
│   │   │   ├── video_composer.py  # 视频合成服务
│   │   │   ├── tts_service.py    # TTS服务
│   │   │   ├── subtitle_service.py # 字幕服务
│   │   │   └── bgm_service.py    # BGM服务
│   │   └── main.py                # FastAPI入口
│   ├── temp/                      # 临时文件
│   │   ├── stories/              # 故事缓存
│   │   ├── videos/               # 输出视频
│   │   └── manga_drama/          # 合成素材
│   ├── .env                      # 环境配置
│   ├── .env.example              # 配置示例
│   └── requirements.txt          # Python依赖
│
├── frontend/                       # Vue 3 前端
│   ├── src/
│   │   ├── api/                 # API调用
│   │   ├── components/          # Vue组件
│   │   ├── stores/              # Pinia状态管理
│   │   ├── types/               # TypeScript类型
│   │   ├── App.vue              # 主应用
│   │   └── main.ts              # 入口文件
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
│
├── shared/                        # 共享类型定义
├── docker-compose.yml             # Docker编排
└── README.md
```

---

## 快速开始（一般自己用的话用这个方式足以，商用才用到后面的部署指南）

### 环境要求

- Python 3.10+
- Node.js 18+
- FFmpeg
- API密钥（LLM、视频生成、TTS）

### 1. 克隆项目

```bash
git clone <repository_url>
cd ai_manga_drama
```

### 2. 配置与启动后端

```bash
cd backend

# 复制配置示例
copy .env.example .env

# 编辑.env配置API密钥
notepad .env

# 安装Python依赖
pip install -r requirements.txt

# 启动FastAPI
python -m uvicorn app.main:app --port 8000
```

### 3. 配置与启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 4. 访问应用

打开浏览器访问 `http://localhost:5173`

---

## 部署指南

### Docker部署（推荐）

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 手动部署

#### 后端部署

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑.env填入API密钥

# 使用 systemd 服务（Linux）
sudo cp ai_manga_drama.service /etc/systemd/system/
sudo systemctl enable ai_manga_drama
sudo systemctl start ai_manga_drama
```

#### 前端部署

```bash
cd frontend

# 安装依赖
npm install

# 构建生产版本
npm run build

# 输出在 dist/ 目录，可部署到 Nginx 等Web服务器
```

#### Nginx配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/ai_manga_drama/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # API代理
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 使用指南

### 1. 输入主题

在首页输入框中输入故事主题，例如：
- "一个小男孩离家出走后经历各种遭遇又回到家中"
- "两个性格迥异的室友从争吵到和解"
- "一位老人回忆年轻时的冒险"

### 2. 配置参数（可选）

- **时长**: 故事时长，默认180秒（3分钟）
- **风格**: 视觉风格，默认"二次元动漫"

### 3. 生成故事

点击"生成故事"按钮，系统会自动：
1. 调用LLM生成故事脚本
2. 显示生成的角色、场景、分镜信息

### 4. 预览和编辑

- 预览生成的故事内容
- 可以编辑分镜内容（对话、旁白等）
- 确认后进入视频生成

### 5. 生成视频

点击"生成视频"按钮，系统会自动：
1. 生成角色参考图
2. 为每个分镜生成首帧
3. 基于首帧生成视频片段
4. 生成TTS配音
5. 拼接视频、混合音频、添加字幕

### 6. 查看和下载

- 在视频列表中查看生成的视频
- 点击下载获取最终视频文件

---

## API接口文档

### 故事接口

#### POST /api/story/plan
生成故事脚本

**参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| theme | string | 是 | 故事主题 |
| style | string | 否 | 视觉风格，默认"二次元动漫" |
| duration | int | 否 | 时长（秒），默认180 |

**响应:**
```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "title": "故事标题",
    "characters": [...],
    "scenes": [...],
    "shots": [...]
  }
}
```

#### GET /api/story/{story_id}
获取故事详情

#### GET /api/story/
列出所有故事

### 视频接口

#### POST /api/video/generate
启动视频生成任务

**参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| story_id | string | 是 | 故事ID |
| provider | string | 否 | 视频提供商，默认使用配置 |

**响应:**
```json
{
  "success": true,
  "data": {
    "id": "task_uuid",
    "status": "running"
  }
}
```

#### GET /api/video/task/{task_id}
查询任务状态

#### GET /api/video/download/{story_id}
下载最终视频

### TTS接口

#### POST /api/tts/synthesize
语音合成

**参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 要合成的文本 |
| voice_id | string | 否 | 声音ID，默认使用配置 |

---

## 配置说明

### 后端配置 (.env)

```ini
# ====================
# LLM 配置
# ====================
LLM_PROVIDER=openai-compatible
LLM_API_KEY=your_api_key
LLM_MODEL=model_id
LLM_BASE_URL=你的plan对应的url

# ====================
# 视频提供商配置
# ====================
VIDEO_PROVIDER=volcengine
VOLCENGINE_VIDEO_API_KEY=your_volcengine_api_key
VOLCENGINE_VIDEO_MODEL_ID=doubao-seedance-1-5-pro-251215
VOLCENGINE_IMAGE_MODEL_ID=doubao-seedream-5-0-260128

# 或使用其他提供商：
# VIDEO_PROVIDER=jimeng
# JIMENG_API_KEY=your_jimeng_key
# JIMENG_API_SECRET=your_jimeng_secret

# 或：
# VIDEO_PROVIDER=kling
# KLING_API_KEY=your_kling_key

# ====================
# TTS 配置
# ====================
TTS_PROVIDER=aliyun
ALIYUN_TTS_API_KEY=your_aliyun_tts_key
ALIYUN_TTS_MODEL=qwen3-tts-flash
ALIYUN_TTS_VOICE=Cherry

# ====================
# 存储路径
# ====================
VIDEO_OUTPUT_DIR=./temp/videos
TEMP_DIR=./temp/manga_drama

# ====================
# FFmpeg
# ====================
FFMPEG_PATH=ffmpeg
```

### Mock模式

用于本地测试，不消耗API配额：

```ini
VIDEO_PROVIDER=mock
TTS_PROVIDER=mock
```

### 前端配置

前端无需额外配置，API地址在 `vite.config.ts` 中配置：

```typescript
// vite.config.ts
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

---

## 技术栈

### 前端
- **框架**: Vue 3 (Composition API)
- **构建工具**: Vite
- **语言**: TypeScript
- **UI框架**: Element Plus
- **状态管理**: Pinia
- **样式**: TailwindCSS

### 后端
- **框架**: FastAPI
- **语言**: Python 3.10+
- **任务队列**: 异步任务 (BackgroundTasks)
- **数据验证**: Pydantic

### 外部服务
- **LLM**: 智谱GLM / OpenAI / Anthropic Claude
- **视频生成**: 火山引擎(Seedance) / 即梦 / 可灵
- **TTS**: 阿里云百炼
- **视频处理**: FFmpeg

### 基础设施
- **容器化**: Docker + Docker Compose
- **Web服务器**: Nginx (生产环境)

---

## 常见问题

### 1. 视频生成失败
- 检查API密钥是否配置正确
- 确认API额度是否充足
- 查看后端日志获取详细错误信息

### 2. 视频拼接失败
- 确保FFmpeg已安装并添加到PATH
- 检查temp/manga_drama目录下的视频文件是否完整

### 3. TTS无法生成
- 确认阿里云API密钥正确
- 检查网络连接

### 4. 角色一致性差
- Visual Anchor描述是否足够详细
- 考虑使用更强大的视频生成模型

---

## 开发指南

### 添加新的视频提供商

1. 在 `backend/app/core/video_factory.py` 中创建新的Provider类
2. 实现 `generate()`, `get_status()`, `download()` 方法
3. 在 `VideoProviderFactory.PROVIDERS` 中注册
4. 在 `.env` 中添加配置项

示例：
```python
class NewProvider(VideoProvider):
    async def generate(self, prompt: str, duration: int = 5, **kwargs) -> VideoResult:
        # 实现视频生成逻辑
        pass

    async def get_status(self, task_id: str) -> VideoResult:
        # 实现状态查询
        pass

    async def download(self, task_id: str) -> bytes:
        # 实现视频下载
        pass
```

### 本地测试

```bash
# 后端测试视频合成
cd backend
python test_compose.py
```

---

## License

MIT

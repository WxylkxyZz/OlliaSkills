<div align="center">

# 🎨 gen-image

**为纯文本/多模态模型补充生图能力的 Agent Skill**

把生图需求转成结构化英文视觉提示词，调用 **Ollia Grok Imagine**（OpenAI 兼容）
一键生成图片并下载到本地。兼容 **Claude Code · OpenAI Codex · WorkBuddy**。

</div>

---

## ✨ 特性

| 特性 | 说明 |
|---|---|
| **零依赖** | 仅需 `Python 3.9+`，使用标准库 `urllib`，无需 pip 安装 |
| **无需代理** | 直接访问 `metapi.ollia.top` |
| **自动重试** | 生成与下载均内置 3 次退避重试，应对服务商/CDN 间歇性断连 |
| **多张生成** | `--n` 一次生成多张 |
| **环境变量配置** | key / baseurl / model 全部从环境变量读取，脚本内不硬编码任何敏感信息 |

---

## 🚀 快速开始

```bash
# 基础生图（默认保存到当前执行目录 images/ 下）
python scripts/gen_image.py "A red apple on a wooden table"

# 指定输出目录和文件名前缀
python scripts/gen_image.py "a cozy reading corner" --out "D:\ClaudeCode_project\TEMP\images" --prefix chapter3

# 一次生成多张
python scripts/gen_image.py "a futuristic city skyline" --n 2
```

图片默认保存到当前执行目录下的 `images/` 文件夹。

---

## ⚙️ 配置

baseurl / key / model **全部从环境变量读取**：

| 环境变量 | 作用 | 必填 |
|---|---|---|
| `GEN_IMAGE_BASE_URL` | API 根地址 | ✅ |
| `GEN_IMAGE_KEY` | API Key | ✅ |
| `GEN_IMAGE_MODEL` | 模型 ID | ✅ |

```bash
# Windows（或放入系统环境变量）
set GEN_IMAGE_BASE_URL=https://...
set GEN_IMAGE_KEY=your-key
set GEN_IMAGE_MODEL=your-model
```

> 这三个变量已在当前 Windows 系统环境变量中配置，脚本开箱即用。换机器时记得先设置。

---

## 📋 参数说明

| 参数 | 说明 | 默认 |
|---|---|---|
| `prompt` | 英文视觉提示词（必填，位置参数） | — |
| `--out` | 输出目录 | 当前执行目录 `images/` |
| `--prefix` | 文件名前缀 | `img` |
| `--n` | 生成张数 | `1` |

---

## 🔌 API 说明

调用 **OpenAI 兼容** 的图片生成接口，底层请求格式：

### 生成请求

```
POST {baseurl}/v1/images/generations
```

**请求头：**
```http
Authorization: Bearer {key}
Content-Type: application/json
User-Agent: Mozilla/5.0 (...) Chrome/120.0 Safari/537.36
```

> **注意：必须携带浏览器 User-Agent**，否则会被 Cloudflare 拦截返回 HTTP 403（error 1010）。

**请求体（JSON）：**
```json
{
  "model": "$GEN_IMAGE_MODEL",
  "prompt": "A cute orange tabby cat sitting on a windowsill, warm sunlight",
  "n": 1
}
```

**成功响应（JSON）：**
```json
{
  "data": [
    { "mime_type": "image/jpeg", "url": "https://<cdn>/xxx.jpg" }
  ]
}
```

脚本遍历 `data[]` 取每个 `url` 字段下载到本地。

### 错误处理

| 情况 | 处理 |
|---|---|
| HTTP 400 / 401 / 403 / 404 | 业务性错误，重试无意义，直接退出 |
| HTTP 000 / 网络异常 / 超时 | 视为间歇性断连，重试（最多 3 次，退避 4s/8s） |
| 响应无 `data[].url` | 报错退出 |
| 下载文件为空 | 删除空文件并报错退出（下载同样带 3 次重试） |

---

## 🧠 工作流程

1. **理解需求**：确认画面主体、风格、构图（如不明确，先简要询问）。
2. **优化提示词**：把需求改写为**英文**、结构化、含风格/光线/构图关键词的视觉描述。
3. **调用脚本**：运行上面的 Python 命令，传入英文提示词。
4. **汇报结果**：脚本打印保存路径，向用户展示生成的图片位置。

---

## 📁 项目结构

```
gen-image/
├── SKILL.md               # Skill 定义（触发条件 + 工作流 + 参数）
├── README.md
└── scripts/
    └── gen_image.py       # 生图脚本（生成 + 下载，含重试）
```

---

## 🔒 隐私

图片生成及下载会经过第三方服务（`metapi.ollia.top` 及图片 CDN），涉及敏感内容时先征求用户确认。

## 📄 License

MIT
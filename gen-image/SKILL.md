---
name: gen-image
description: >
  当会话中需要插图、生图、配图、画一张图、生成图片、image、illustration、
  thumbnail、封面图等需求时使用。调用 Ollia Grok Imagine 生图 API（OpenAI 兼容）
  生成图片。提示词由主模型先优化为英文视觉描述，再调用本地 Python 脚本生成，
  图片默认保存到当前执行会话根目录下的 images/ 文件夹。
---

# Gen Image Skill

极简生图 skill：把用户的中文/英文生图需求转换为结构化英文视觉提示词，调用
（`$GEN_IMAGE_MODEL`）模型生成图片并下载到本地。

## 需求触发

当用户表达以下意图时，应自动调用本 skill：
- 插图 / 配图 / 封面图 / 缩略图 / thumbnail
- 生图 / 画一张图 / 帮我生成图片 / 出一张图
- image / illustration / generate an image
- 需要视觉素材、配文配图、示意图、概念图

## 使用环境

- 需要系统已安装 **Python 3.9+**（使用标准库 `urllib`，无需额外依赖）
- 无需任何网络代理（直接访问 `metapi.ollia.top`）

## 使用入口

在 skill 目录或任意目录执行：

```bash
# 基础生图（默认保存到当前执行目录 images/ 下）
python "D:\OlliaSkills\gen-image\scripts\gen_image.py" "A red apple on a wooden table"

# 指定输出目录和文件名前缀
python "D:\OlliaSkills\gen-image\scripts\gen_image.py" "a cozy reading corner" --out "D:\ClaudeCode_project\TEMP\images" --prefix chapter3

# 一次生成多张
python "D:\OlliaSkills\gen-image\scripts\gen_image.py" "a futuristic city skyline" --n 2
```

> 若脚本所在目录已加入 `PATH`，也可直接 `python gen_image.py ...`。

## 参数说明

| 参数 | 说明 | 默认 |
|------|------|------|
| `prompt` | 英文视觉提示词（必填，位置参数） | — |
| `--out` | 输出目录 | 当前执行目录 `images/` |
| `--prefix` | 文件名前缀 | `img` |
| `--n` | 生成张数 | `1` |

## 配置说明

baseurl / key / model **全部从环境变量读取**，脚本内不硬编码任何敏感信息：

| 环境变量 | 作用 |
|----------|------|
| `GEN_IMAGE_BASE_URL` | API 根地址（必填） |
| `GEN_IMAGE_KEY` | API Key（必填） |
| `GEN_IMAGE_MODEL` | 模型 ID（必填） |

> 这三个变量已在 Windows 系统环境变量中配置，脚本开箱即用。若在别的机器使用，需先设置这三个环境变量。

## API 说明（底层请求格式）

本 skill 调用的是 **OpenAI 兼容** 的图片生成接口，底层请求如下：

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

> 注意：必须携带浏览器 User-Agent，否则会被 Cloudflare 拦截返回 HTTP 403（error 1010）。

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
    {
      "mime_type": "image/jpeg",
      "url": "https://<cdn>/xxx.jpg"
    }
  ]
}
```

脚本会遍历 `data[]` 取每个 `url` 字段进行下载。

### 图片下载

生成图片的 `url` 指向第三方 CDN，直接 `GET` 该 URL 即可下载二进制内容。

### 错误处理

脚本内置 3 次重试（退避间隔 4s / 8s），应对服务商间歇性断连：

| 情况 | 处理 |
|------|------|
| HTTP 400 / 401 / 403 / 404 | 业务性错误，重试无意义，直接退出 |
| HTTP 000 / 网络异常 / 超时 | 视为间歇性断连，重试（最多 3 次） |
| 响应无 `data[].url` | 报错退出 |
| 下载文件为空 | 删除空文件并报错退出 |

## 工作流程

1. **理解需求**：确认画面主体、风格、构图（如不明确，先简要询问）。
2. **优化提示词**：把需求改写为**英文**、结构化、含风格/光线/构图关键词的视觉描述。
3. **调用脚本**：运行上面的 Python 命令，传入英文提示词。
4. **汇报结果**：脚本会打印保存路径，向用户展示生成的图片位置。

## 隐私

图片生成及下载会经过第三方服务（`metapi.ollia.top` 及图片 CDN），涉及敏感内容时先征求用户确认。
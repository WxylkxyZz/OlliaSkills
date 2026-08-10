<div align="center">

# 🛠️ OlliaSkills

**Anthropic Agent Skills 合集 — 为纯文本推理模型补足视觉与生图能力**

一套即插即用的 Agent Skills，让不支持视觉输入的大语言模型也能读图、OCR、解析文档、生成图片。
兼容 **Claude Code · OpenAI Codex · WorkBuddy**。

</div>

---

## 📦 包含的 Skills

| Skill | 作用 | 目录 | 依赖 |
|---|---|---|---|
| **ds-vision-skill** | 视觉网关：读图 / OCR / 文档解析，统一转成文本或 JSON | `ds-vision-skill/` | Python 3.9+ 及 `requests` |
| **gen-image** | 调用 OpenAI 兼容接口一键生成图片 | `gen-image/` | Python 3.9+（仅标准库） |

两个 Skill 相互独立，无共享代码，可单独复制到任意 Agent 的 `skills/` 目录使用（`SKILL.md` 的 frontmatter 会被自动识别）。

---

## 👁️ ds-vision-skill

**它不自带视觉模型，而是"视觉网关"：** 把图片、截图、PDF、扫描件统一转成文本或结构化 JSON，再交回主模型继续推理。按文件类型 + 提示词自动路由，任一通道失败自动切换到下一通道。

### 快速开始

```bash
cd ds-vision-skill
cp .env.example .env   # 填入密钥

python scripts/run.py --status                          # 预检通道可用性
python scripts/run.py <文件> --prompt "分析" --json       # 自动路由
python scripts/run.py <图片> --intent ocr --json          # 指定 OCR
python scripts/run.py <PDF> --intent document --json      # 文档解析
```

### 通道与降级链

| 任务 | 通道 | 环境变量 |
|---|---|---|
| 图像理解 | `glm`（`GLM-4V-Flash`） | `GLM_API_KEY` |
| 复杂视觉推理（图表/数学/UI） | `glm-thinking`（`glm-4.1v-thinking-flash`） | `GLM_API_KEY` |
| 自定义中转 | `custom`（OpenAI 兼容） | `VISION_CUSTOM_BASE_URL` / `_API_KEY` / `_MODEL` |
| 云端 OCR | `baidu-ocr` | `BAIDU_API_KEY` + `BAIDU_SECRET_KEY` |
| 文档解析（PDF/论文/报告） | `mineru` | `MINERU_TOKEN` |

降级链：视觉 `glm → glm-thinking → custom`；文档 `mineru vlm → pipeline`（`.html` 强制 `MinerU-HTML`）；OCR `baidu-ocr → GLM 视觉`。遇到 401/403/429 或网络错误直接切换下一通道，不反复重试。

> 完整配置表见 [`ds-vision-skill/references/channels.md`](ds-vision-skill/references/channels.md)。模型可覆盖：`GLM_FAST_MODEL` / `GLM_THINKING_MODEL` / `GLM_BASE_URL`。

### 测试

```bash
cd ds-vision-skill
python -m pytest scripts/tests -q   # 需安装 pytest
```

详见 [`ds-vision-skill/README.md`](ds-vision-skill/README.md)。

---

## 🎨 gen-image

调用 **Ollia Grok Imagine**（OpenAI 兼容）生图 API，把需求转成英文视觉提示词后一键生成图片并下载到本地。

```bash
cd gen-image
python scripts/gen_image.py "A red apple on a wooden table" [--out DIR] [--prefix NAME] [--n 2]
```

需要环境变量 `GEN_IMAGE_BASE_URL` / `GEN_IMAGE_KEY` / `GEN_IMAGE_MODEL`。详见 [`gen-image/README.md`](gen-image/README.md)。

---

## 🚀 安装到 Agent

将对应 skill 目录复制（或 git clone）到目标 Agent 的 skills 目录：

```bash
# Claude Code
mkdir -p ~/.claude/skills
git clone <本仓库> ~/.claude/skills/OlliaSkills   # 或只复制子目录
```

---

## 🔒 隐私与安全

云端通道会把图片/文档发送给对应服务商（智谱、百度、MinerU、图像 CDN）。处理**合同、证件、医疗、财务**等敏感内容时，请在发送前取得用户明确确认。

密钥通过环境变量或各 skill 根目录的 `.env` 注入，`.env` 已被 `.gitignore` 排除，提交时请勿包含真实密钥。

## 📄 License

MIT — 各 skill 自带 `LICENSE`（见 [`ds-vision-skill/LICENSE`](ds-vision-skill/LICENSE)）。
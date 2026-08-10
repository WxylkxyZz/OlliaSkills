#!/usr/bin/env python3
"""gen-image skill 生图脚本。

调用 OpenAI 兼容的图片生成接口。baseurl / key / model 全部从环境变量读取：
  GEN_IMAGE_BASE_URL / GEN_IMAGE_KEY / GEN_IMAGE_MODEL

用法（在 skill 根目录或任意目录）：
  python scripts/gen_image.py "A red apple on a wooden table" [--out DIR] [--prefix NAME] [--n 1]

参数：
  --out     输出目录，默认：当前工作目录下的 images/
  --prefix  文件名前缀，默认：img
  --n       生成张数，默认 1
"""
import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path


def load_config() -> dict:
    """返回 baseurl / key / model，全部从环境变量读取。"""
    return {
        "baseurl": os.environ.get("GEN_IMAGE_BASE_URL"),
        "key": os.environ.get("GEN_IMAGE_KEY"),
        "model": os.environ.get("GEN_IMAGE_MODEL"),
    }


def generate(baseurl: str, key: str, model: str, prompt: str, n: int):
    """调用 /v1/images/generations，返回图片 URL 列表。带重试退避。"""
    url = baseurl.rstrip("/") + "/v1/images/generations"
    body = json.dumps({"model": model, "prompt": prompt, "n": n}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        },
        method="POST",
    )
    last_err = None
    for attempt in range(3):  # 最多重试 3 次，应对 Cloudflare 间歇性断连
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="ignore")[:500]
            last_err = f"HTTP {e.code}: {detail}"
            if e.code in (400, 401, 403, 404):
                # 业务性错误，重试无意义
                print(f"[错误] {last_err}", file=sys.stderr)
                sys.exit(1)
        except Exception as e:
            last_err = str(e)
        if attempt < 2:
            time.sleep(4 * (attempt + 1))
    else:
        print(f"[错误] 请求失败（已重试 3 次）: {last_err}", file=sys.stderr)
        sys.exit(1)

    urls = [item.get("url") for item in data.get("data", []) if item.get("url")]
    if not urls:
        print("[错误] 响应中没有图片 URL", file=sys.stderr)
        sys.exit(1)
    return urls


def download(url: str, out_dir: Path, prefix: str, idx: int) -> Path:
    """下载图片到 out_dir，返回文件路径。带与 generate 一致的重试退避。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(url.split("?")[0]).suffix or ".jpg"
    if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        ext = ".jpg"
    fname = f"{prefix}_{int(time.time())}_{idx}{ext}"
    fpath = out_dir / fname
    req = urllib.request.Request(url, headers={"User-Agent": "gen-image-skill"})
    last_err = None
    for attempt in range(3):  # 最多重试 3 次，应对 CDN 间歇性断连
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, open(fpath, "wb") as f:
                f.write(resp.read())
            break
        except Exception as e:
            last_err = str(e)
            fpath.unlink(missing_ok=True)  # 清理可能残留的半截文件
            if attempt < 2:
                time.sleep(4 * (attempt + 1))
    else:
        print(f"[错误] 下载失败（已重试 3 次）: {last_err}", file=sys.stderr)
        sys.exit(1)
    if fpath.stat().st_size == 0:
        print("[错误] 下载的图片为空文件", file=sys.stderr)
        fpath.unlink(missing_ok=True)
        sys.exit(1)
    return fpath


def main() -> int:
    parser = argparse.ArgumentParser(description="调用生图 API 生成图片")
    parser.add_argument("prompt", help="英文视觉提示词")
    parser.add_argument("--out", default=None, help="输出目录（默认 当前目录/images）")
    parser.add_argument("--prefix", default="img", help="文件名前缀")
    parser.add_argument("--n", type=int, default=1, help="生成张数")
    args = parser.parse_args()

    cfg = load_config()
    if not cfg["baseurl"] or not cfg["key"] or not cfg["model"]:
        print("[错误] 缺少环境变量 GEN_IMAGE_BASE_URL / GEN_IMAGE_KEY / GEN_IMAGE_MODEL", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out) if args.out else Path.cwd() / "images"
    urls = generate(cfg["baseurl"], cfg["key"], cfg["model"], args.prompt, args.n)
    saved = []
    for i, u in enumerate(urls, 1):
        p = download(u, out_dir, args.prefix, i)
        saved.append(str(p))
        print(f"[已生成] {p}")
    print(f"[完成] 共 {len(saved)} 张 -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
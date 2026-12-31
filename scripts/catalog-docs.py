"""Recreate the bilingual action reference and shareable recipes from this build."""

import json
import os
import subprocess
from pathlib import Path

base = Path(__file__).resolve().parents[1]
tools = json.loads((base / "src/catalog.json").read_text())["tools"]
groups = {
    "image": "图片与截图 · Images & screenshots",
    "media": "视频与字幕 · Video & subtitles",
    "sound": "音频 · Audio",
    "doc": "PDF 与办公 · PDF & Office",
    "files": "整理与搜索 · Files & search",
}


def escape(content):
    return content.replace("|", "&#124;").replace("<", "&lt;").replace(">", "&gt;")


lines = [
    "# 本机工具一览 · Local actions",
    "",
    f"共 {len(tools)} 项。右键只显示适合所选文件的项目。可在「右键菜单」中搜索、隐藏或置顶。",
    f"All {len(tools)} actions run locally. The menu filters by file type. Pin or hide commands in Context Menu.",
    "",
    "参数栏留空表示该操作无需参数。示例中的竖线用于分隔多个值。",
    "Blank parameter cells need no input. A vertical bar separates values in multi-part fields.",
    "",
]
for key, title in groups.items():
    rows = [t for t in tools if t["group"] == key]
    lines += [
        "## " + title + " (" + str(len(rows)) + ")",
        "",
        "| 操作 | Action | 参数 / Parameters | ID |",
        "| --- | --- | --- | --- |",
    ]
    for t in rows:
        helptext = "<br>".join(escape(t[name]) for name in ["hint", "hintEN"] if t[name])
        lines.append(
            "| " + " | ".join((escape(t["zh"]), escape(t["en"]), helptext, "`" + t["op"] + "`")) + " |"
        )
    lines += [""]
(base / "docs/actions.md").write_text("\n".join(lines))
exe = Path(os.getenv("RICE_BIN", base / "build/RiceClick.app/Contents/MacOS")) / "RiceClick"
recipes = base / "examples"
recipes.mkdir(exist_ok=True)
slugs = [
    "prepare-images",
    "video-check",
    "sort-pack",
    "review-redactions",
    "scan-ocr",
    "stitch",
    "clean-audio",
    "subtitles",
    "date-archive",
    "folder-check",
]
for lang in ["zh", "en"]:
    items = json.loads(subprocess.check_output([exe, "--examples", "--" + lang]))
    assert len(items) == len(slugs)
    for key, r in zip(slugs, items):
        data = json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        (recipes / (key + "." + lang + ".riceclick")).write_text(data)
print(len(tools), "actions", len(slugs), "recipes in both languages")

"""Small text-only model adapter. Endpoints never get any selected file automatically."""

import json
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
PROFILES = json.loads((HERE / "providers.json").read_text(encoding="utf-8"))
PROTOCOLS = {
    "chat": "OpenAI Chat Completions",
    "response": "OpenAI Responses",
    "claude": "Anthropic Messages",
    "gemini": "Gemini generateContent",
    "azure": "Azure OpenAI Chat",
    "ollama": "Ollama Chat",
}


def endpoint(p):
    base = p["base"].strip().rstrip("/")
    model = p["model"].strip()
    if not re.fullmatch(r"[A-Za-z0-9_:./@+~-]{1,180}", model) or ".." in model:
        raise ValueError("请检查模型 ID / Check model ID")
    if re.search(r"[\\{}%\s\x00-\x1f]", base):
        raise ValueError("请检查地址 / Check URL")
    u = urllib.parse.urlsplit(base)
    if not u.hostname or u.fragment or u.username is not None or u.password is not None or u.port == 0:
        raise ValueError("请输入服务地址 / Check API address")
    local = u.hostname.lower() in ("127.0.0.1", "localhost", "::1")
    if u.scheme != "https" and not (local and u.scheme == "http"):
        raise ValueError("远程 API 仅支持 HTTPS / Remote API requires HTTPS")
    if p["wire"] == "azure":
        if not u.path.endswith("/chat/completions") or (
            u.query and not re.fullmatch(r"api-version=[A-Za-z0-9._-]+", u.query)
        ):
            raise ValueError("Azure 需要完整聊天端点 / Use the full Azure chat endpoint")
        return base, local
    if u.query:
        raise ValueError("地址不能含查询参数 / Remove query parameters")
    tail = {
        "chat": "/chat/completions",
        "response": "/responses",
        "claude": "/messages",
        "gemini": "/models/" + model.removeprefix("models/") + ":generateContent",
        "ollama": "/chat",
    }[p["wire"]]
    return (base if base.endswith(tail) else base + tail), local


def request(p, key, instructions, text):
    url, local = endpoint(p)
    wire = p["wire"]
    if not key and not local:
        raise ValueError("请在「模型与密钥」填写密钥 / Set an API key first")
    if key and not re.fullmatch(r"[\x21-\x7e]{1,4096}", key):
        raise ValueError("请检查密钥 / Check API key")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    data = {"model": p["model"]}
    if wire == "claude":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
        data.update(system=instructions, messages=[{"role": "user", "content": text}], max_tokens=4096)
    elif wire == "gemini":
        headers["x-goog-api-key"] = key
        data = {
            "system_instruction": {"parts": [{"text": instructions}]},
            "contents": [{"role": "user", "parts": [{"text": text}]}],
        }
    elif wire == "response":
        data.update(instructions=instructions, input=text, store=False)
    else:
        data.update(
            messages=[{"role": "system", "content": instructions}, {"role": "user", "content": text}],
            stream=False,
        )
        if wire == "azure":
            headers["api-key"] = key
        if p["name"] == "DeepSeek" and wire == "chat":
            data["thinking"] = {"type": "disabled"}
    if key and wire in ("response", "chat", "ollama"):
        headers["Authorization"] = "Bearer " + key
    return urllib.request.Request(
        url, data=json.dumps(data, ensure_ascii=False).encode(), headers=headers, method="POST"
    )


def decode(wire, reply):
    def texts(parts):
        return "\n".join(v.get("text", "") for v in parts if isinstance(v, dict))

    try:
        if wire == "claude":
            ret = texts(reply["content"])
        elif wire == "gemini":
            ret = texts(reply["candidates"][0]["content"]["parts"])
        elif wire == "response":
            ret = "\n".join(texts(v["content"]) for v in reply["output"] if v["type"] == "message")
        elif wire == "ollama":
            ret = reply["message"]["content"]
        else:
            ret = reply["choices"][0]["message"]["content"]
        ret = (ret if isinstance(ret, str) else texts(ret)).strip()
        if ret:
            return ret
    except (KeyError, IndexError, TypeError, AttributeError):
        pass
    raise ValueError("模型没有返回可用文字 / Check model and protocol")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(p, key, system, text):
    req = request(p, key, system, text)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=75) as response:
            content = response.read(4_000_001)
            if len(content) > 4_000_000:
                raise ValueError("返回内容过大 / Reply too large")
            return decode(p["wire"], json.loads(content))
    except urllib.error.HTTPError as e:
        raise ValueError(
            "HTTP " + str(e.code) + " · 请核对密钥、模型与额度 / Check credentials, model and quota"
        ) from None
    except OSError:
        raise ValueError(
            "连接失败。请检查地址或网络。 / Could not connect. Check address and network."
        ) from None


def step(op, arg=None):
    from catalog import SPECS

    return {"op": op, "arg": SPECS[op]["initial"] if arg is None else str(arg)}


def recipe(steps, sequence=True, name=""):
    return dict(name=name, schema=1, sequence=sequence, steps=steps)


def parse_recipe(value, importing=False):
    from catalog import SPECS

    if not isinstance(value, dict):
        raise ValueError("Invalid action")
    if not set(value) <= ({"name", "schema", "steps", "sequence"} if importing else {"steps", "sequence"}):
        raise ValueError("Invalid recipe fields")
    if value.get("schema", 1) != 1 or type(value.get("sequence", True)) != bool:
        raise ValueError("Invalid recipe version")
    name = value.get("name", "")
    if (
        not isinstance(name, str)
        or not name.isprintable()
        or len(name) > 60
        or importing
        and not name.strip()
    ):
        raise ValueError("请检查动作名称 / Check recipe name")
    steps = value.get("steps")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 12:
        raise ValueError("请选择 1–12 步 / Use 1–12 steps")
    out = []
    for r in steps:
        if (
            not isinstance(r, dict)
            or not set(r) <= {"op", "arg"}
            or not isinstance(r.get("op"), str)
            or r["op"] not in SPECS
        ):
            raise ValueError("不支持的操作 / Unknown action")
        v = r.get("arg", "")
        if type(v) not in (str, int, float) or len(str(v)) > 1500 or not str(v).isprintable():
            raise ValueError("参数无效 / Invalid parameter")
        out.append(step(r["op"], v if v != "" else None))
    return recipe(out, value.get("sequence", True), name)


def local_plan(raw, formats=()):
    from catalog import IMAGE, VIDEO

    s = re.sub(r"\s+", "", unicodedata.normalize("NFKC", raw)).lower().strip("。.!")
    if len(s) > 400 or not s or re.search("不要|不能|不需要|除了|skip|except|without|don't", s):
        return None
    if re.fullmatch(
        r"(?:请)?(?:帮我|给我)?(?:把|将)?(?:这[段个些首]|选中的|所有|批量|全部|直接|视频|声音|音频|音轨|文件|录音|音乐|歌曲|格式|的|mp4|m4a|wav|flac|aac|ogg|mp3|都|qq音乐|酷狗音乐|下载|和|里面)*(?:转码|转换|导出|改|提取|转|另存)?(?:成|为|到)?\.?(?:mp3|wav|flac|m4a)(?:格式|文件|音频)?",
        s,
    ) or re.fullmatch(
        r"(?:convert|extract)(?:this|the|these)?(?:video|audio|files?)?(?:to|as)?(?:mp3|flac|m4a|wav)", s
    ):
        return recipe([step(re.findall("mp3|flac|m4a|wav", s)[-1])])
    aliases = {
        "inspect": "检查音轨 检查媒体参数和音轨 检查视频参数和音轨 检查视频有没有声音 检查媒体参数 检查视频 检查视频参数 检查音频 inspect inspectmedia inspectmediaandaudiotracks checkaudio",
        "srt": "字幕 提取字幕 视频转文字 录音转文字 转文字 生成字幕 生成字幕和文字稿 transcribe srt generatesubtitles",
        "cutout": "去背景 抠图 移除背景 cutout removebackground",
        "mask": "隐私打码 打码 遮挡敏感信息 redact",
        "merge": "合并pdf mergepdf mergepdfs",
        "pdfimages": "图片转pdf 图片合成pdf imagespdf",
        "dupes": "查重 查找重复文件 findduplicates",
        "list": "生成文件清单 另外生成文件清单 清单 文件清单 生成excel文件清单 createafilelist inventory filelist",
        "xlsx": "合并表格 合并excel mergespreadsheets mergeexcel",
        "zip": "打包 zip 打包zip 打包成zip createzip",
        "names": "编号 顺序编号 批量改名 批量重命名 rename",
        "diagnose": "检查黑帧 检测黑帧与静音",
        "private": "清除元数据 去除定位 清除照片元数据 removemetadata",
        "sort": "按类型分类 按类型整理 整理文件夹 sortbytype",
        "sizes": "查看空间占用",
        "denoise": "降噪 录音降噪 denoise",
    }
    if s in ("扫描pdf提取文字", "ocrpdf", "ocrscannedpdf"):
        return recipe([step("pdfpng", "1600"), step("ocr")])
    isvideo = bool(set(VIDEO).intersection(formats))
    byalias = {token: k for k, v in aliases.items() for token in v.split()}
    parts = re.split(r"再|然后|最后|并且|[,、;]", s)
    steps = []
    for part in [q for q in parts if q]:
        if part in byalias:
            steps.append(step(byalias[part]))
            continue
        if part in ("按拍摄日期重命名", "按拍摄日期编号", "按拍摄日编号"):
            steps.append(step("names", "{shot}_{n}"))
            continue
        if part in (
            "识别截图文字",
            "提取文字",
            "提取pdf文字",
            "图片转文字",
            "ocr",
            "extracttext",
            "extractpdftext",
            "识别文字",
        ):
            steps.append(step("ocr" if set(IMAGE).intersection(formats) or part == "ocr" else "extract"))
            continue
        if m := re.fullmatch(
            r"(?:帮我|把|请|将|这些|这个|全部|批量|所有|图像|图片|照片|文件|封面|视频|都|image|images|video)*(?:压缩到|压到|压缩至|压至|压缩|限制在|compress(?:images|video)?to|compress)?(\d{1,5})(kb|k|mb|m)(?:以内|内|以下)?",
            part,
        ):
            if isvideo and not m[2].startswith("m"):
                return None
            steps.append(
                step(
                    "vsize" if isvideo else "compress",
                    int(m[1]) * (1024 if not isvideo and m[2].startswith("m") else 1),
                )
            )
            continue
        if m := re.fullmatch(
            r"(?:把|将|这些|这个|封面|图片|照片|所有|都|统一)*(?:转成|转|转换为|转为|convertto)(jpg|jpeg|png|webp)(?:格式)?",
            part,
        ):
            steps.append(step("jpg" if m[1] == "jpeg" else m[1]))
            continue
        if m := re.fullmatch(r"(?:宽度|宽|width)(?:统一|限制)?(?:到|为)?(\d+)(?:像素|px)?", part):
            if steps and steps[-1]["op"] == "jpg":
                steps.pop()
            elif steps:
                return None
            steps.append(step("jpg", m[1]))
            continue
        return None
    return recipe(steps, sequence="另外" not in s) if 0 < len(steps) <= 12 else None

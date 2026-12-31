"""Shared descriptions. Build catalog.json once, consumed by Swift and Python."""

import json
from pathlib import Path

IMAGE = "jpg jpeg png heic heif webp bmp tif tiff gif avif".split()
VIDEO = "mov mp4 mkv webm m4v avi mpeg mpg flv ts mts m2ts 3gp".split()
AUDIO = "wav mp3 aac m4a flac ogg opus aiff aif caf aifc amr wma oga mka mp2 m4r ac3 eac3 ape wv weba au w64 alac m4b mpga mpa mpc mpc8 tak tta dsf".split()
TABLE = "csv xlsx tsv".split()
PLAIN = "md txt json srt ass log xml yaml yml html css js swift py c cpp ini toml vtt".split()
DOC = PLAIN + TABLE + ["docx", "pdf", "rtf", "doc"]
TYPES = {
    "image": IMAGE,
    "video": VIDEO,
    "audio": AUDIO,
    "media": VIDEO + AUDIO,
    "pdf": ["pdf"],
    "doc": DOC,
    "table": TABLE,
    "text": PLAIN,
    "word": ["docx"],
    "zip": ["zip"],
    "any": [],
}
SPECS = {}


def op(key, group, kind, output, zh, en, icon, argument="", english="", default="", batch=False):
    SPECS[key] = dict(
        op=key,
        group=group,
        kind=kind,
        output=output,
        zh=zh,
        en=en,
        icon=icon,
        hint=argument,
        hintEN=english,
        initial=default,
        batch=batch,
    )


op(
    "compress",
    "image",
    "image",
    "image",
    "压缩到指定大小",
    "Compress to size",
    "arrow.down.right.and.arrow.up.left",
    "上限 KB · JPG，必要时缩小尺寸",
    "KB limit · JPG, may resize",
    "500",
)
op(
    "jpg",
    "image",
    "image",
    "image",
    "转 JPG / 限制宽度",
    "Convert to JPG / Max width",
    "photo",
    "最大宽度，0 保持原尺寸",
    "Maximum width, 0 keeps original",
    "0",
)
op("png", "image", "image", "image", "转 PNG", "Convert to PNG", "photo")
op("webp", "image", "image", "image", "转 WebP", "Convert to WebP", "photo")
op(
    "resize",
    "image",
    "image",
    "image",
    "调整画布 · 等比补边",
    "Fit in canvas",
    "aspectratio",
    "宽×高 | 底色，例 800x800|#FFFFFF",
    "Width x height | color, e.g. 800x800|#FFFFFF",
    "800x800|#FFFFFF",
)
op(
    "crop",
    "image",
    "image",
    "image",
    "居中裁剪",
    "Crop to fill",
    "crop",
    "宽×高（像素）",
    "Width x height in pixels",
    "900x383",
)
op(
    "matte",
    "image",
    "image",
    "image",
    "透明处铺底色",
    "Flatten transparency",
    "paintpalette",
    "背景色 #RRGGBB",
    "Background #RRGGBB",
    "#FFFFFF",
)
op("cutout", "image", "image", "image", "本机抠图 · 透明 PNG", "Isolate foreground", "person.crop.square")
op(
    "portrait",
    "image",
    "image",
    "image",
    "证件照尺寸与换底",
    "Portrait size & background",
    "person.crop.rectangle",
    "宽×高 | 底色。居中裁剪，请核对人脸位置",
    "Width x height | background. Check alignment",
    "295x413|#FFFFFF",
)
op(
    "mark",
    "image",
    "image",
    "image",
    "添加文字水印",
    "Add text watermark",
    "textformat",
    "右下角水印文字",
    "Text at bottom right",
    "RiceClick",
)
op(
    "logo",
    "image",
    "image",
    "image",
    "添加图片水印",
    "Add image watermark",
    "photo.on.rectangle",
    "宽度占比（%），另选水印图",
    "Logo width (%) · select logo separately",
    "18",
)
op(
    "join",
    "image",
    "image",
    "image",
    "拼接长图 / 网格",
    "Stitch images / Grid",
    "square.grid.2x2",
    "纵向、横向或列数 1–8，顺序按预览",
    "vertical, horizontal or 1–8 columns",
    "vertical",
    True,
)
op("palette", "image", "image", "doc", "提取主色与色号", "Extract color palette", "eyedropper")
op(
    "qr",
    "image",
    "any",
    "image",
    "文字生成二维码",
    "Text to QR code",
    "qrcode",
    "内容（不自动打开链接）",
    "Text or URL (never opened)",
    "",
    True,
)
op("readqr", "image", "image", "doc", "读取二维码", "Read QR codes", "viewfinder")
op("private", "image", "image", "image", "清除照片元数据", "Remove photo metadata", "eye.slash")
op(
    "mask",
    "image",
    "image",
    "image",
    "遮挡人脸和敏感文字",
    "Redact faces & sensitive text",
    "person.crop.circle.badge.xmark",
)
op("ocr", "image", "image", "doc", "识别截图文字", "Recognize text (OCR)", "text.viewfinder")
op("ocrtable", "image", "image", "table", "图片表格转 Excel", "Image table to Excel", "tablecells")
op(
    "inspect",
    "media",
    "media",
    "doc",
    "检查媒体参数和音轨",
    "Inspect media & audio tracks",
    "waveform",
    batch=True,
)
op(
    "mp4",
    "media",
    "video",
    "video",
    "转 MP4 / 压缩视频",
    "Convert to MP4",
    "film",
    "最大长边（像素）",
    "Maximum long edge (px)",
    "1920",
)
op(
    "vsize",
    "media",
    "video",
    "video",
    "限制视频大小",
    "Fit video to size",
    "arrow.down.to.line",
    "文件上限（MB，1–4096）",
    "Size limit (MB, 1–4096)",
    "20",
)
op(
    "vparams",
    "media",
    "video",
    "video",
    "指定分辨率、帧率和码率",
    "Resolution, FPS & bitrate",
    "slider.horizontal.3",
    "宽×高 | 帧率 | 视频 kbps，等比补边",
    "Width x height | fps | video kbps, letterbox",
    "1920x1080|30|5000",
)
op(
    "clip",
    "media",
    "media",
    "media",
    "按时间截取",
    "Trim by time",
    "scissors",
    "起始秒 | 结束秒",
    "Start seconds | end seconds",
    "0|5",
)
op(
    "speed",
    "media",
    "media",
    "media",
    "调整播放速度",
    "Change speed",
    "speedometer",
    "倍速 0.5–2",
    "Speed 0.5–2",
    "1.5",
)
op(
    "concat",
    "media",
    "media",
    "media",
    "合并视频或音频",
    "Concatenate video or audio",
    "rectangle.stack",
    batch=True,
)
op(
    "vmark",
    "media",
    "video",
    "video",
    "视频文字水印",
    "Video text watermark",
    "textformat",
    "右下角水印文字",
    "Text at bottom right",
    "RiceClick",
)
op(
    "vlogo",
    "media",
    "video",
    "video",
    "视频图片水印",
    "Video logo overlay",
    "photo",
    "宽度占比（%），另选图片",
    "Width (%) · select logo separately",
    "16",
)
op(
    "cover",
    "media",
    "video",
    "image",
    "按秒选取封面",
    "Extract frame at time",
    "photo",
    "秒数，0 为首帧",
    "Seconds, 0 for first frame",
    "0",
)
op(
    "gif",
    "media",
    "video",
    "image",
    "视频片段转 GIF",
    "Create animated GIF",
    "film.stack",
    "时长秒数 | 开始秒数，最长 20 秒",
    "Duration | start, up to 20 seconds",
    "5|0",
)
op(
    "frames",
    "media",
    "video",
    "image",
    "定时批量截帧",
    "Extract frames at intervals",
    "clock",
    "间隔秒数，最多输出 300 张",
    "Seconds per frame, up to 300 images",
    "5",
)
op(
    "contact",
    "media",
    "video",
    "image",
    "视频缩略图联系表",
    "Video contact sheet",
    "square.grid.3x3",
    "缩略图数量 2–36",
    "Frame count 2–36",
    "12",
)
op("diagnose", "media", "video", "doc", "检测黑帧与静音", "Detect black frames & silence", "stethoscope")
op(
    "srt",
    "media",
    "media",
    "doc",
    "离线转文字与字幕",
    "Offline transcript & SRT",
    "captions.bubble",
    "语言 auto / zh / en / ja 等",
    "Language: auto / zh / en / ja …",
    "auto",
)
for k, n in [("mp3", "MP3"), ("m4a", "M4A (AAC)"), ("flac", "FLAC"), ("wav", "WAV")]:
    op(k, "sound", "media", "audio", "提取 / 转换 " + n, "Extract / Convert " + n, "waveform")
op(
    "aparam",
    "sound",
    "media",
    "audio",
    "调整采样率和码率",
    "Resample and encode MP3",
    "dial.low",
    "采样率 Hz | 码率 kbps",
    "Sample rate Hz | bitrate kbps",
    "44100|192",
)
op(
    "norm",
    "sound",
    "media",
    "audio",
    "音量标准化",
    "Normalize loudness",
    "speaker.wave.2",
    "目标响度 LUFS（-30 至 -10）",
    "Target LUFS (-30 to -10)",
    "-16",
)
op(
    "denoise",
    "sound",
    "media",
    "audio",
    "基础降噪",
    "Reduce noise",
    "waveform",
    "降噪强度 dB（1–30）",
    "Noise reduction dB (1–30)",
    "12",
)
op(
    "silence",
    "sound",
    "media",
    "audio",
    "缩短长静音",
    "Shorten long silences",
    "speaker.slash",
    "静音阈值时长（秒）",
    "Silence duration (seconds)",
    "1.2",
)
op(
    "stems",
    "sound",
    "media",
    "audio",
    "人声与伴奏近似分离",
    "Approximate voice / backing split",
    "headphones",
)
op("merge", "doc", "pdf", "pdf", "合并 PDF", "Merge PDFs", "doc.on.doc", batch=True)
op("split", "doc", "pdf", "pdf", "按页拆分 PDF", "Split PDF by page", "rectangle.split.3x1")
op(
    "pdfpng",
    "doc",
    "pdf",
    "image",
    "PDF 转图片",
    "PDF to images",
    "photo.on.rectangle",
    "目标长边（像素）",
    "Maximum dimension in pixels",
    "2000",
)
op(
    "pdfsmall",
    "doc",
    "pdf",
    "pdf",
    "压缩 PDF · 图像版",
    "Compress PDF as images",
    "doc.zipper",
    "目标长边（像素），会移除可选文字和表单",
    "Long edge in px; removes forms and selectable text",
    "1400",
)
op("pdfimages", "doc", "image", "pdf", "图片合成 PDF", "Images to PDF", "doc.richtext", batch=True)
op("extract", "doc", "doc", "doc", "提取文档正文", "Extract document text", "doc.plaintext")
op("word", "doc", "doc", "word", "转 Word · 纯文字", "Convert to Word (text)", "doc.text")
op(
    "wordpdf",
    "doc",
    "doc",
    "pdf",
    "文档转 PDF · 文字排版",
    "Document to PDF (text layout)",
    "text.book.closed",
)
op(
    "format",
    "doc",
    "word",
    "word",
    "统一 Word 正文格式",
    "Style Word body text",
    "textformat.size",
    "字体 | 字号 | 行距倍数",
    "Font | pt | line spacing",
    "PingFang SC|12|1.5",
)
op(
    "compare",
    "doc",
    "doc",
    "doc",
    "对比两份文档",
    "Compare two documents",
    "arrow.left.arrow.right",
    batch=True,
)
op("xlsx", "doc", "table", "table", "合并表格到 Excel", "Combine sheets into Excel", "tablecells", batch=True)
op(
    "sheets",
    "doc",
    "table",
    "table",
    "拆分表格",
    "Split spreadsheet",
    "rectangle.grid.1x2",
    "按表拆分填 0 或每份数据行数",
    "0 per sheet or data rows per file",
    "0",
)
op(
    "names",
    "files",
    "any",
    "any",
    "批量重命名",
    "Rename copies",
    "pencil",
    "支持 {原名} {编号} {日期} {拍摄日期}，或仅填前缀",
    "Use {name} {n} {date} {shot} or a prefix",
    "RiceClick_{n}",
)
op(
    "replace",
    "files",
    "any",
    "any",
    "文件名查找替换",
    "Replace in file names",
    "text.magnifyingglass",
    "查找 | 替换，留空删除匹配文字",
    "Find | replacement, empty removes matches",
)
op(
    "extension",
    "files",
    "any",
    "any",
    "仅改扩展名",
    "Change extension only",
    "doc.badge.ellipsis",
    "新后缀，不会转换文件内容",
    "New suffix; does not convert data",
)
for key, zh, en, sf in [
    ("sort", "按类型整理", "Sort by type", "folder"),
    ("months", "按修改月份整理", "Sort by month", "calendar"),
    ("dupes", "检查完全重复的文件", "Find exact duplicates", "doc.on.doc"),
    ("similar", "查找相似照片", "Find similar images", "photo.stack"),
    ("list", "生成 Excel 文件清单", "Create Excel inventory", "list.bullet.rectangle"),
    ("sizes", "空间占用与大文件", "Storage & largest files", "chart.pie"),
    ("empty", "查找空文件夹", "List empty folders", "folder"),
    ("tree", "复制文件夹结构", "Copy folder structure", "folder.badge.plus"),
    ("zip", "打包为 ZIP", "Create ZIP archive", "archivebox"),
]:
    op(
        key,
        "files",
        "image" if key == "similar" else "any",
        "zip"
        if key == "zip"
        else "folder"
        if key in ["empty", "tree", "sort", "months"]
        else "table"
        if key == "list"
        else "doc",
        zh,
        en,
        sf,
        batch=True,
    )
op("unzip", "files", "zip", "any", "解压 ZIP", "Extract ZIP", "archivebox")
op(
    "find",
    "files",
    "any",
    "doc",
    "搜索文件名和正文",
    "Search names & document text",
    "magnifyingglass",
    "输入关键词",
    "Keyword",
    "",
    True,
)
op(
    "folders",
    "files",
    "any",
    "folder",
    "批量创建文件夹",
    "Create folders",
    "folder.badge.plus",
    "文件夹名，以逗号分隔",
    "Names separated by commas",
    "01,02,03",
    True,
)
op(
    "new",
    "files",
    "any",
    "any",
    "新建空白文档",
    "New blank document",
    "doc.badge.plus",
    "文件名，支持 txt、md、docx、xlsx",
    "Filename: txt, md, docx or xlsx",
    "Notes.md",
    True,
)
if __name__ == "__main__":
    root = Path(__file__).parent
    (root / "catalog.json").write_text(
        json.dumps(dict(types=TYPES, tools=list(SPECS.values())), ensure_ascii=False, indent=2) + "\n"
    )
    print(len(SPECS), "tools")

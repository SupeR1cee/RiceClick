# 本机工具一览 · Local actions

共 71 项。右键只显示适合所选文件的项目。可在「右键菜单」中搜索、隐藏或置顶。
All 71 actions run locally. The menu filters by file type. Pin or hide commands in Context Menu.

参数栏留空表示该操作无需参数。示例中的竖线用于分隔多个值。
Blank parameter cells need no input. A vertical bar separates values in multi-part fields.

## 图片与截图 · Images & screenshots (19)

| 操作 | Action | 参数 / Parameters | ID |
| --- | --- | --- | --- |
| 压缩到指定大小 | Compress to size | 上限 KB · JPG，必要时缩小尺寸<br>KB limit · JPG, may resize | `compress` |
| 转 JPG / 限制宽度 | Convert to JPG / Max width | 最大宽度，0 保持原尺寸<br>Maximum width, 0 keeps original | `jpg` |
| 转 PNG | Convert to PNG |  | `png` |
| 转 WebP | Convert to WebP |  | `webp` |
| 调整画布 · 等比补边 | Fit in canvas | 宽×高 &#124; 底色，例 800x800&#124;#FFFFFF<br>Width x height &#124; color, e.g. 800x800&#124;#FFFFFF | `resize` |
| 居中裁剪 | Crop to fill | 宽×高（像素）<br>Width x height in pixels | `crop` |
| 透明处铺底色 | Flatten transparency | 背景色 #RRGGBB<br>Background #RRGGBB | `matte` |
| 本机抠图 · 透明 PNG | Isolate foreground |  | `cutout` |
| 证件照尺寸与换底 | Portrait size & background | 宽×高 &#124; 底色。居中裁剪，请核对人脸位置<br>Width x height &#124; background. Check alignment | `portrait` |
| 添加文字水印 | Add text watermark | 右下角水印文字<br>Text at bottom right | `mark` |
| 添加图片水印 | Add image watermark | 宽度占比（%），另选水印图<br>Logo width (%) · select logo separately | `logo` |
| 拼接长图 / 网格 | Stitch images / Grid | 纵向、横向或列数 1–8，顺序按预览<br>vertical, horizontal or 1–8 columns | `join` |
| 提取主色与色号 | Extract color palette |  | `palette` |
| 文字生成二维码 | Text to QR code | 内容（不自动打开链接）<br>Text or URL (never opened) | `qr` |
| 读取二维码 | Read QR codes |  | `readqr` |
| 清除照片元数据 | Remove photo metadata |  | `private` |
| 遮挡人脸和敏感文字 | Redact faces & sensitive text |  | `mask` |
| 识别截图文字 | Recognize text (OCR) |  | `ocr` |
| 图片表格转 Excel | Image table to Excel |  | `ocrtable` |

## 视频与字幕 · Video & subtitles (15)

| 操作 | Action | 参数 / Parameters | ID |
| --- | --- | --- | --- |
| 检查媒体参数和音轨 | Inspect media & audio tracks |  | `inspect` |
| 转 MP4 / 压缩视频 | Convert to MP4 | 最大长边（像素）<br>Maximum long edge (px) | `mp4` |
| 限制视频大小 | Fit video to size | 文件上限（MB，1–4096）<br>Size limit (MB, 1–4096) | `vsize` |
| 指定分辨率、帧率和码率 | Resolution, FPS & bitrate | 宽×高 &#124; 帧率 &#124; 视频 kbps，等比补边<br>Width x height &#124; fps &#124; video kbps, letterbox | `vparams` |
| 按时间截取 | Trim by time | 起始秒 &#124; 结束秒<br>Start seconds &#124; end seconds | `clip` |
| 调整播放速度 | Change speed | 倍速 0.5–2<br>Speed 0.5–2 | `speed` |
| 合并视频或音频 | Concatenate video or audio |  | `concat` |
| 视频文字水印 | Video text watermark | 右下角水印文字<br>Text at bottom right | `vmark` |
| 视频图片水印 | Video logo overlay | 宽度占比（%），另选图片<br>Width (%) · select logo separately | `vlogo` |
| 按秒选取封面 | Extract frame at time | 秒数，0 为首帧<br>Seconds, 0 for first frame | `cover` |
| 视频片段转 GIF | Create animated GIF | 时长秒数 &#124; 开始秒数，最长 20 秒<br>Duration &#124; start, up to 20 seconds | `gif` |
| 定时批量截帧 | Extract frames at intervals | 间隔秒数，最多输出 300 张<br>Seconds per frame, up to 300 images | `frames` |
| 视频缩略图联系表 | Video contact sheet | 缩略图数量 2–36<br>Frame count 2–36 | `contact` |
| 检测黑帧与静音 | Detect black frames & silence |  | `diagnose` |
| 离线转文字与字幕 | Offline transcript & SRT | 语言 auto / zh / en / ja 等<br>Language: auto / zh / en / ja … | `srt` |

## 音频 · Audio (9)

| 操作 | Action | 参数 / Parameters | ID |
| --- | --- | --- | --- |
| 提取 / 转换 MP3 | Extract / Convert MP3 |  | `mp3` |
| 提取 / 转换 M4A (AAC) | Extract / Convert M4A (AAC) |  | `m4a` |
| 提取 / 转换 FLAC | Extract / Convert FLAC |  | `flac` |
| 提取 / 转换 WAV | Extract / Convert WAV |  | `wav` |
| 调整采样率和码率 | Resample and encode MP3 | 采样率 Hz &#124; 码率 kbps<br>Sample rate Hz &#124; bitrate kbps | `aparam` |
| 音量标准化 | Normalize loudness | 目标响度 LUFS（-30 至 -10）<br>Target LUFS (-30 to -10) | `norm` |
| 基础降噪 | Reduce noise | 降噪强度 dB（1–30）<br>Noise reduction dB (1–30) | `denoise` |
| 缩短长静音 | Shorten long silences | 静音阈值时长（秒）<br>Silence duration (seconds) | `silence` |
| 人声与伴奏近似分离 | Approximate voice / backing split |  | `stems` |

## PDF 与办公 · PDF & Office (12)

| 操作 | Action | 参数 / Parameters | ID |
| --- | --- | --- | --- |
| 合并 PDF | Merge PDFs |  | `merge` |
| 按页拆分 PDF | Split PDF by page |  | `split` |
| PDF 转图片 | PDF to images | 目标长边（像素）<br>Maximum dimension in pixels | `pdfpng` |
| 压缩 PDF · 图像版 | Compress PDF as images | 目标长边（像素），会移除可选文字和表单<br>Long edge in px; removes forms and selectable text | `pdfsmall` |
| 图片合成 PDF | Images to PDF |  | `pdfimages` |
| 提取文档正文 | Extract document text |  | `extract` |
| 转 Word · 纯文字 | Convert to Word (text) |  | `word` |
| 文档转 PDF · 文字排版 | Document to PDF (text layout) |  | `wordpdf` |
| 统一 Word 正文格式 | Style Word body text | 字体 &#124; 字号 &#124; 行距倍数<br>Font &#124; pt &#124; line spacing | `format` |
| 对比两份文档 | Compare two documents |  | `compare` |
| 合并表格到 Excel | Combine sheets into Excel |  | `xlsx` |
| 拆分表格 | Split spreadsheet | 按表拆分填 0 或每份数据行数<br>0 per sheet or data rows per file | `sheets` |

## 整理与搜索 · Files & search (16)

| 操作 | Action | 参数 / Parameters | ID |
| --- | --- | --- | --- |
| 批量重命名 | Rename copies | 支持 {原名} {编号} {日期} {拍摄日期}，或仅填前缀<br>Use {name} {n} {date} {shot} or a prefix | `names` |
| 文件名查找替换 | Replace in file names | 查找 &#124; 替换，留空删除匹配文字<br>Find &#124; replacement, empty removes matches | `replace` |
| 仅改扩展名 | Change extension only | 新后缀，不会转换文件内容<br>New suffix; does not convert data | `extension` |
| 按类型整理 | Sort by type |  | `sort` |
| 按修改月份整理 | Sort by month |  | `months` |
| 检查完全重复的文件 | Find exact duplicates |  | `dupes` |
| 查找相似照片 | Find similar images |  | `similar` |
| 生成 Excel 文件清单 | Create Excel inventory |  | `list` |
| 空间占用与大文件 | Storage & largest files |  | `sizes` |
| 查找空文件夹 | List empty folders |  | `empty` |
| 复制文件夹结构 | Copy folder structure |  | `tree` |
| 打包为 ZIP | Create ZIP archive |  | `zip` |
| 解压 ZIP | Extract ZIP |  | `unzip` |
| 搜索文件名和正文 | Search names & document text | 输入关键词<br>Keyword | `find` |
| 批量创建文件夹 | Create folders | 文件夹名，以逗号分隔<br>Names separated by commas | `folders` |
| 新建空白文档 | New blank document | 文件名，支持 txt、md、docx、xlsx<br>Filename: txt, md, docx or xlsx | `new` |

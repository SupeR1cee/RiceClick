"""Local conversions using the bundled LGPL FFmpeg build and a local speech recognizer."""

import json
import math
import os
import tempfile
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from catalog import TYPES
from common import (
    AUDIO_REQUIRED,
    HERE,
    PORTABLE,
    SPECIAL,
    binary,
    cmd,
    dims,
    ext,
    fail,
    parts,
    tr,
)
from photos import font, overlay

# Do not let a selected file substitute a playlist, a network URL, or nested protocols.
INPUT = [
    "-protocol_whitelist",
    "file",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,flv,mpeg,mpegts,mpegvideo,asf,aac,wav,mp3,flac,ogg,aiff,caf,amr,amrnb,amrwb,ac3,eac3,ape,wv,au,w64,dsf,mpc,mpc8,tak,tta,mp4,mp2",
]
ENC = ["-c:v", "h264_videotoolbox", "-allow_sw", "1", "-pix_fmt", "yuv420p"]
if PORTABLE and os.name == "nt":
    ENC = ["-c:v", "libopenh264", "-pix_fmt", "yuv420p"]
TO_AUDIO = {
    "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
    "wav": ["-c:a", "pcm_s16le"],
    "flac": ["-c:a", "flac"],
    "m4a": ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"],
}


@lru_cache(maxsize=5000)
def probe(p):
    if ext(p) in SPECIAL:
        fail("不支持专用音乐格式", "Proprietary format unsupported")
    query = "stream=codec_type,codec_name,width,height,channels,bit_rate,avg_frame_rate,sample_rate:stream_disposition=attached_pic:stream_side_data=rotation:format=duration,bit_rate"
    info = json.loads(
        cmd([binary("ffprobe"), "-v", "error", *INPUT, "-show_entries", query, "-of", "json", "-i", p], 35)
    )
    data = info.get("format", {})
    streams = info.get("streams", [])
    v = next(
        (
            t
            for t in streams
            if t.get("codec_type") == "video" and not t.get("disposition", {}).get("attached_pic")
        ),
        {},
    )
    a = next((t for t in streams if t.get("codec_type") == "audio"), {})
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    if any(abs(d.get("rotation", 0)) % 180 == 90 for d in v.get("side_data_list", [])):
        w, h = h, w
    try:
        fps = float(Fraction(v.get("avg_frame_rate", "0")))
    except (ZeroDivisionError, ValueError):
        fps = 0
    return dict(
        width=w,
        height=h,
        video=v.get("codec_name", ""),
        audio=a.get("codec_name", ""),
        channels=int(a.get("channels", 0)),
        sample=int(a.get("sample_rate", 0)),
        fps=round(fps, 3),
        duration=round(float(data.get("duration", 0)), 3),
        bitrate=round(int(v.get("bit_rate", data.get("bit_rate", 0)) or 0) / 1000),
    )


def describe(info):
    v = info["video"]
    a = info["audio"]
    s = [str(info["duration"]) + " s"]
    if v:
        s.extend([v, f"{info['width']} × {info['height']}", f"{info['fps']} fps", f"{info['bitrate']} kbps"])
    if a:
        s.extend([a, f"{info['channels']} ch", f"{info['sample']} Hz"])
    else:
        s.append(tr("无音轨", "No audio track"))
    return " · ".join(s)


notify = None


def ff(args, verbose=False):
    if notify and not verbose and "-i" in args:
        inputs = [
            Path(str(args[i + 1]))
            for i, x in enumerate(args)
            if x == "-i" and ext(Path(str(args[i + 1]))) in TYPES["media"]
        ]
        duration = sum(probe(p)["duration"] for p in inputs)
        if "-t" in args:
            duration = float(args[args.index("-t") + 1])
        if duration > 6 and "-frames:v" not in args:

            def read(line):
                if line.startswith(b"out_time_us="):
                    raw = line.partition(b"=")[-1].strip()
                    if raw.isdigit():
                        notify(min(0.98, int(raw) / 1e6 / duration))

            return cmd(
                [
                    binary("ffmpeg"),
                    "-hide_banner",
                    "-nostdin",
                    "-nostats",
                    "-n",
                    "-loglevel",
                    "error",
                    "-progress",
                    "pipe:1",
                    "-stats_period",
                    "0.5",
                    "-filter_threads",
                    "2",
                    "-filter_complex_threads",
                    "2",
                    *args,
                ],
                timeout=7200,
                watch=read,
            )

    return cmd(
        [
            binary("ffmpeg"),
            "-hide_banner",
            "-nostdin",
            "-nostats",
            "-n",
            "-loglevel",
            "info" if verbose else "error",
            "-filter_threads",
            "2",
            "-filter_complex_threads",
            "2",
            *args,
        ],
        7200,
        stderr=verbose,
    )


def inp(p):
    return [*INPUT, "-threads", "3", "-i", p]


def frame(p, at, dst, width=0):
    f = [] if width == 0 else ["-vf", f"scale=min({width}\\,iw):-1"]
    ff(["-ss", str(at), *inp(p), "-map", "0:V:0", "-frames:v", "1", *f, "-q:v", "2", dst])
    if not dst.is_file():
        fail("这个时间点没有画面，请调早一点。", "No frame at that timestamp. Try earlier.")


def diagnose(p):
    info = probe(p)
    args = [*inp(p), "-vf", "blackdetect=d=0.15:pix_th=0.1"]
    if info["audio"]:
        args += ["-af", "silencedetect=noise=-48dB:d=0.6"]
    out = ff([*args, "-f", "null", "-"], True).decode(errors="replace")
    labels = [
        p.name,
        describe(info),
        tr("黑场 ≥ 0.15 秒；静音 ≤ -48 dB，持续 ≥ 0.6 秒", "Black ≥ 0.15 s; silence ≤ -48 dB for ≥ 0.6 s"),
    ]
    for line in out.splitlines():
        if "black_start:" in line or "silence_start:" in line or "silence_end:" in line:
            labels.append(line.split("]")[-1].strip())
    if len(labels) == 3:
        labels.append(tr("未发现达到阈值的区段。", "No matching intervals."))
    return "\n".join(labels)


def transcribe(p, language, prefix):
    global notify
    model = HERE / "ggml-base-q5_1.bin"
    if HERE.name == "src":
        model = HERE.parent / ".work/speech" / model.name
    if PORTABLE:
        from win_backend import model_path

        model = model_path("ggml-base-q5_1.bin")
    if not model.exists():
        fail("缺少离线语音模型", "Missing offline speech model")
    if probe(p)["duration"] > 10800:
        fail("一次最多转写 3 小时，请分段", "Transcribe up to three hours at a time")
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "voice.wav"
        callback = notify
        notify = None
        try:
            ff([*inp(p), "-vn", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav])
        finally:
            notify = callback
        if callback:
            callback(0.05)
        cmd(
            [
                binary("RiceSpeech"),
                "-m",
                model,
                "-f",
                wav,
                "-l",
                language,
                "-t",
                "4",
                "-ng",
                "-np",
                "-osrt",
                "-otxt",
                "-of",
                prefix,
            ],
            10800,
        )
        if not Path(str(prefix) + ".txt").exists():
            fail("语音转写失败", "Transcription failed")


def fitfilter(w, h, fps):
    return (
        f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps:g}"
    )


def maxfilter(n):
    return f"scale=w=min({n}\\,iw):h=min({n}\\,ih):force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"


def mp4(p, dst, vf, rate=3500, before=None, after=None, audio=128):
    ff(
        [
            *(before or []),
            *inp(p),
            "-map",
            "0:V:0",
            "-map",
            "0:a:0?",
            "-vf",
            vf,
            *ENC,
            "-b:v",
            f"{rate}k",
            "-c:a",
            "aac",
            "-ac",
            "2",
            "-b:a",
            f"{audio}k",
            "-movflags",
            "+faststart",
            *(after or []),
            dst,
        ]
    )


def fit_bytes(p, limit, dst, info):
    budget = limit * 1024 * 1024
    if not info["duration"]:
        fail("视频时长未知", "Unknown video duration")
    audio = 96 if info["audio"] else 0
    rate = int(budget * 8 / 1000 / info["duration"] * 0.91 - audio - 8)
    for attempt in range(5):
        if rate < 65:
            break
        edge = 2160 if rate >= 3500 else 1280 if rate >= 1200 else 854 if rate >= 480 else 480
        rate = min(rate, 75000)
        mp4(p, dst, maxfilter(edge), rate, audio=96)
        actual = dst.stat().st_size
        if actual <= budget:
            return
        dst.unlink()
        rate = int(rate * budget / actual * 0.82)
    fail(
        "无法达到大小限制，请提高目标 MB 或截短视频。", "Size target not reached. Raise MB or trim the clip."
    )


def concat(sources, dst):
    if not 2 <= len(sources) <= 30:
        fail("一次合并 2 到 30 个文件", "Select 2 to 30 files")
    streams = [probe(p) for p in sources]
    video = bool(streams[0]["video"])
    if any(bool(x["video"]) != video for x in streams):
        fail("请分别选择视频或音频合并", "Do not mix audio and video in one merge")
    audio = any(x["audio"] for x in streams)
    if not (video or audio):
        fail("没有媒体轨道", "No tracks")
    if video:
        w, h = streams[0]["width"], streams[0]["height"]
        factor = min(1, 1920 / max(w, h))
        w = max(2, int(w * factor) // 2 * 2)
        h = max(2, int(h * factor) // 2 * 2)
        vf = fitfilter(w, h, min(60, streams[0]["fps"] or 30))
    args = []
    filters = []
    inputs = []
    for i, (s, p) in enumerate(zip(streams, sources)):
        args += inp(p)
        dur = s["duration"]
        if video:
            filters.append(f"[{i}:V:0]{vf},format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]")
            inputs.append(f"[v{i}]")
        if audio:
            if s["audio"]:
                fmt = f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo"
                if video and dur:
                    fmt += f",apad,atrim=duration={dur}"
            else:
                if not dur:
                    fail("缺少时长信息", "Missing duration")
                fmt = f"anullsrc=r=48000:cl=stereo:d={dur}"
            filters.append(fmt + f",asetpts=PTS-STARTPTS[a{i}]")
            inputs.append(f"[a{i}]")
    tail = "[outv]" if video else ""
    if audio:
        tail += "[outa]"
    filters.append("".join(inputs) + f"concat=n={len(sources)}:v={int(video)}:a={int(audio)}" + tail)
    args += ["-filter_complex", ";".join(filters)]
    if video:
        args += ["-map", "[outv]", *ENC, "-b:v", "4500k"]
    if audio:
        args += ["-map", "[outa]", "-c:a", "aac" if video else "pcm_s16le"]
    ff([*args, dst])


def export_audio(k, a, p, dst, info):
    if not info["audio"]:
        fail("缺少音轨", "No audio track")
    params = TO_AUDIO.get(k, ["-c:a", "pcm_s16le"])
    if k == "aparam":
        rate, br = parts(a, 2)
        params = ["-ar", rate, "-c:a", "libmp3lame", "-b:a", br + "k"]
    if k in ("mp3", "aparam", "m4a") and info["channels"] > 2:
        params = [*params, "-ac", "2"]
    if k == "denoise":
        params += ["-af", "afftdn=nr=" + a + ":nf=-35"]
    if k == "norm":
        params += ["-af", "loudnorm=I=" + a + ":LRA=11:TP=-1.5", "-ar", "48000"]
    if k == "silence":
        params += [
            "-af",
            "silenceremove=stop_periods=-1:stop_duration=" + a + ":stop_threshold=-45dB:stop_silence=0.25",
        ]
    if k == "stems":
        if info["channels"] < 2:
            fail("需要立体声文件", "Stereo input required")
        # A dialogue-focused center and a difference track, not full source recovery.
        focal = "aformat=channel_layouts=stereo,dialoguenhance=original=0.3:enhance=1.4,pan=mono|c0=FC,alimiter=limit=0.94"
        side = "aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0-0.5*c1"
        for label, af in [("voice", focal), ("side", side)]:
            output = dst.parent / (dst.stem + "-" + label + ".wav")
            ff([*inp(p), "-map", "0:a:0", "-af", af, "-c:a", "pcm_s16le", output])
        return
    ff([*inp(p), "-map", "0:a:0", "-vn", "-map_metadata", "0", *params, dst])
    if not probe(dst)["audio"] or dst.stat().st_size < 44:
        fail("音频输出无效", "No valid output audio")


def process(k, a, p, dst, selection):
    info = probe(p)
    duration = info["duration"]
    if k in AUDIO_REQUIRED and k != "srt":
        export_audio(k, a, p, dst, info)
        return
    if k == "srt":
        transcribe(p, a, dst.with_suffix(""))
        return
    if k == "clip":
        start, stop = parts(a, 2)
        if duration and float(start) >= duration:
            fail("起点超过媒体时长", "Start exceeds duration")
        before = ["-ss", start]
        after = ["-t", str(float(stop) - float(start))]
        if info["video"]:
            mp4(p, dst, maxfilter(8192), before=before, after=after)
        else:
            ff([*before, *inp(p), *after, "-vn", "-c:a", "pcm_s16le", dst])
        return
    if k == "speed":
        audio = ["-af", "atempo=" + a] if info["audio"] else []
        if info["video"]:
            mp4(p, dst, "setpts=PTS/" + a + "," + maxfilter(8192), after=audio)
        else:
            ff([*inp(p), *audio, "-c:a", "pcm_s16le", dst])
        return
    if not info["video"]:
        fail("没有视频轨道", "No video track")
    if k == "diagnose":
        dst.write_text(diagnose(p))
    elif k == "mp4":
        rate = min(7000, max(480, int(info["bitrate"] * 0.78))) if info["bitrate"] else 3200
        mp4(p, dst, maxfilter(int(a)), rate)
    elif k == "vsize":
        fit_bytes(p, int(a), dst, info)
    elif k == "vparams":
        wh, fps, br = parts(a, 3)
        mp4(p, dst, fitfilter(*dims(wh, True), float(fps)), int(br))
    elif k == "cover":
        frame(p, float(a), dst)
    elif k == "gif":
        seconds, start = parts(a, 2)
        ff(
            [
                "-ss",
                start,
                *inp(p),
                "-t",
                seconds,
                "-filter_complex",
                "[0:V:0]fps=10,scale=min(640\\,iw):-1:flags=lanczos,split[one][two];[one]palettegen=max_colors=192[pal];[two][pal]paletteuse=dither=bayer",
                "-an",
                "-loop",
                "0",
                dst,
            ]
        )
        if not dst.exists() or dst.stat().st_size < 100:
            fail("该片段没有内容", "No frames in requested segment")
    elif k == "frames":
        seq = dst.parent / (dst.stem.replace("%", "%%") + "-%04d.jpg")
        ff([*inp(p), "-vf", f"fps=1/{a}:round=up", "-frames:v", "300", "-q:v", "2", seq])
    elif k == "contact":
        n = int(a)
        cols = math.ceil(math.sqrt(n))
        size = (cols * 320, math.ceil(n / cols) * 214)
        sheet = Image.new("RGB", size, "#132034")
        draw = ImageDraw.Draw(sheet)
        f = font(15)
        with tempfile.TemporaryDirectory() as d:
            for i in range(n):
                point = max(0, duration * (i + 0.1) / n - 0.02)
                temp = Path(d) / f"{i}.jpg"
                frame(p, point, temp, 320)
                x = i % cols * 320
                y = i // cols * 214
                with Image.open(temp) as thumb:
                    sheet.paste(ImageOps.pad(thumb, (318, 180), color="#0d1626"), (x, y))
                draw.text(
                    (x + 9, y + 188), f"{int(point // 60):02d}:{point % 60:05.2f}", font=f, fill="white"
                )
        sheet.save(dst, quality=92)
    elif k in ("vmark", "vlogo"):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "overlay.png"
            w = info["width"] // 2 * 2
            h = info["height"] // 2 * 2
            mat = overlay((w, h), a) if k == "vmark" else overlay((w, h), logo=selection.logo, percent=int(a))
            mat.save(tmp)
            ff(
                [
                    *inp(p),
                    "-protocol_whitelist",
                    "file",
                    "-i",
                    tmp,
                    "-filter_complex",
                    "[0:V:0][1:v]overlay=0:0:format=auto,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p[video]",
                    "-map",
                    "[video]",
                    "-map",
                    "0:a:0?",
                    *ENC,
                    "-b:v",
                    "4500k",
                    "-c:a",
                    "aac",
                    "-movflags",
                    "+faststart",
                    dst,
                ]
            )
    else:
        fail("未知媒体操作", "Unknown media action")

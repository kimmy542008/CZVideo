Attempting to perform the InitializeDefaultDrives operation on the 'FileSystem' provider failed.
from pathlib import Path
import json, subprocess as sp, sys, tempfile, shutil

ROOT = Path(__file__).parent


def tool(n):
    p = Path(sys.executable).parent / (n + ".exe")
    return str(p) if p.exists() else shutil.which(n)


def read(n, *args):
    return sp.check_output(
        [tool(n), "-v", "error", *map(str, args)],
        creationflags=sp.CREATE_NO_WINDOW,
        stderr=sp.DEVNULL,
        timeout=40,
    )


def probe(path):
    d = json.loads(
        read("ffprobe", "-show_streams", "-show_format", "-of", "json", path)
    )
    v = next(
        x
        for x in d["streams"]
        if x["codec_type"] == "video" and not x["disposition"]["attached_pic"]
    )
    w, h = v["width"], v["height"]
    if any(x.get("rotation", 0) % 180 for x in v.get("side_data_list", [])):
        w, h = h, w
    t = float(d["format"].get("duration") or v["duration"])
    return dict(
        path=path,
        w=w,
        h=h,
        t=t,
        a=any(x["codec_type"] == "audio" for x in d["streams"]),
        start=0,
        end=t,
        crop=None,
        logo=None,
    )


formats = ["MPG", "MP4", "AVI", "FLV", "MKV", "WEBM", "MOV", "TS"]


def codec(ext):
    return {
        "mpg": "-r 25 -c:v mpeg2video -q:v 2 -g 12 -bf 2 -c:a mp2 -b:a 384k -f vob",
        "avi": "-c:v mpeg4 -q:v 3 -c:a libmp3lame",
        "webm": "-c:v libvpx-vp9 -row-mt 1 -cpu-used 5 -crf 30 -b:v 0 -c:a libopus",
    }.get(ext, "-c:v libx264 -preset veryfast -crf 18 -c:a aac -b:a 192k").split()


def export(items, mode, ext, out, stop, progress):
    ext = ext.lower()
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    if mode == "音画分离" and not all(i["a"] for i in items):
        raise ValueError("音画分离要求所有素材有音轨")
    groups = [items] if mode == "合并视频" else [[i] for i in items]
    for k, group in enumerate(groups):
        args = []
        filters = []
        links = ""
        total = 0
        for j, i in enumerate(group):
            dur = i["end"] - i["start"]
            total += dur
            args += ["-ss", str(i["start"]), "-t", str(dur), "-i", i["path"]]
            vf = "setpts=PTS-STARTPTS"
            if i["logo"]:
                x, y, w, h = i["logo"]
                vf += f",delogo=x={x}:y={y}:w={w}:h={h}"
            if i["crop"]:
                x, y, w, h = i["crop"]
                vf += f",crop={w}:{h}:{x}:{y}"
            else:
                w, h = i["w"], i["h"]
            if not j:
                W, H = w // 2 * 2, h // 2 * 2
            vf += f",scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
            if len(group) > 1:
                vf += ",fps=25"
            filters.append(f"[{j}:V:0]" + vf + f"[v{j}]")
            if i["a"] or len(group) > 1:
                af = (
                    f"[{j}:a:0]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,apad"
                    if i["a"]
                    else "anullsrc=r=48000:cl=stereo"
                )
                filters.append(af + f",atrim=duration={dur}[a{j}]")
            links += f"[v{j}][a{j}]"
        v, a = "[v0]", "[a0]"
        if len(group) > 1:
            filters.append(links + f"concat=n={len(group)}:v=1:a=1[v][a]")
            v, a = "[v]", "[a]"
        args += ["-filter_complex", ";".join(filters), "-map", v]
        split = mode == "音画分离"
        if not split and (len(group) > 1 or i["a"]):
            args += ["-map", a]
        stem = (
            Path(group[0]["path"]).stem
            + "_"
            + ("合并" if len(group) > 1 else "无声" if split else "转换")
        )
        with tempfile.TemporaryDirectory(dir=out) as td:
            dest = Path(td) / ("video." + ext)
            args += codec(ext) + [str(dest)]
            pairs = [(dest, stem)]
            if split:
                wav = Path(td) / "sound.wav"
                args += ["-map", a, "-c:a", "pcm_s16le", str(wav)]
                pairs.append((wav, Path(i["path"]).stem + "_音频"))
            if stop.is_set():
                raise InterruptedError
            with tempfile.TemporaryFile() as err:
                p = sp.Popen(
                    [
                        tool("ffmpeg"),
                        "-nostdin",
                        "-v",
                        "error",
                        "-progress",
                        "pipe:1",
                        *args,
                    ],
                    stdout=sp.PIPE,
                    stderr=err,
                    creationflags=sp.CREATE_NO_WINDOW,
                )
                import threading

                def watch(proc):
                    while proc.poll() is None:
                        if stop.wait(0.2):
                            proc.kill()
                            break

                threading.Thread(target=watch, args=(p,), daemon=True).start()
                for line in p.stdout:
                    if line.startswith(b"out_time_us=") and b"N/A" not in line:
                        progress(
                            (k + min(1, max(0, int(line.split(b"=")[1]) / 1e6 / total)))
                            / len(groups)
                        )
                p.wait()
                if stop.is_set():
                    raise InterruptedError
                if p.returncode:
                    err.seek(0)
                    raise RuntimeError(err.read().decode(errors="replace")[-700:])
            for src, name in pairs:
                n = 1
                while True:
                    try:
                        src.rename(
                            out / (name + ("" if n == 1 else f"_{n}") + src.suffix)
                        )
                        break
                    except FileExistsError:
                        n += 1
    progress(1)

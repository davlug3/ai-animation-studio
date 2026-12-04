"""Encode and verify browser-compatible animation previews atomically."""
import json
import shutil
import subprocess
from pathlib import Path


def encode_preview(folder, fps, frames, ffmpeg=None):
    folder=Path(folder).resolve()
    ffmpeg=ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg required for animated reviews; supply --ffmpeg")
    ffprobe=str(Path(ffmpeg).with_name("ffprobe.exe" if ffmpeg.endswith(".exe") else "ffprobe")) if "/" in ffmpeg else "ffprobe"
    def native(path):
        return subprocess.check_output(["wslpath","-w",str(path)],text=True).strip() if ffmpeg.endswith(".exe") else str(path)
    target=folder/"preview.mp4"
    temporary=folder/"preview.partial.mp4"
    def verify(path):
        report=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=nb_read_frames,codec_name,pix_fmt","-of","json",native(path)],text=True))
        stream=report["streams"][0]
        if int(stream["nb_read_frames"])!=frames or stream["codec_name"]!="h264" or stream["pix_fmt"]!="yuv420p":
            raise ValueError("Preview encoding verification failed")
    try:
        subprocess.run([ffmpeg,"-v","error","-nostdin","-y","-framerate",str(fps),"-start_number","1","-i",native(folder/"%06d.png"),"-frames:v",str(frames),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",native(temporary)],check=True)
        verify(temporary)
        temporary.replace(target)
        return target
    finally:
        temporary.unlink(missing_ok=True)

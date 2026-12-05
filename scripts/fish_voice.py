#!/usr/bin/env python3
"""Fish Audio voice cloning and text-to-speech, using only Python's stdlib."""

import argparse
import json
import mimetypes
import os
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


HERE = Path(__file__).resolve().parent
API = "https://api.fish.audio"
VOICE_FILE = HERE / ".voice.json"


def api_key():
    key = os.environ.get("FISH_API_KEY", "").strip()
    if not key:
        env_file = HERE / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                if line.startswith("FISH_API_KEY="):
                    key = line.partition("=")[2].strip().strip('"\'')
                    break
    if not key:
        raise ValueError("未找到 API 密钥。请在本目录的 .env 中设置 FISH_API_KEY。")
    return key


def request(path, method="GET", body=None, content_type=None, model=None):
    headers = {"Authorization": "Bearer " + api_key()}
    if content_type:
        headers["Content-Type"] = content_type
    if model:
        headers["model"] = model
    req = urllib.request.Request(API + path, data=body, headers=headers, method=method)
    try:
        return urllib.request.urlopen(req, timeout=180)
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError("Fish Audio HTTP {}: {}".format(exc.code, detail)) from None
    except urllib.error.URLError as exc:
        raise RuntimeError("无法连接 Fish Audio: {}".format(exc.reason)) from None


def get_json(path):
    with request(path) as response:
        return json.load(response)


def saved_voice_id():
    if VOICE_FILE.exists():
        return json.loads(VOICE_FILE.read_text(encoding="utf-8")).get("id")
    return None


def voice_id(args):
    result = args.id or saved_voice_id()
    if not result:
        raise ValueError("还没有克隆声音。先运行 clone，或通过 --id 指定已有声音模型 ID。")
    return result


def multipart(fields, paths, file_field="voices"):
    boundary = "fish-" + uuid.uuid4().hex
    data = bytearray()

    def add(name, value, filename=None):
        data.extend(("--" + boundary + "\r\n").encode())
        disposition = 'Content-Disposition: form-data; name="{}"'.format(name)
        if filename:
            disposition += '; filename="{}"'.format(filename.replace('"', "_"))
        data.extend((disposition + "\r\n").encode())
        if filename:
            data.extend(("Content-Type: " + (mimetypes.guess_type(filename)[0] or "application/octet-stream") + "\r\n").encode())
        data.extend(b"\r\n")
        data.extend(value if isinstance(value, bytes) else str(value).encode("utf-8"))
        data.extend(b"\r\n")

    for name, value in fields:
        add(name, value)
    for path in paths:
        add(file_field, path.read_bytes(), path.name)
    data.extend(("--" + boundary + "--\r\n").encode())
    return bytes(data), "multipart/form-data; boundary=" + boundary


def check(_args):
    get_json("/apikey/self")
    print("API 密钥有效，已连接 Fish Audio。")


def clone(args):
    paths = [Path(p).expanduser().resolve() for p in args.samples]
    if len(paths) > 20:
        raise ValueError("一次最多上传 20 个样本。")
    for path in paths:
        if not path.is_file():
            raise ValueError("找不到音频：{}".format(path))
        if path.suffix.lower() not in {".wav", ".mp3", ".m4a", ".opus"}:
            raise ValueError("音频格式需为 wav、mp3、m4a 或 opus：{}".format(path))
    if args.transcript and len(args.transcript) != len(paths):
        raise ValueError("每个样本需要一段对应的 --transcript。")

    fields = [("type", "tts"), ("title", args.title), ("visibility", "private"), ("train_mode", "fast")]
    fields.extend(("texts", text) for text in (args.transcript or []))
    body, content_type = multipart(fields, paths)
    with request("/model", method="POST", body=body, content_type=content_type) as response:
        voice = json.load(response)
    ident = voice.get("_id") or voice.get("id")
    if not ident:
        raise RuntimeError("创建已提交，但响应中没有模型 ID：{}".format(voice))
    VOICE_FILE.write_text(json.dumps({"id": ident, "title": args.title}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("声音模型 ID：{}；状态：{}".format(ident, voice.get("state", "未知")))
    if args.no_wait:
        return
    for _ in range(24):
        if voice.get("state") == "trained":
            print("声音模型已可使用。")
            return
        if voice.get("state") == "failed":
            raise RuntimeError("声音模型训练失败，请检查样本质量。")
        time.sleep(5)
        voice = get_json("/model/" + urllib.parse.quote(ident, safe=""))
    print("训练还在进行。稍后运行 status 查看。")


def status(args):
    ident = voice_id(args)
    voice = get_json("/model/" + urllib.parse.quote(ident, safe=""))
    print("{}：{}（{}）".format(voice.get("title", "声音模型"), voice.get("state", "未知"), ident))


def transcribe(args):
    path = Path(args.sample).expanduser().resolve()
    if not path.is_file():
        raise ValueError("找不到音频：{}".format(path))
    body, content_type = multipart([("language", "zh")], [path], file_field="audio")
    with request("/v1/asr", method="POST", body=body, content_type=content_type, model="transcribe-2-pro") as response:
        data = json.load(response)
    transcript = data.get("text", "").strip()
    if not transcript:
        raise RuntimeError("转写成功，但没有返回文字。")
    if args.output:
        output = Path(args.output).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(transcript + "\n", encoding="utf-8")
        print("逐字稿已保存：{}".format(output))
    print(transcript)


def pack_msgpack(value):
    """Encode the small set of MessagePack types needed for inline audio."""
    if isinstance(value, str):
        data = value.encode("utf-8")
        return b"\xdb" + struct.pack(">I", len(data)) + data
    if isinstance(value, bytes):
        return b"\xc6" + struct.pack(">I", len(value)) + value
    if isinstance(value, list):
        return b"\xdd" + struct.pack(">I", len(value)) + b"".join(pack_msgpack(item) for item in value)
    if isinstance(value, dict):
        return b"\xdf" + struct.pack(">I", len(value)) + b"".join(pack_msgpack(k) + pack_msgpack(v) for k, v in value.items())
    raise TypeError("不支持的 MessagePack 值：{}".format(type(value).__name__))


def instant(args):
    sample = Path(args.sample).expanduser().resolve()
    if not sample.is_file():
        raise ValueError("找不到参考音频：{}".format(sample))
    transcript = args.transcript if args.transcript is not None else Path(args.transcript_file).expanduser().read_text(encoding="utf-8")
    text = args.text if args.text is not None else Path(args.text_file).expanduser().read_text(encoding="utf-8")
    if not transcript.strip() or not text.strip():
        raise ValueError("逐字稿和配音文案都不能为空。")
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = pack_msgpack({"text": text, "references": [{"audio": sample.read_bytes(), "text": transcript.strip()}], "format": "mp3"})
    with request("/v1/tts", method="POST", body=payload, content_type="application/msgpack", model=args.model) as response:
        with output.open("wb") as file:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                file.write(chunk)
    print("已生成：{}".format(output))


def speak(args):
    text = args.text if args.text is not None else Path(args.text_file).expanduser().read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("文案不能为空。")
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"text": text, "reference_id": voice_id(args), "format": "mp3"}, ensure_ascii=False).encode("utf-8")
    with request("/v1/tts", method="POST", body=payload, content_type="application/json", model=args.model) as response:
        with output.open("wb") as file:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                file.write(chunk)
    print("已生成：{}".format(output))


def main():
    parser = argparse.ArgumentParser(description="Fish Audio 声音克隆与配音")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="检查 API 密钥").set_defaults(run=check)

    p = commands.add_parser("clone", help="上传样本并创建私有声音模型")
    p.add_argument("samples", nargs="+", help="一个或多个 wav/mp3/m4a/opus 音频")
    p.add_argument("--title", default="我的克隆声音", help="声音模型名称")
    p.add_argument("--transcript", action="append", help="对应样本的逐字稿，可重复；省略时由平台识别")
    p.add_argument("--no-wait", action="store_true", help="上传后不等待训练")
    p.set_defaults(run=clone)

    p = commands.add_parser("status", help="查看声音模型状态")
    p.add_argument("--id", help="声音模型 ID，默认使用上次克隆的模型")
    p.set_defaults(run=status)

    p = commands.add_parser("transcribe", help="把参考音频转成逐字稿")
    p.add_argument("sample", help="参考音频路径")
    p.add_argument("--output", help="逐字稿保存路径")
    p.set_defaults(run=transcribe)

    p = commands.add_parser("instant", help="使用参考音频单次克隆并生成 MP3")
    p.add_argument("--sample", required=True, help="参考音频路径")
    transcript_source = p.add_mutually_exclusive_group(required=True)
    transcript_source.add_argument("--transcript", help="参考音频中说的原话")
    transcript_source.add_argument("--transcript-file", help="参考音频逐字稿文件")
    text_source = p.add_mutually_exclusive_group(required=True)
    text_source.add_argument("--text", help="要生成的配音文案")
    text_source.add_argument("--text-file", help="UTF-8 配音文案文件")
    p.add_argument("--output", default=str(HERE / "单次克隆配音.mp3"), help="输出 MP3 路径")
    p.add_argument("--model", choices=["s3-pro-free", "s3-pro"], default="s3-pro-free", help="TTS 模型")
    p.set_defaults(run=instant)

    p = commands.add_parser("speak", help="用克隆声音生成 MP3")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="要朗读的文案")
    source.add_argument("--text-file", help="UTF-8 文案文件")
    p.add_argument("--id", help="声音模型 ID，默认使用上次克隆的模型")
    p.add_argument("--output", default=str(HERE / "配音.mp3"), help="输出 MP3 路径")
    p.add_argument("--model", choices=["s3-pro-free", "s3-pro", "drama-3"], default="s3-pro-free", help="TTS 模型")
    p.set_defaults(run=speak)

    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print("错误：{}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

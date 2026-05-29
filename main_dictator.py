import argparse
import os
import subprocess
import sys

import ctranslate2
from faster_whisper import WhisperModel

sentence_enders = "。!?！？"


def get_audio(source, out_stem):
    # url -> download audio next to the outputs so you can play it back
    if source.startswith(("http://", "https://")):
        subprocess.run(
            ["yt-dlp", "-x", "--audio-format", "wav", "--audio-quality", "0",
             "-o", f"{out_stem}.%(ext)s", source],
            check=True,
        )
        return f"{out_stem}.wav"
    if not os.path.exists(source):
        sys.exit(f"file not found: {source}")
    return source


def transcribe(audio_path, model_size):
    device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    # vad_filter suppresses most silence hallucinations
    segments, _ = model.transcribe(
        audio_path,
        language="ja",
        word_timestamps=True,
        vad_filter=True,
    )
    words = []
    for seg in segments:
        if seg.words:
            words.extend(seg.words)
    return words


def to_sentences(words):
    # rebuild sentences from word stream, keeping the first word's start time
    sentences = []
    buf = ""
    start = None
    for w in words:
        if start is None:
            start = w.start
        buf += w.word
        if buf.rstrip()[-1:] in sentence_enders:
            sentences.append((start, buf.strip()))
            buf = ""
            start = None
    if buf.strip():
        sentences.append((start or 0.0, buf.strip()))
    return sentences


def fmt(t):
    m, s = divmod(int(t), 60)
    return f"{m:02d}:{s:02d}"


def write_outputs(sentences, stem):
    key_path = f"{stem}.transcript.txt"
    work_path = f"{stem}.dictation.txt"
    with open(key_path, "w", encoding="utf-8") as f:
        for start, text in sentences:
            f.write(f"[{fmt(start)}] {text}\n")
    with open(work_path, "w", encoding="utf-8") as f:
        for start, _ in sentences:
            f.write(f"[{fmt(start)}] \n\n")
    return key_path, work_path


def main():
    p = argparse.ArgumentParser(description="prep japanese audio for dictation practice")
    p.add_argument("source", help="youtube url or local audio/video file")
    p.add_argument("--model", default="large-v3")
    p.add_argument("--out", default="dictation", help="output filename stem")
    args = p.parse_args()

    audio_path = get_audio(args.source, args.out)
    words = transcribe(audio_path, args.model)
    sentences = to_sentences(words)
    if not sentences:
        sys.exit("no speech detected")

    key_path, work_path = write_outputs(sentences, args.out)
    print(f"wrote {len(sentences)} sentences")
    print(f"audio:      {audio_path}")
    print(f"worksheet:  {work_path}")
    print(f"answer key: {key_path}")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Generate bundled offline Turkish MP3 clips for the male and female Piper voices."""
import hashlib
import json
import re
import subprocess
import unicodedata
import wave
from pathlib import Path
from piper import PiperVoice

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio"
MODELS = {
    "male": (ROOT / "models" / "tr_TR-fahrettin-medium.onnx", "Fahrettin — Piper Turkish medium"),
    "female": (ROOT / "models" / "ilkiz.onnx", "İlkiz — Piper Turkish medium"),
}
AUDIO.mkdir(exist_ok=True)

def norm(value):
    value = unicodedata.normalize("NFKC", value)
    value = value.translate(str.maketrans({"I": "ı", "İ": "i"})).lower().strip()
    value = re.sub(r'^[.,!?;:()"“”]+|[.,!?;:()"“”]+$', "", value)
    return re.sub(r" +", " ", value)

def main():
    for model, _ in MODELS.values():
        if not model.exists():
            raise FileNotFoundError(f"Missing Piper model: {model}")
    source = (ROOT / "app.js").read_text(encoding="utf-8")
    start = source.index("const L=") + len("const L=")
    end = source.index(";\nconst ALPHABET_NAMES=", start)
    lessons = json.loads(source[start:end])
    names_match = re.search(r"const ALPHABET_NAMES=(\[.*?\]);", source)
    if not names_match:
        raise RuntimeError("Missing canonical Turkish alphabet letter names")
    alphabet_names = dict(json.loads(names_match.group(1)))
    wanted = {}
    for lesson in lessons:
        for phrase, _ in lesson.get("w", []):
            key = norm(phrase)
            spoken = alphabet_names.get(phrase, phrase) if lesson.get("t") == "الأبجدية التركية" else phrase
            if key:
                wanted.setdefault(key, spoken)
        for phrase, _ in lesson.get("examples", []):
            key = norm(phrase)
            if key:
                wanted.setdefault(key, phrase)

    manifest = {}
    for gender, (model_path, voice_name) in MODELS.items():
        voice = PiperVoice.load(str(model_path))
        for key, phrase in wanted.items():
            filename = gender + "-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:16] + ".mp3"
            target = AUDIO / filename
            temporary = AUDIO / (filename + ".wav")
            with wave.open(str(temporary), "wb") as wav_file:
                voice.synthesize_wav(phrase, wav_file)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(temporary), "-codec:a", "libmp3lame", "-qscale:a", "4", str(target)], check=True)
            temporary.unlink()
            manifest.setdefault(key, {})[gender] = {
                "file": "./audio/" + filename,
                "text": phrase,
                "type": "synthetic",
                "voice": voice_name,
                "gender": gender
            }

    (AUDIO / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    credits = [
        "Türkçe Akademi — audio credits",
        "All Turkish pronunciation clips are pre-generated neural TTS files bundled with the app; no device TTS engine or network is required.",
        "Male voice: tr_TR-fahrettin-medium (Piper); model card/license must be checked at the source URL below.",
        "Female voice: İlkiz (Piper), MIT license per model card.",
        "Female model: https://huggingface.co/ilkeraktuna/piper-tts-tr-ilkiz-medium",
        "Male model: https://huggingface.co/rhasspy/piper-voices/tree/1af0d6b01d3dbe698a426f0c3424650ef77fc131/tr/tr_TR/fahrettin/medium",
        "Piper project: https://github.com/rhasspy/piper",
        ""
    ]
    (AUDIO / "CREDITS.txt").write_text("\n".join(credits), encoding="utf-8")
    print(f"Generated {len(manifest)} Turkish phrases in two bundled voices ({len(manifest) * 2} MP3 files).")

if __name__ == "__main__":
    main()

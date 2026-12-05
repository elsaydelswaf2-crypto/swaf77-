#!/usr/bin/env python3
"""Validate every bundled Turkish phrase exists in both offline voice sets."""
import json
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio"
SOURCE = (ROOT / "app.js").read_text(encoding="utf-8")

def norm(value):
    value = unicodedata.normalize("NFKC", value)
    value = value.translate(str.maketrans({"I": "ı", "İ": "i"})).lower().strip()
    value = re.sub(r'^[.,!?;:()"“”]+|[.,!?;:()"“”]+$', "", value)
    return re.sub(r" +", " ", value)

start = SOURCE.index("const L=") + len("const L=")
end = SOURCE.index(";\nconst ALPHABET_NAMES=", start)
lessons = json.loads(SOURCE[start:end])
match = re.search(r"const ALPHABET_NAMES=(\[.*?\]);", SOURCE)
assert match, "Missing canonical Turkish alphabet names"
alphabet_names = dict(json.loads(match.group(1)))
expected = {}
for lesson in lessons:
    for phrase, _ in lesson.get("w", []):
        key = norm(phrase)
        spoken = alphabet_names.get(phrase, phrase) if lesson.get("t") == "الأبجدية التركية" else phrase
        if key:
            expected.setdefault(key, spoken)
    for phrase, _ in lesson.get("examples", []):
        key = norm(phrase)
        if key:
            expected.setdefault(key, phrase)

manifest_path = AUDIO / "manifest.json"
assert manifest_path.is_file(), "Generated audio manifest is missing"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
assert set(manifest) == set(expected), f"Missing or unexpected phrases: {sorted(set(expected) ^ set(manifest))[:10]}"
used_files = set()
for key, phrase in expected.items():
    for gender, voice_name in (("male", "Fahrettin — Piper Turkish medium"), ("female", "İlkiz — Piper Turkish medium")):
        item = manifest[key].get(gender, {})
        assert item.get("text") == phrase, f"Wrong spoken text for {gender}/{key!r}"
        assert item.get("type") == "synthetic" and item.get("gender") == gender, f"Wrong voice metadata for {gender}/{key!r}"
        assert item.get("voice") == voice_name, f"Unexpected voice for {gender}/{key!r}"
        rel = item.get("file", "")
        assert rel.startswith("./audio/") and "/" not in rel[len("./audio/"):] and rel.endswith(".mp3"), f"Invalid path: {rel!r}"
        audio_file = ROOT / rel.removeprefix("./")
        assert audio_file.is_file() and audio_file.stat().st_size > 1024, f"Missing/empty audio: {rel}"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio_file), "-f", "null", "-"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        used_files.add(audio_file.name)
actual_files = {p.name for p in AUDIO.glob("*.mp3")}
assert actual_files == used_files, f"Orphaned MP3 files: {sorted(actual_files ^ used_files)[:10]}"
credits = (AUDIO / "CREDITS.txt").read_text(encoding="utf-8")
assert "device TTS engine" in credits and "MIT" in credits
print(f"PASS: {len(manifest)} phrases have valid male and female offline MP3 clips ({len(used_files)} files).")

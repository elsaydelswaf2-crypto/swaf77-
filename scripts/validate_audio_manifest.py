#!/usr/bin/env python3
"""Validate generated Turkish audio against every vocabulary item in app.js."""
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
    value = re.sub(r'^[.,!?;:()\"“”]+|[.,!?;:()\"“”]+$', "", value)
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
    # Unit playback includes examples; validate their generated Turkish clips too.
    for phrase, _ in lesson.get("examples", []):
        key = norm(phrase)
        if key:
            expected.setdefault(key, phrase)

manifest_path = AUDIO / "manifest.json"
assert manifest_path.is_file(), "Generated audio manifest is missing"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
missing = sorted(set(expected) - set(manifest))
unexpected = sorted(set(manifest) - set(expected))
assert not missing, f"Missing audio entries: {missing[:10]}"
assert not unexpected, f"Unexpected audio entries: {unexpected[:10]}"
used_files = set()
for key, phrase in expected.items():
    item = manifest[key]
    assert item.get("text") == phrase, f"Wrong spoken text for {key!r}"
    assert item.get("type") == "synthetic", f"Audio type is not disclosed as synthetic: {key!r}"
    assert item.get("voice") == "Fahrettin — Piper Turkish medium", f"Unexpected voice metadata: {key!r}"
    rel = item.get("file", "")
    assert rel.startswith("./audio/") and "/" not in rel[len("./audio/"):] and rel.endswith(".mp3"), f"Unsafe or invalid audio path: {rel!r}"
    audio_file = ROOT / rel.removeprefix("./")
    assert audio_file.is_file() and audio_file.stat().st_size > 1024, f"Missing or empty audio file: {rel}"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio_file), "-f", "null", "-"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    used_files.add(audio_file.name)

actual_files = {p.name for p in AUDIO.glob("*.mp3")}
assert actual_files == used_files, f"Orphaned/unreferenced MP3 files: {sorted(actual_files ^ used_files)[:10]}"
credits = (AUDIO / "CREDITS.txt").read_text(encoding="utf-8")
assert "NOT recordings of a teacher" in credits and "Piper" in credits
print(f"PASS: {len(manifest)} synthetic Turkish audio files match all vocabulary entries; no missing, orphaned, or mislabeled clips.")

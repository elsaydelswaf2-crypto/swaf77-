#!/usr/bin/env python3
"""Regression checks for beginner language curriculum and local-only behavior."""
import json, re
from pathlib import Path
source=Path("app.js").read_text(encoding="utf-8")
html=Path("index.html").read_text(encoding="utf-8")
start=source.index("const L=")+len("const L=")
end=source.index(";\nconst ALPHABET_NAMES=",start)
tr=json.loads(source[start:end])
expected=["A a","B b","C c","Ç ç","D d","E e","F f","G g","Ğ ğ","H h","I ı","İ i","J j","K k","L l","M m","N n","O o","Ö ö","P p","R r","S s","Ş ş","T t","U u","Ü ü","V v","Y y","Z z"]
alphabet=next(x for x in tr if x["t"]=="الأبجدية التركية")
assert tr[0]["t"]=="الأرقام من 1 إلى 100" and len(tr[0]["w"])==100
expected_teens=["On","On bir","On iki","On üç","On dört","On beş","On altı","On yedi","On sekiz","On dokuz"]
assert [item[0] for item in tr[0]["w"][9:19]]==expected_teens
home=next(x for x in tr if x["t"]=="المنزل والغرف")
assert ["Odamda bir yatak var.","يوجد سرير في غرفتي."] in home["examples"]
assert tr[1] is alphabet and [x[0] for x in alphabet["w"]]==expected
m=re.search(r"const ALPHABET_NAMES=(\[.*?\]);",source,re.S); assert m
names=dict(json.loads(m.group(1)))
assert set(names)==set(expected) and names["A a"]=="a" and names["Ğ ğ"]=="yumuşak ge"
for lesson in tr: assert len(lesson.get("w",[]))>=12 and len(lesson.get("q",[]))>=5
m=re.search(r"const EN_MORE=(\[.*?\]);",source,re.S); assert m
en_more=json.loads(m.group(1)); assert len(en_more)>=14
for lesson in en_more: assert len(lesson[2])>=12 and len(lesson[3])>=2
m=re.search(r"const AR=makeExtraLessons\((\[.*\]),\"ar\"\);",source,re.S); assert m
ar=json.loads(m.group(1)); assert len(ar)>=18
for lesson in ar: assert len(lesson[2])>=12 and len(lesson[3])>=2
assert "function lessons(){return course===\"tr\"?L:course===\"en\"?EN:AR}" in source
assert "course=direction===\"tr-ar\"?\"tr\":direction===\"en-ar\"?\"en\":\"ar\";" in source
for pair in ["tr-ar","en-ar","ar-en"]: assert pair in html
assert 'option value="ar">العربية' in html and 'id="englishVoicePicker"' in html
assert 'id="previewTarget"' in html and 'id="previewMeaning"' in html
assert 'synth.addEventListener?.("voiceschanged",retry,{once:true})' in source and 'synth.resume()' in source and 'queueUtterance.rate=rate' in source and 'queueAudio.playbackRate=Math.max(rate,0.78)' in source
assert 'rate:0.68' in source and 'rate:0.74' in source
assert 'function pushAudioPair(t0,t1,ll,p){queue.push({text:t0,lang:ll[0],clip:p[0],rate:0.68},{text:t1,lang:ll[1],clip:p[1],rate:0.74})}' in source
assert 'audioOrderPicker' not in source and 'audioOrderPicker' not in html
assert 'الأرقام من 1 إلى 100' in source
assert 'speechSynthesis.cancel()' in source and 'audioKey(clipKey)' in source
assert 'https://wa.me/?text=' not in source and 'copyShare' not in html and 'shareStatus' not in html
assert 'location.href="https://wa.me/' not in source and 'navigator.share' not in source and 'mailto:' not in source
assert 'navigator.share' not in source and 'mailto:' not in source
for id in ["arabicVoicePicker","arabicVoiceHint","englishVoicePicker","englishVoiceHint"]: assert id in html
assert "voiceURI" in source and "selectedSystemVoice" in source and "pushAudioPair" in source and "Math.max(rate,0.78)" in source and "syncMediaSession" in source
assert 'id="previewTurkishVoice"' in html and "previewSelected(\"tr-TR\",\"Merhaba\",0.68)" in source
assert "ليس تسجيلًا بشريًا" in source and "ta-turkish-voice" in source
assert "audioOrderPicker" not in source and "audioOrderPicker" not in html
assert 'const C="learn-languages-v21"' in Path("sw.js").read_text(encoding="utf-8")
manifest=json.loads(Path("manifest.webmanifest").read_text(encoding="utf-8"))
assert manifest["name"]=="تعلم لغات"
print(f"PASS: {len(tr)} Turkish, {4+len(en_more)} English, {len(ar)} Arabic lessons; 29 Turkish letters; slower paired audio; three courses.")

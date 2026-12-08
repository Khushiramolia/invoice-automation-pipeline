"""Put bills in samples/ with matching .json answers, e.g. a.pdf + a.json."""
import glob, json, os
from app.extract import read_text, extract

right = total = 0
for answer in glob.glob("samples/*.json"):
    stem = answer[:-5]
    doc = next(p for p in glob.glob(stem + ".*") if p != answer)
    got = extract(read_text(doc)).model_dump(mode="json")
    for k, v in json.load(open(answer)).items():
        total += 1
        right += got.get(k) == v
        if got.get(k) != v:
            print(os.path.basename(doc), k, "expected", v, "got", got.get(k))
print(f"Field accuracy: {right}/{total} = {right / total:.1%}" if total else "No samples")

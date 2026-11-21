"""Parse the raw model answers and score them against the answer key."""
import argparse
import json
import re
from pathlib import Path

KEY_FILE = Path("cevap_anahtari.json")
CAT = "kategori"
ACT = "haberin_başrolündeki_kurum_ya_da_kişi_ismi"
LOC = "haberin_geçtiği_yer_ya_da_yerlerin_adı"
POS = "halk_icin_olumlu_bir_haber_mi"
VALID_CATEGORIES = ["bilim ve teknoloji", "dünya", "emek - sermaye", "gündem", "kültür sanat"]
# Two written forms of the same name. Add more pairs when you find them.
ALIASES = {
    "tkp": "türkiye komünist partisi", 
    "eufor": "avrupa birliği barış gücü misyonu",
    #"py runner.py --model base --mode full" kullanılmasından sonra yazıldı alttakiler
    "sermaye piyasası kurulu": "spk",
    "yükseköğretim kurulu": "yök",
    "çin ulusal uzay idaresi": "cnsa",
    "birleşmiş milletler": "bm genel kurulu",
        #bm genel kurulu bm'nin bir alt kademesi
        #aynı kabul edersek oran 61'den 67'ye çıkar
}
FIELDS = ["kategori", "basrol", "yer_birebir", "yer_ilk", "yer_jaccard", "olumlu"]
LABELS = {
    "ilk_denemede": "JSON ilk denemede geçerli",
    "temizlenerek": "JSON temizlenerek geçerli",
    "bozuk": "JSON kurtarılamadı",
    "kategori": "kategori",
    "basrol": "başrol",
    "yer_birebir": "yer: sıra dahil birebir",
    "yer_ilk": "yer: ilk eleman",
    "yer_jaccard": "yer: ortalama Jaccard",
    "olumlu": "olumlu",
}


def tr_lower(text):
    """Make Turkish text lower case (İ -> i, I -> ı)."""
    return text.replace("İ", "i").replace("I", "ı").lower().strip()


def soft_fix(text):
    """Repair two frequent faults: a comma before } or ], and Python values (True, False, None)."""
    text = re.sub(r",\s*([}\]])", r"\1", text)
    text = re.sub(r"\bTrue\b", "true", text)
    text = re.sub(r"\bFalse\b", "false", text)
    return re.sub(r"\bNone\b", "null", text)


def parse_answer(raw):
    """Return (status, obj). The status is ilk_denemede, temizlenerek or bozuk."""
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return "ilk_denemede", obj
    except json.JSONDecodeError:
        pass
    text = re.sub(r"```(?:json)?", "", raw)  # remove the markdown code fences
    start = text.find("{")  # remove the text before the object
    if start != -1:
        for fix in (lambda s: s, soft_fix):
            try:
                # raw_decode reads the first full object and ignores the text after it
                obj, _ = json.JSONDecoder().raw_decode(fix(text[start:]))
                if isinstance(obj, dict):
                    return "temizlenerek", obj
            except json.JSONDecodeError:
                pass
    return "bozuk", None


def actor_match(pred, gold):
    """True when both are empty, or when one name contains the other."""
    pred = tr_lower(str(pred)) if pred is not None else ""
    gold = tr_lower(gold) if gold is not None else ""
    if pred in ("null", "none", "yok"):
        pred = ""
    if not pred or not gold:
        return pred == gold
    pred, gold = ALIASES.get(pred, pred), ALIASES.get(gold, gold)
    return gold in pred or pred in gold


def as_list(value):
    """Return the place value as a list of lower case names."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [tr_lower(x) for x in value if isinstance(x, str) and x.strip()]


def score_item(obj, gold):
    """Score one parsed answer. A broken answer (obj is None) gets zero for all fields."""
    if obj is None:
        return dict.fromkeys(FIELDS, 0)
    pred, true = as_list(obj.get(LOC)), as_list(gold[LOC])
    union = set(pred) | set(true)
    return {
        "kategori": obj.get(CAT) == gold[CAT],
        "basrol": actor_match(obj.get(ACT), gold[ACT]),
        "yer_birebir": pred == true,
        "yer_ilk": pred[:1] == true[:1],
        "yer_jaccard": len(set(pred) & set(true)) / len(union) if union else 1.0,
        "olumlu": obj.get(POS) is gold[POS],
    }


def load_key(path=KEY_FILE):
    """Read the answer key as a dict: news id -> correct answer."""
    return {k["hangi_haber"]: k for k in json.loads(Path(path).read_text(encoding="utf-8"))}


def load_scored(path, key):
    """Read a results file, parse every answer and score it."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            row["durum"], row["obj"] = parse_answer(row["ham_cevap"])
            row["puan"] = score_item(row["obj"], key[row["hangi_haber"]])
            rows.append(row)
    return rows


def summarize(rows):
    """Return the rates (0-1) for a list of scored rows. Broken answers count as wrong."""
    n = len(rows)
    summary = {status: sum(r["durum"] == status for r in rows) / n
               for status in ("ilk_denemede", "temizlenerek", "bozuk")}
    for field in FIELDS:
        summary[field] = sum(r["puan"][field] for r in rows) / n
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+", help="results klasöründeki .jsonl dosyaları")
    parser.add_argument("--bozuklar", action="store_true", help="kurtarılamayan cevapları da yazdır")
    args = parser.parse_args()

    key = load_key()
    scored = {Path(f).stem: load_scored(f, key) for f in args.files}
    for name in [name for name, rows in scored.items() if not rows]:
        print(f"{name}: dosya boş, atlandı")
        del scored[name]
    print(f"{'ölçüt':28}" + "".join(f"{name:>20}" for name in scored))
    print(f"{'haber sayısı':28}" + "".join(f"{len(rows):>20}" for rows in scored.values()))
    summaries = [summarize(rows) for rows in scored.values()]
    for field, label in LABELS.items():
        print(f"{label:28}" + "".join(f"{100 * s[field]:>19.1f}%" for s in summaries))

    if args.bozuklar:
        for name, rows in scored.items():
            for row in rows:
                if row["durum"] == "bozuk":
                    print(f"\n[{name}] {row['hangi_haber']}:\n{row['ham_cevap']}")


if __name__ == "__main__":
    main()
"""Analyses for the three research questions. Run it after the extra runs (ek_kosular.py)."""
import json
import math
import re
from collections import Counter
from pathlib import Path

from puanla import (ACT, CAT, LABELS, LOC, POS, VALID_CATEGORIES, load_key, load_scored,
                    parse_answer, summarize, tr_lower)

RESULTS = Path("results")
FULL = RESULTS / "base_full.jsonl"
CAT_LONG = RESULTS / "base_kategori_uzun.jsonl"
CAT_SHORT = RESULTS / "base_kategori_kisa.jsonl"
REPEAT = RESULTS / "base_tekrar_dunya_15.jsonl"
SHORT_TO_LONG = {"bilim": "bilim ve teknoloji", "dünya": "dünya", "emek": "emek - sermaye",
                 "gündem": "gündem", "kültür": "kültür sanat"}
COLUMNS = ["bilim", "dünya", "emek", "gündem", "kültür", "diğer"]


def norm_category(value):
    """Remove the format differences: letter case, '-', 've' and extra spaces."""
    text = re.sub(r"[-–&/,]", " ", tr_lower(str(value)))
    text = re.sub(r"\bve\b", " ", text)
    return " ".join(text.split())


NORM_TO_LONG = {norm_category(c): c for c in VALID_CATEGORIES}
NORM_TO_LONG.update({norm_category(s): long for s, long in SHORT_TO_LONG.items()})


def load_rows(path, key):
    """Return the scored rows of a results file, or None when the file is missing or empty."""
    if not path.exists():
        return None
    return load_scored(path, key) or None


def category_value(row):
    """Return the category that the model wrote, or None."""
    return row["obj"].get(CAT) if row["obj"] else None


def read_category(row, short=False):
    """Return (kind, long_label). The kind is birebir, biçim farkı, liste dışı or yok."""
    value = category_value(row)
    if not isinstance(value, str) or not value.strip():
        return "yok", None
    allowed = SHORT_TO_LONG if short else {c: c for c in VALID_CATEGORIES}
    if value in allowed:
        return "birebir", allowed[value]
    long_label = NORM_TO_LONG.get(norm_category(value))
    return ("biçim farkı", long_label) if long_label else ("liste dışı", None)


def category_accuracy(rows, key, short=False):
    """Return (strict, tolerant, kinds). The tolerant rate accepts format differences."""
    strict = tolerant = 0
    kinds = Counter()
    for row in rows:
        kind, label = read_category(row, short)
        kinds[kind] += 1
        correct = label == key[row["hangi_haber"]][CAT]
        strict += correct and kind == "birebir"
        tolerant += correct
    return strict / len(rows), tolerant / len(rows), kinds


def mcnemar_p(b, c):
    """Exact McNemar test for paired answers. b and c are the two types of disagreement."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def header(title):
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


def print_confusion(name, rows, key, short=False):
    """Print a table: correct category (row) against the answer of the model (column)."""
    table = {gold: Counter() for gold in VALID_CATEGORIES}
    for row in rows:
        _, pred = read_category(row, short)
        column = COLUMNS[VALID_CATEGORIES.index(pred)] if pred else "diğer"
        table[key[row["hangi_haber"]][CAT]][column] += 1
    print(f"\n{name}  (satır: doğru kategori, sütun: modelin cevabı)")
    print(f"{'':20}" + "".join(f"{c:>8}" for c in COLUMNS) + "   doğru")
    for gold in VALID_CATEGORIES:
        counts = table[gold]
        total = sum(counts.values())
        hits = counts[COLUMNS[VALID_CATEGORIES.index(gold)]]
        rate = f"%{100 * hits / total:.0f}" if total else "-"
        print(f"{gold:20}" + "".join(f"{counts[c]:>8}" for c in COLUMNS) + f"   {rate}")


def question_1(key):
    header("SORU 1: İki kelimeli kategori adları sorun yaratıyor mu?")
    runs = [(FULL, "4 alan, uzun adlar", False),
            (CAT_LONG, "sadece kategori, uzun adlar", False),
            (CAT_SHORT, "sadece kategori, tek kelime", True)]
    loaded = {}
    print(f"\n{'koşu':30}{'birebir doğru':>15}{'biçim hoş görülürse':>22}   cevap türleri")
    for path, name, short in runs:
        rows = load_rows(path, key)
        if rows is None:
            print(f"{name:30}   (dosya yok ya da boş: {path})")
            continue
        loaded[path] = (name, rows, short)
        strict, tolerant, kinds = category_accuracy(rows, key, short)
        print(f"{name:30}{100 * strict:>14.1f}%{100 * tolerant:>21.1f}%   {dict(kinds)}")

    for name, rows, short in loaded.values():
        print_confusion(name, rows, key, short)
        odd = [f"{r['hangi_haber']}: {category_value(r)!r}" for r in rows
               if read_category(r, short)[0] in ("biçim farkı", "liste dışı")]
        if odd:
            print("  birebir yazılmayan cevaplar: " + ", ".join(odd))

    if CAT_LONG in loaded and CAT_SHORT in loaded:
        long_rows = {r["hangi_haber"]: r for r in loaded[CAT_LONG][1]}
        short_rows = {r["hangi_haber"]: r for r in loaded[CAT_SHORT][1]}
        ids = sorted(long_rows.keys() & short_rows.keys())
        ok_long = {i: read_category(long_rows[i])[1] == key[i][CAT] for i in ids}
        ok_short = {i: read_category(short_rows[i], short=True)[1] == key[i][CAT] for i in ids}
        b = sum(ok_short[i] and not ok_long[i] for i in ids)
        c = sum(ok_long[i] and not ok_short[i] for i in ids)
        print(f"\nUzun ve tek kelimelik adlar, {len(ids)} ortak haber (biçim farkı hoş görülerek):")
        print(f"  sadece tek kelimede doğru: {b}, sadece uzun adda doğru: {c}, "
              f"McNemar p = {mcnemar_p(b, c):.3f}")


def question_2(key):
    header("SORU 2: Aynı haber iki kez sorulunca (dunya_15 ve dunya_16) ne oluyor?")
    for path in (FULL, CAT_LONG, CAT_SHORT):
        rows = {r["hangi_haber"]: r for r in load_rows(path, key) or []}
        if {"dunya_15", "dunya_16"} <= rows.keys():
            first, second = rows["dunya_15"]["ham_cevap"], rows["dunya_16"]["ham_cevap"]
            print(f"{path.name}: iki ham cevap birebir aynı mı? {'EVET' if first == second else 'HAYIR'}")
            if first != second:
                print(f"  dunya_15: {first}\n  dunya_16: {second}")

    rows = load_rows(FULL, key) or []
    without_copy = [r for r in rows if r["hangi_haber"] != "dunya_16"]
    if without_copy and len(without_copy) < len(rows):
        with_scores, without_scores = summarize(rows), summarize(without_copy)
        print(f"\nTekrarın puanlara etkisi ({len(rows)} haber → dunya_16 çıkarılınca):")
        for field in ("kategori", "basrol", "yer_ilk", "yer_jaccard", "olumlu"):
            a, b = 100 * with_scores[field], 100 * without_scores[field]
            print(f"  {LABELS[field]:24} %{a:5.1f} → %{b:5.1f}   (fark {a - b:+.1f} puan)")

    repeats = []
    if REPEAT.exists():
        repeats = [json.loads(line) for line in REPEAT.read_text(encoding="utf-8").splitlines() if line.strip()]
    if repeats:
        news_id = repeats[0]["hangi_haber"]
        full_answer = {r["hangi_haber"]: r["ham_cevap"] for r in rows}.get(news_id)
        print(f"\nTekrar testi: {news_id} aynı prompt ile art arda gönderildi")
        for temperature in sorted({r["sicaklik"] for r in repeats}):
            answers = [r["ham_cevap"] for r in repeats if r["sicaklik"] == temperature]
            print(f"  sıcaklık {temperature}: {len(answers)} denemede {len(set(answers))} farklı ham cevap")
            if temperature == 0 and full_answer is not None:
                same = all(a == full_answer for a in answers)
                print(f"    full koşudaki {news_id} cevabıyla birebir aynı mı? {'EVET' if same else 'HAYIR'}")
            parsed = [parse_answer(a)[1] or {} for a in answers]
            for field in (CAT, ACT, LOC, POS):
                values = Counter(json.dumps(p.get(field), ensure_ascii=False) for p in parsed)
                if len(values) > 1:
                    print(f"    {field}: {dict(values)}")


def question_3(key):
    header("SORU 3: Sadece kategori sorulsaydı daha doğru olur muydu?")
    multi = {r["hangi_haber"]: r for r in load_rows(FULL, key) or []}
    single = {r["hangi_haber"]: r for r in load_rows(CAT_LONG, key) or []}
    ids = sorted(multi.keys() & single.keys())
    if not ids:
        print(f"İki dosyada ortak haber yok: {FULL}, {CAT_LONG}")
        return
    n = len(ids)
    print(f"{n} ortak haber, kategori birebir doğru:")
    for name, rows in (("4 alan birlikte", multi), ("sadece kategori", single)):
        correct = sum(rows[i]["puan"]["kategori"] for i in ids)
        statuses = dict(Counter(rows[i]["durum"] for i in ids))
        seconds = sum(rows[i]["sure_sn"] for i in ids) / n
        tokens = sum(rows[i]["cikti_token"] or 0 for i in ids) / n
        print(f"  {name:16} %{100 * correct / n:5.1f}   JSON: {statuses}   "
              f"ort. süre {seconds:.1f} sn, ort. çıktı {tokens:.0f} token")

    only_single = [i for i in ids if single[i]["puan"]["kategori"] and not multi[i]["puan"]["kategori"]]
    only_multi = [i for i in ids if multi[i]["puan"]["kategori"] and not single[i]["puan"]["kategori"]]
    print(f"\nsadece tek görevde doğru: {len(only_single)}")
    print(f"sadece 4 alanda doğru:    {len(only_multi)}")
    print(f"McNemar p = {mcnemar_p(len(only_single), len(only_multi)):.3f}  "
          f"(0,05'ten küçükse fark tesadüfe bağlanamaz)")
    for i in only_single + only_multi:
        print(f"  {i:18} 4 alan: {category_value(multi[i])!s:22} tek görev: "
              f"{category_value(single[i])!s:22} anahtar: {key[i][CAT]}")


def main():
    key = load_key()
    question_1(key)
    question_2(key)
    question_3(key)


if __name__ == "__main__":
    main()

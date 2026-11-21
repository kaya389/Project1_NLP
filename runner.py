"""Send the news items to an Ollama model in random order and save the raw answers."""
import argparse
import json
import random
import re
import time
import urllib.request
from pathlib import Path

DATASET = Path("news_dataset.txt")
RESULTS = Path("results")
OLLAMA_URL = "http://localhost:11434/api/chat"
NUM_CTX = 8192  # The longest news item is approx. 6000 tokens. A smaller value cuts the text.

MODELS = {
    "tr": "hf.co/yusufbaykaloglu/qwen3.5-4b-turkish-sft-gguf:Q4_K_M",
    "base": "hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M",
}
CATEGORIES = {
    "bilim ve teknoloji": "bilim_teknoloji",
    "dünya": "dunya",
    "emek - sermaye": "emek_sermaye",
    "gündem": "gundem",
    "kültür sanat": "kultur_sanat",
}

#format = json

SYSTEM_PROMPT = (
    "Sen Türkçe haberleri analiz eden bir asistansın. "
    "Her zaman yalnızca tek bir JSON nesnesi döndürürsün."
    "JSON haricinde herhangi bir metin dönmemelisin."
    "Haber Türkiye'de geçiyorsa listeye 'Türkiye'yi de ekle."
    "Kurum adları (BM, OECD gibi) yer sayılmaz."
)

USER_TEMPLATE = """Aşağıdaki haberi oku ve şu alanları içeren bir JSON nesnesi döndür:

{
  "kategori": "...",
  "haberin_başrolündeki_kurum_ya_da_kişi_ismi": "...",
  "haberin_geçtiği_yer_ya_da_yerlerin_adı": ["...", "..."],
  "halk_icin_olumlu_bir_haber_mi": true
}

Kurallar:
- kategori: Şu beş değerden biri olmalı: "bilim ve teknoloji", "dünya", "emek - sermaye", "gündem", "kültür sanat".
- haberin_başrolündeki_kurum_ya_da_kişi_ismi: Haberin merkezindeki tek kişi ya da kurum. Kişiyi tam adıyla, eksiz yaz (ör. "Donald Trump" ya da "Liman İşçileri"). Böyle biri yoksa null yaz.
- haberin_geçtiği_yer_ya_da_yerlerin_adı: Ülke, şehir ya da bölge adlarının listesi. Adları eksiz yaz ("ABD'de" değil "ABD"). Haberin bağlamına göre en önemliden en önemsize sırala, en fazla 4 yer yaz. Yer yoksa [] yaz.
- halk_icin_olumlu_bir_haber_mi: Haberdeki ana gelişme halkın lehineyse true, değilse false.

Cevabında JSON dışında hiçbir şey yazma.

HABER:
<<HABER>>"""


def load_news(path):
    """Read the dataset and return a list of (news_id, text) pairs."""
    news, prefix, current = [], None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s in CATEGORIES:
            prefix, current = CATEGORIES[s], None
        elif re.fullmatch(r'\d+"', s):
            current = {"id": f"{prefix}_{s[:-1]}", "lines": []}
            news.append(current)
        elif s != '"' and current is not None:
            current["lines"].append(s)
    return [(n["id"], "\n".join(n["lines"])) for n in news]


def pick_items(news, mode, seed):
    """Select the items for the run and put them in random order."""
    rng = random.Random(seed)
    if mode == "pilot":
        chosen = []
        for prefix in CATEGORIES.values():
            group = [n for n in news if n[0].rsplit("_", 1)[0] == prefix]
            chosen += rng.sample(group, 3)
    else:
        chosen = list(news)
    rng.shuffle(chosen)
    return chosen


def ask_model(model, text, temp=0):
    """Send one news item to Ollama and return the full response."""
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.replace("<<HABER>>", text)},
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": temp, "num_ctx": NUM_CTX},
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=1800) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--mode", choices=["pilot", "full"], default="pilot")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    news = load_news(DATASET)
    assert len(news) == 100, f"expected 100 news items, found {len(news)}"
    items = pick_items(news, args.mode, args.seed)

    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / f"{args.model}_{args.mode}.jsonl"
    done = set()
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line:
                done.add(json.loads(line)["hangi_haber"])

    with out_path.open("a", encoding="utf-8") as out:
        for order, (news_id, text) in enumerate(items, 1):
            if news_id in done:
                continue
            start = time.time()
            answer = ask_model(MODELS[args.model], text)
            record = {
                "sira": order,
                "hangi_haber": news_id,
                "model": MODELS[args.model],
                "ham_cevap": answer["message"]["content"],
                "sure_sn": round(time.time() - start, 1),
                "girdi_token": answer.get("prompt_eval_count"),
                "cikti_token": answer.get("eval_count"),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            warn = "  UYARI: metin kesilmiş olabilir" if (record["girdi_token"] or 0) >= NUM_CTX - 50 else ""
            print(f"[{order}/{len(items)}] {news_id}  {record['sure_sn']} sn{warn}")


if __name__ == "__main__":
    main()

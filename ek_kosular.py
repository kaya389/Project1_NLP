"""Extra runs for the three research questions: category-only prompts and repeated questions."""
import argparse
import json
import time
import urllib.request

from runner import (DATASET, MODELS, NUM_CTX, OLLAMA_URL, RESULTS, SYSTEM_PROMPT,
                    USER_TEMPLATE, load_news, pick_items)

LABELS = {
    "uzun": ["bilim ve teknoloji", "dünya", "emek - sermaye", "gündem", "kültür sanat"],
    "kisa": ["bilim", "dünya", "emek", "gündem", "kültür"],
}
CATEGORY_SYSTEM = (
    "Sen Türkçe haberleri analiz eden bir asistansın. "
    "Her zaman yalnızca tek bir JSON nesnesi döndürürsün. "
    "JSON haricinde herhangi bir metin dönmemelisin."
)
CATEGORY_TEMPLATE = """Aşağıdaki haberi oku ve şu alanı içeren bir JSON nesnesi döndür:

{
  "kategori": "..."
}

Kurallar:
- kategori: Şu beş değerden biri olmalı: <<ETIKETLER>>.

Cevabında JSON dışında hiçbir şey yazma.

HABER:
<<HABER>>"""


def ask(model, system, user, temperature):
    """Send one chat request to Ollama and return the full response."""
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "think": False,
        "options": {"temperature": temperature, "num_ctx": NUM_CTX},
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=1800) as response:
        return json.loads(response.read().decode("utf-8"))


def make_row(answer, start, **fields):
    """Make one output line from an Ollama response."""
    return {
        **fields,
        "ham_cevap": answer["message"]["content"],
        "sure_sn": round(time.time() - start, 1),
        "girdi_token": answer.get("prompt_eval_count"),
        "cikti_token": answer.get("eval_count"),
    }


def run_category(args):
    """Ask only for the category, for all 100 news items (questions 1 and 3)."""
    labels = ", ".join(f'"{label}"' for label in LABELS[args.etiket])
    template = CATEGORY_TEMPLATE.replace("<<ETIKETLER>>", labels)
    items = pick_items(load_news(DATASET), "full", args.seed)

    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / f"{args.model}_kategori_{args.etiket}.jsonl"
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
            answer = ask(MODELS[args.model], CATEGORY_SYSTEM, template.replace("<<HABER>>", text), 0)
            row = make_row(answer, start, sira=order, hangi_haber=news_id,
                           model=MODELS[args.model], etiket=args.etiket)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(f"[{order}/{len(items)}] {news_id}  {row['sure_sn']} sn")


def run_repeat(args):
    """Send the same news item many times with the full-run prompt (question 2)."""
    text = dict(load_news(DATASET))[args.haber]
    user = USER_TEMPLATE.replace("<<HABER>>", text)

    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / f"{args.model}_tekrar_{args.haber}.jsonl"
    with out_path.open("w", encoding="utf-8") as out:
        for temperature in (0, 0.8):  # 0.8 is the default temperature of Ollama
            for attempt in range(1, args.kez + 1):
                start = time.time()
                answer = ask(MODELS[args.model], SYSTEM_PROMPT, user, temperature)
                row = make_row(answer, start, hangi_haber=args.haber, model=MODELS[args.model],
                               sicaklik=temperature, deneme=attempt)
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
                print(f"sıcaklık {temperature}  deneme {attempt}/{args.kez}  {row['sure_sn']} sn")


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--model", choices=MODELS, default="base")
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="komut", required=True)

    category = commands.add_parser("kategori", parents=[common], help="sadece kategoriyi sor (soru 1 ve 3)")
    category.add_argument("--etiket", choices=LABELS, default="uzun")
    category.add_argument("--seed", type=int, default=42)

    repeat = commands.add_parser("tekrar", parents=[common], help="aynı haberi tekrar tekrar sor (soru 2)")
    repeat.add_argument("--haber", default="dunya_15")
    repeat.add_argument("--kez", type=int, default=5)

    args = parser.parse_args()
    if args.komut == "kategori":
        run_category(args)
    else:
        run_repeat(args)


if __name__ == "__main__":
    main()

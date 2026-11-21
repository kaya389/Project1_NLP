"""Run the same samples in two settings and at different temperatures, and show the raw output."""

import argparse
import json
from pathlib import Path

from puanla import load_key, parse_answer
from runner import DATASET, MODELS, ask_model, load_news

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ids", nargs="*", default=[])
    parser.add_argument("--files", nargs="*", default=[])
    parser.add_argument("--settings", nargs="+", choices=["prompt", "schema"], default=["prompt", "schema"])
    parser.add_argument("--temps", nargs="+", type=float, default=[0.0])
    parser.add_argument("--seed", type=int, default=42)
    
    args = parser.parse_args()
    
    news, key = dict(load_news(DATASET)), load_key()
    
    samples = [(i, news[i]) for i in args.ids]
    samples += [(Path(f).stem, Path(f).read_text(encoding="utf-8")) for f in args.files]
    
    for name, text in samples:
        for setting in args.settings:
            for temp in args.temps:
                answer = ask_model(MODELS["base"], text, temp)
                
                raw = answer["message"]["content"]
                
                status, obj = parse_answer(raw)

                print(f"\n=== {name} | {setting} | T={temp}")
                
                print("RAW  :", repr(raw))
                                
                print("model:", json.dumps(obj, ensure_ascii=False))
                
                if name in key:
                    print("gold :", json.dumps(key[name], ensure_ascii=False))

if __name__ == "__main__":
    main()

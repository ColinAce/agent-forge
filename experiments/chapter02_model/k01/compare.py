"""固定样本小型比较，不把格式成功率当成语义正确率。"""

import json
from pathlib import Path

from .errors import error_kind
from .structured import extract


def semantic_match(task, sample):
    return (task.intent == sample["intent"]
            and task.needs_clarification == sample["needs_clarification"]
            and {(e.name, e.kind) for e in task.entities} == {tuple(e) for e in sample["entities"]}
            and set(task.constraints) == set(sample["constraints"]))


def run(cfg, args):
    data = json.loads(Path(__file__).with_name("samples.json").read_text(encoding="utf-8"))
    modes = ["prompt", "json", "schema", "tool", "langchain"] if args.all_modes else [args.mode]
    for mode in modes:
        valid = semantic = 0
        rows = []
        for sample in data:
            try:
                task, meta = extract(cfg, mode=mode, prompt=sample["prompt"])
                valid += 1
                correct = semantic_match(task, sample)
                semantic += int(correct)
                rows.append({"case_id": sample["id"], "validated": True,
                             "semantic_match": correct, "meta": meta})
            except Exception as exc:
                rows.append({"case_id": sample["id"], "validated": False,
                             "error": error_kind(exc)})
        print(json.dumps({"mode": mode, "offline": not cfg.live, "cases": rows,
              "structure_and_business_pass": f"{valid}/{len(data)}",
              "semantic_exact_match": f"{semantic}/{len(data)}"}, ensure_ascii=False, indent=2))
    print("离线响应固定，语义故意不随输入变化；不能把模拟结果当真实模型成绩。")
    print("3条样本仅用于教学冒烟；同一模型多次重复、大样本和人工标注后才能形成质量结论。")

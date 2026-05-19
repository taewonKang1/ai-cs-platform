"""Evaluate a goldset against the configured RAG agent."""
import argparse
import asyncio
import json

from app.agents.rag_agent import RAGAgent
from app.evaluation.goldset import GoldsetEvaluator, GoldsetLoader


async def run(path: str, summary_only: bool) -> None:
    questions = GoldsetLoader().load(path)
    report = await GoldsetEvaluator().evaluate(RAGAgent(), questions)
    if summary_only:
        report = {key: value for key, value in report.items() if key != "rows"}
    print(json.dumps(report, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goldset", default="samples/goldset_megacommerce_300.jsonl")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.goldset, args.summary_only))


if __name__ == "__main__":
    main()

"""Run a small RAG smoke query against the configured vector store."""
import argparse
import asyncio
import json

from app.agents.rag_agent import RAGAgent


async def smoke(query: str, tenant_id: str, intent: str) -> None:
    result = await RAGAgent().execute(
        trace_id="smoke_rag",
        tenant_id=tenant_id,
        conversation_id="smoke_conversation",
        masked_message=query,
        intent=intent,
        feature_flags={"rag_answer": True},
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="환불은 상품 수령 후 며칠 이내 가능한가요?")
    parser.add_argument("--tenant-id", default="mall_001")
    parser.add_argument("--intent", default="REFUND_REQUEST")
    args = parser.parse_args()

    asyncio.run(smoke(args.query, args.tenant_id, args.intent))


if __name__ == "__main__":
    main()

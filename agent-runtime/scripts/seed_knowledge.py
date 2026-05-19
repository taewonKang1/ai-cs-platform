"""Seed knowledge documents into the configured vector store."""
import argparse
import asyncio
import json
from pathlib import Path

from app.knowledge.indexing_service import KnowledgeIndexingService
from app.schemas.knowledge import KnowledgeIndexRequest


async def seed(path: Path, tenant_id: str | None) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if tenant_id:
        payload["tenantId"] = tenant_id

    request = KnowledgeIndexRequest(**payload)
    response = await KnowledgeIndexingService().index(request)
    print(json.dumps(response.model_dump(by_alias=True), ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file",
        default="samples/megacommerce_korea_faq.json",
        help="Path to a KnowledgeIndexRequest JSON file.",
    )
    parser.add_argument(
        "--tenant-id",
        default=None,
        help="Override tenantId in the seed file.",
    )
    args = parser.parse_args()

    asyncio.run(seed(Path(args.file), args.tenant_id))


if __name__ == "__main__":
    main()

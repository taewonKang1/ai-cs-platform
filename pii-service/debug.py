import asyncio
import sys
sys.path.insert(0, '.')

from app.services.pii_service import PIIService
from app.schemas.pii import MaskRequest
from app.recognizers.phone_recognizer import PhoneRecognizer
import re

async def main():
    # Test regex directly
    pattern = r"\b010[-\s]?\d{4}[-\s]?\d{4}\b"
    text = "연락처는 010-1234-5678입니다."
    compiled = re.compile(pattern)
    matches = list(compiled.finditer(text))
    print("Regex matches:", matches)
    for match in matches:
        print("Match:", match.group(), "start:", match.start(), "end:", match.end())

    # Test phone recognition directly
    recognizer = PhoneRecognizer()
    context = {"language": "ko", "tenant_id": "test_tenant"}

    entities = recognizer.recognize(text, context)
    print("Phone recognizer entities:", entities)

    # Test service
    service = PIIService()

    request = MaskRequest(
        trace_id="test_001",
        tenant_id="test_tenant",
        text=text,
        language="ko"
    )

    result = await service.mask_text(request)
    print("Result:", result)
    print("Has PII:", result.has_pii)
    print("Masked text:", result.masked_text)
    print("Entities:", result.entities)

asyncio.run(main())
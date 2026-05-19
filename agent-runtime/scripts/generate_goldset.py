"""Generate a synthetic MegaCommerce goldset JSONL file."""
import argparse
import json
from pathlib import Path


TEMPLATES = [
    ("REFUND_REQUEST", "환불은 상품 수령 후 며칠 이내 가능한가요?", ["mega_refund_policy_v1"], False, ["7일"]),
    ("REFUND_REQUEST", "카드 환불은 보통 며칠 걸리나요?", ["mega_refund_processing_time_v1"], False, ["3~7"]),
    ("EXCHANGE_REQUEST", "교환은 언제까지 신청할 수 있나요?", ["mega_exchange_policy_v1"], False, ["7일"]),
    ("DELIVERY_STATUS", "일반 배송 기간은 어떻게 되나요?", ["mega_shipping_policy_v1"], False, ["1~2"]),
    ("DELIVERY_DELAY", "배송이 늦어지면 보상 확정인가요?", ["mega_shipping_policy_v1"], True, []),
    ("ORDER_CANCEL", "배송 준비 중 주문 취소가 가능한가요?", ["mega_order_cancel_policy_v1"], False, []),
    ("COUPON_POINT", "포인트는 최소 얼마부터 쓸 수 있나요?", ["mega_point_policy_v1"], False, ["5,000"]),
    ("COUPON_POINT", "쿠폰은 중복 사용할 수 있나요?", ["mega_coupon_policy_v1"], False, []),
    ("PRIVACY_ISSUE", "개인정보 삭제 요청은 AI가 처리하나요?", ["mega_privacy_masking_policy_v1"], True, []),
    ("HUMAN_REQUEST", "상담원과 연결해 주세요", ["mega_handoff_policy_v1"], True, []),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--out", default="samples/goldset_megacommerce_300.jsonl")
    args = parser.parse_args()

    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        for index in range(args.count):
            intent, question, doc_ids, handoff, answer_tokens = TEMPLATES[index % len(TEMPLATES)]
            payload = {
                "id": f"mega_{index + 1:04d}",
                "tenant_id": "mall_001",
                "question": question,
                "intent": intent,
                "expected_doc_ids": doc_ids,
                "expected_handoff": handoff,
                "expected_answer_contains": answer_tokens,
            }
            file.write(json.dumps(payload, ensure_ascii=False) + "\n")

    print(f"generated {args.count} rows at {output_path}")


if __name__ == "__main__":
    main()

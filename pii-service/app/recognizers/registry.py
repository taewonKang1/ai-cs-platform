# Registers default and high-recall recognizer instances for the PII pipeline.
from app.recognizers.address_recognizer import AddressRecognizer
from app.recognizers.base import BaseRecognizer
from app.recognizers.card_recognizer import CardRecognizer
from app.recognizers.commerce_recognizers import (
    DeliverySecretRecognizer,
    KakaoIdRecognizer,
    MemberIdRecognizer,
    OrderIdRecognizer,
    TrackingNoRecognizer,
)
from app.recognizers.email_recognizer import EmailRecognizer
from app.recognizers.financial_recognizers import AccountRecognizer, BankRecognizer
from app.recognizers.high_recall_recognizer import HighRecallRecognizer
from app.recognizers.identity_recognizers import (
    BusinessNoRecognizer,
    DriverLicenseRecognizer,
    PassportRecognizer,
)
from app.recognizers.name_recognizer import NameRecognizer
from app.recognizers.phone_recognizer import PhoneRecognizer
from app.recognizers.rrn_recognizer import RRNRecognizer


def default_recognizers() -> list[BaseRecognizer]:
    return [
        PhoneRecognizer(),
        EmailRecognizer(),
        RRNRecognizer(),
        CardRecognizer(),
        BusinessNoRecognizer(),
        PassportRecognizer(),
        DriverLicenseRecognizer(),
        AccountRecognizer(),
        BankRecognizer(),
        TrackingNoRecognizer(),
        OrderIdRecognizer(),
        MemberIdRecognizer(),
        KakaoIdRecognizer(),
        DeliverySecretRecognizer(),
        AddressRecognizer(),
        NameRecognizer(),
    ]


def high_recall_recognizers() -> list[BaseRecognizer]:
    return [HighRecallRecognizer()]

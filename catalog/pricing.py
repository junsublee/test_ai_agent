"""회원가: 회원 등급의 할인율과 그 할인율을 적용한 금액. 모든 화면이 여기를 거친다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%). 모르는 등급은 0이다. 설정을 바꾸면 따라가도록 부를 때마다 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 없으면 정가 그대로, 있으면 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10

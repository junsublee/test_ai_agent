"""문제 2 재현 테스트 — 고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다.

기대값은 업무 규칙 docs/rules-2.md(P1~P4 · 제약 사항)로 계산한 값이다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_matches_detail(self):
        for price, unit, total in [(4350, "3,910원", "7,820원"), (4355, "3,910원", "7,820원"),
                                   (4356, "3,920원", "7,840원")]:
            with self.subTest(price=price):
                product = make_product(f"빵 {price}", self.bread, price=price)  # Given
                seen = screen_prices(self.client, product.slug, quantity=2)  # When: 골드로 화면 요청
                self.assertEqual(  # Then: 상세 = 장바구니, 장바구니 합계 = 주문 금액
                    (seen["detail"], seen["cart_unit"], seen["cart_line"], seen["cart_total"], seen["order_total"]),
                    (unit, unit, total, total, total),
                )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_screens_follow_setting(self):
        product = make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")  # Given
        for rate, unit, total in [(15, "3,690원", "7,380원"), (16, "3,650원", "7,300원")]:
            with self.subTest(rate=rate):
                with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": rate}):
                    seen = screen_prices(self.client, product.slug, quantity=2)  # When
                shown = (seen["list"], seen["detail"], seen["cart_unit"], seen["order_unit"], seen["banner"],
                         seen["cart_total"], seen["order_total"])
                if rate == 15:  # 측정 도구와 같은 잣대(5/5)
                    missed = [name for name, (ok, _) in follow_report(seen).items() if not ok]
                    self.assertEqual(missed, [], f"설정을 따르지 않는 화면: {', '.join(missed)}")
                self.assertEqual(shown, (unit, unit, unit, unit, f"골드 회원 {rate}% 할인", total, total))  # Then

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_single_source(self):
        report = source_report()  # Given · When: 앱 코드를 읽는다
        for name, found, expected in [("설정 참조", report["setting_reads"], 1), ("하드코딩", report["literals"], 0)]:
            with self.subTest(name=name):
                self.assertEqual(len(found), expected, f"{name} {len(found)}곳(기대 {expected}곳)")  # Then

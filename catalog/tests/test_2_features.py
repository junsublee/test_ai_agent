"""문제 2 회귀 테스트 — 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙 docs/rules-2.md(P1~P4)로 계산한 값이다. 화면에 보이는 글자와 저장된 수로만 확인한다.
골드 장바구니의 버림(정가 4,350원 → 3,910원)은 지금 틀린 문제라 재현 테스트(test_2_problem.py)가 맡는다.
"""

import re

from django.test import TestCase, override_settings

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import screen_prices, set_tier


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread")

    def product(self, price):
        return make_product(f"빵 {price}", self.bread, price=price, slug=f"bread-{price}")

    def page(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return response.content.decode("utf-8")

    def text(self, html, element_id):
        match = re.search(rf'id="{element_id}"[^>]*>(.*?)</', html, flags=re.S)
        return " ".join(match.group(1).split()) if match else ""

    def table(self, html):
        """장바구니 · 주문 완료 표 → {slug: (단가, 줄 금액)}."""
        rows = read_rows(html.replace("<tr data-line=", "<tr data-product="))
        return {row["slug"]: (row["unit_price"], row["line_total"]) for row in rows}

    def fill_cart(self, tier, items):
        set_tier(self.client, tier)
        self.client.post("/cart/clear/")
        for product, quantity in items:
            self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})

    def order(self):
        """주문하고 (주문 완료 주소, 화면 HTML)를 돌려준다."""
        response = self.client.post("/order/")
        self.assertEqual(response.status_code, 302, f"주문 응답 {response.status_code}")
        return response.url, self.page(response.url)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        for price, quantity, unit, line in [(4350, 2, "4,350원", "8,700원"), (2995, 3, "2,995원", "8,985원")]:
            with self.subTest(tier="basic", price=price):
                product = self.product(price)  # Given: 데이터셋 한 줄 = 한 행
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier="basic")  # When
                self.assertEqual(  # Then: 다섯 곳 모두 정가, 배너 없음
                    seen,
                    {"list": unit, "detail": unit, "cart_unit": unit, "cart_line": line, "cart_total": line,
                     "order_unit": unit, "order_total": line, "banner": ""},
                )
        with self.subTest(tier="gold", price=4350):  # 같은 상품을 골드로 보면 회원가(장바구니는 C1)
            product = make_product("골드 대조", self.bread, price=4350)  # Given
            seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When
            self.assertEqual(  # Then
                (seen["list"], seen["detail"], seen["order_unit"]), ("3,910원", "3,910원", "3,910원")
            )

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_member_price(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (4355, "3,910원"), (4356, "3,920원")]:
            with self.subTest(price=price):
                product = self.product(price)  # Given: 데이터셋 한 줄 = 한 행(4,355 · 4,356은 버림 경계)
                seen = screen_prices(self.client, product.slug, quantity=1)  # When: 골드로 화면 요청
                self.assertEqual(  # Then: 목록 · 상세 · 주문의 금액(장바구니는 C1)
                    (seen["list"], seen["detail"], seen["order_unit"]), (expected, expected, expected)
                )

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_and_total(self):
        p4350, p4356, p5000 = self.product(4350), self.product(4356), self.product(5000)
        # 골드 4,350원은 장바구니가 지금 틀리므로(C1) 주문 완료 화면만 본다
        for tier, items, lines, total, check_cart in [
            ("gold", [(p4350, 2)], {p4350.slug: ("3,910원", "7,820원")}, "7,820원", False),
            ("gold", [(p4350, 2), (p5000, 1)],
             {p4350.slug: ("3,910원", "7,820원"), p5000.slug: ("4,500원", "4,500원")}, "12,320원", False),
            ("gold", [(p4356, 2), (p5000, 1)],
             {p4356.slug: ("3,920원", "7,840원"), p5000.slug: ("4,500원", "4,500원")}, "12,340원", True),
            ("basic", [(p4350, 2), (p5000, 1)],
             {p4350.slug: ("4,350원", "8,700원"), p5000.slug: ("5,000원", "5,000원")}, "13,700원", True),
        ]:
            with self.subTest(tier=tier, total=total):
                self.fill_cart(tier, items)  # Given
                if check_cart:
                    cart = self.page("/cart/")  # When
                    self.assertEqual((self.table(cart), self.text(cart, "cart-total")), (lines, total))  # Then
                _, done = self.order()  # When
                self.assertEqual((self.table(done), self.text(done, "order-total")), (lines, total))  # Then

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate(self):
        product = self.product(5000)
        for tier, banner, member_price in [("gold", "골드 회원 10% 할인", "4,500원"), ("basic", "", "")]:
            with self.subTest(tier=tier):
                self.fill_cart(tier, [(product, 1)])  # Given
                pages = {url: self.page(url) for url in
                         ["/", "/products/", f"/products/{product.slug}/", "/cart/", "/reservations/new/"]}  # When
                pages["주문 완료"] = self.order()[1]
                for url, html in pages.items():  # Then: 모든 화면의 배너
                    self.assertEqual(self.text(html, "member-banner"), banner, url)
                self.assertEqual(self.text(pages[f"/products/{product.slug}/"], "member-price"), member_price)

    # 기능: 지난 주문 금액은 저장된 값 그대로 보인다 (S1) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_s1_past_order_keeps_amount(self):
        product = self.product(4350)
        self.fill_cart("gold", [(product, 2)])  # Given: 골드로 주문한 뒤
        url, _ = self.order()
        product.price = 6000  # 정가 · 할인율 · 등급이 모두 바뀐다
        product.save()
        set_tier(self.client, "basic")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            done = self.page(url)  # When: 지난 주문을 다시 연다
        self.assertEqual(  # Then: 주문할 때의 금액
            (self.table(done), self.text(done, "order-total")),
            ({product.slug: ("3,910원", "7,820원")}, "7,820원"),
        )

    # 기능: 주문하면 주문 · 주문 줄이 저장되고 장바구니가 비워진다 (S2) · F-COMMON-001 · T-COMMON-001-INT-001
    def test_s2_order_saves_and_clears_cart(self):
        p5000, p4356 = self.product(5000), self.product(4356)
        for items, orders, lines, total in [
            ([], 0, [], None),
            ([(p5000, 1)], 1, [(p5000.slug, 1, 4500, 4500)], 4500),
            ([(p5000, 1), (p4356, 2)], 1, [(p4356.slug, 2, 3920, 7840), (p5000.slug, 1, 4500, 4500)], 12340),
        ]:
            with self.subTest(kinds=len(items)):
                OrderLine.objects.all().delete()
                Order.objects.all().delete()
                self.fill_cart("gold", items)  # Given
                self.client.post("/order/")  # When
                cart = self.page("/cart/")
                saved = sorted(OrderLine.objects.values_list("product__slug", "quantity", "unit_price", "line_total"))
                self.assertEqual((Order.objects.count(), saved), (orders, lines))  # Then: 저장된 수와 금액
                self.assertEqual([order.total for order in Order.objects.all()], [total] if orders else [])
                self.assertIn("장바구니가 비어 있습니다.", cart)
                self.assertIn(">장바구니 (0)</a>", cart)

    # 기능: 머리글의 회원 등급 선택이 유지된다 (S3) · F-COMMON-002 · T-COMMON-002-INT-001
    def test_s3_tier_selection_kept(self):
        for chosen, shown, label in [("gold", "gold", "골드"), ("vip", "gold", "골드"), ("basic", "basic", "일반")]:
            with self.subTest(chosen=chosen):
                response = self.client.post("/member/tier/", {"tier": chosen, "next": "/products/"})  # When
                self.assertEqual((response.status_code, response.url), (302, "/products/"))  # Then: 보던 화면으로
                for url in ["/", "/products/", "/cart/"]:
                    select = re.search(r'id="tier-select">(.*?)</select>', self.page(url), flags=re.S).group(1)
                    self.assertEqual(re.findall(r'value="(\w+)"\s+selected', select), [shown], url)
                self.assertIn(f"({label} 회원)", self.page("/cart/"))

    # 기능: 상품 상세에 재료 · 영업 매장 재고 · 리뷰가 보인다 (S4) · F-CATALOG-013 · T-CATALOG-013-FUNC-001
    def test_s4_detail_contents(self):
        first, closed = make_store("본점"), make_store("수원점", is_open=False)
        full = make_product("가득", self.bread, ingredients=["호두", "밀가루", "버터", "달걀"],
                            stocks=[(first, 3), (closed, 10)], reviews=[4, (1, True), 5])
        empty = make_product("빔", self.bread, stocks=[(closed, 5)], reviews=[(2, True)])
        for product, ingredients, stocks, reviews in [
            (full, "달걀, 밀가루, 버터, 호두", ["본점: 3개"], ["★5", "★4"]),
            (empty, "등록된 재료 없음", ["품절"], ["리뷰 없음"]),
        ]:
            with self.subTest(product=product.name):
                html = self.page(f"/products/{product.slug}/")  # When
                text = re.sub(r"<[^>]+>", "", re.search(r"<p>재료:(.*?)</p>", html, flags=re.S).group(1))
                stock_part, review_part = html.split("<h2>영업 중인 매장 재고</h2>")[1].split("<h2>리뷰")
                review_part = review_part.split("</h2>")[1].split("</main>")[0]
                seen = [[" ".join(t.split()) for t in re.findall(r"<p[^>]*>(.*?)</p>", part, flags=re.S)]
                        for part in (stock_part, review_part)]
                self.assertEqual((" ".join(text.split()), *seen), (ingredients, stocks, reviews))  # Then

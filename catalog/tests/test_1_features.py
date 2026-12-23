"""문제 1 회귀 테스트 — 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙 docs/rules-1.md(회원가는 docs/rules-2.md P1 · P2)로 계산한 값이다.
화면에 보이는 글자로만 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count">\s*(.*?)\s*</span>', re.S)


class ProductListFeatureTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return read_rows(response.content)

    def detail_rating(self, slug):
        response = self.client.get(f"/products/{slug}/")
        self.assertEqual(response.status_code, 200, f"{slug} 상세 응답 {response.status_code}")
        return " ".join(DETAIL_RATING.search(response.content.decode()).group(1).split())

    def row_count(self, url="/products/"):
        return ROW_COUNT.search(self.client.get(url).content.decode()).group(1)

    # 판매 중인 상품만 목록에 보인다
    def test_r1_active_only(self):
        for i in range(1, 6):
            make_product(f"판매 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)

        self.assertEqual(names(self.rows()), ["판매 1", "판매 2", "판매 3", "판매 4", "판매 5"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        # 마지막에 등록하고 이름도 뒤인 종류를 표시 순서만 맨 앞에 둔다
        tart = make_category("타르트", "tart", display_order=0)
        make_product("에그 타르트", tart)

        self.assertEqual(names(self.rows()), ["에그 타르트", "녹차 롤", "호두 롤", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients(self):
        make_product("다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("넷", self.cake, ingredients=["설탕", "버터", "밀가루", "달걀"])
        make_product("셋", self.cake, ingredients=["버터", "밀가루", "달걀"])

        rows = by_name(self.rows())

        self.assertEqual(rows["셋"]["ingredients"], "달걀, 밀가루, 버터")
        self.assertEqual(rows["넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")
        self.assertEqual(rows["다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock(self):
        first, second = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰가 여러 개여도 재고 합이 부풀지 않아야 한다
        make_product("합산", self.cake, stocks=[(first, 3), (second, 4), (closed, 10)], reviews=[4, 5])
        make_product("휴업만", self.cake, stocks=[(closed, 5)])
        make_product("영업 0개", self.cake, stocks=[(first, 0), (closed, 5)])
        make_product("영업 1개", self.cake, stocks=[(first, 1)])

        rows = by_name(self.rows())

        self.assertEqual(rows["합산"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")
        self.assertEqual(rows["영업 0개"]["stock"], "품절")
        self.assertEqual(rows["영업 1개"]["stock"], "1개")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating(self):
        # 17 ÷ 4 = 4.25 → 4.3
        make_product("반올림 올림", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        # 106 ÷ 25 = 4.24 → 4.2
        make_product("반올림 버림", self.cake, reviews=[5] * 6 + [4] * 19)
        make_product("리뷰 0개", self.cake)
        make_product("숨김만", self.cake, reviews=[(5, True)])
        make_product("리뷰 1개", self.cake, reviews=[5])

        rows = by_name(self.rows())

        self.assertEqual(rows["반올림 올림"]["rating"], "4.3 (4)")
        self.assertEqual(rows["반올림 버림"]["rating"], "4.2 (25)")
        self.assertEqual(rows["리뷰 0개"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertEqual(rows["리뷰 1개"]["rating"], "5.0 (1)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_link(self):
        make_product("딸기 케이크", self.cake, slug="cake-001")
        make_product("초코 케이크", self.cake, slug="cake-002")

        rows = by_name(self.rows())

        for name, slug in [("딸기 케이크", "cake-001"), ("초코 케이크", "cake-002")]:
            self.assertEqual(rows[name]["href"], f"/products/{slug}/")
            self.assertContains(self.client.get(rows[name]["href"]), f'<h1 id="product-name">{name}</h1>')

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_fresh(self):
        first, second = make_store("본점"), make_store("강남점")
        product = make_product("갱신 상품", self.cake, stocks=[(first, 3), (second, 4)], reviews=[4])
        before = self.rows()[0]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"))

        Stock.objects.filter(product=product, store=first).update(quantity=8)
        added = Review.objects.create(product=product, rating=5)
        after = self.rows()[0]
        self.assertEqual((after["stock"], after["rating"]), ("12개", "4.5 (2)"))

        added.is_hidden = True
        added.save()
        self.assertEqual(self.rows()[0]["rating"], "4.0 (1)")

    # 종류를 고르면 그 종류의 상품만 보인다
    def test_c1_category_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        self.assertEqual(names(self.rows("/products/?category=cake")), ["호두 롤"])
        self.assertEqual(names(self.rows("/products/?category=bread")), ["우유 식빵"])
        self.assertEqual(self.client.get("/products/?category=none").status_code, 404)

    # 제목 옆의 「N개」는 보이는 상품 수와 같다
    def test_c2_count(self):
        bread = make_category("식빵", "bread", display_order=2)
        self.assertEqual(self.row_count(), "0개")

        make_product("호두 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        self.assertEqual(self.row_count(), "2개")
        self.assertEqual(self.row_count("/products/?category=cake"), "1개")

    # 종류 이름 칸에 그 상품의 종류가 보인다
    def test_c3_category_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("우유 식빵", bread)

        rows = by_name(self.rows())

        self.assertEqual(rows["호두 롤"]["category"], "케이크")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵")

    # 골드 회원이면 목록에 회원가 칸이 보이고, 일반이면 없다
    def test_c4_member_price(self):
        # 4,355 × 90 ÷ 100 = 3,919.5 → 3,910 / 4,356 × 90 ÷ 100 = 3,920.4 → 3,920
        make_product("버림", self.cake, price=4355)
        make_product("딱 넘음", self.cake, price=4356)

        basic = by_name(self.rows())
        self.assertNotIn("member_price", basic["버림"])
        self.assertEqual(basic["버림"]["price"], "4,355원")

        self.client.post("/member/tier/", {"tier": "gold"})
        gold = by_name(self.rows())
        self.assertEqual(gold["버림"]["price"], "4,355원")
        self.assertEqual(gold["버림"]["member_price"], "3,910원")
        self.assertEqual(gold["딱 넘음"]["member_price"], "3,920원")

    # 상품 상세의 리뷰 별점도 목록과 같게 보인다
    def test_c5_detail_rating(self):
        rated = make_product("별점 상품", self.cake, slug="rated", reviews=[4, 4, 5, 4, (1, True)])
        make_product("리뷰 없는 상품", self.cake, slug="unrated", reviews=[(5, True)])

        rows = by_name(self.rows())
        for name, slug, expected in [("별점 상품", "rated", "4.3 (4)"), ("리뷰 없는 상품", "unrated", "리뷰 없음")]:
            self.assertEqual((rows[name]["rating"], self.detail_rating(slug)), (expected, expected))

        Review.objects.create(product=rated, rating=2)  # (17 + 2) ÷ 5 = 3.8
        self.assertEqual((by_name(self.rows())["별점 상품"]["rating"], self.detail_rating("rated")), ("3.8 (5)", "3.8 (5)"))

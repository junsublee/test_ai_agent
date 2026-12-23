"""문제 3 회귀 테스트 — 픽업 예약에서 고치기 전후에 같아야 하는 기능.

지금 시각은 2026-12-01(화) 14:00(서울)로 고정한다. 픽업 날짜는 화~토요일로 잡는다(휴무 요일 판단은 재현 테스트 몫).
"""

import re

from django.test import TestCase

from catalog.models import Store
from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
ACCEPTED, REJECTED = (1, 1), (0, 0)  # 새로 저장된 (예약, 알림) 수


class PickupCase(TestCase):
    """본점 08:00~20:00(월요일 휴무), 호두 깜빠뉴(본점 하루 한도 12개)."""

    def setUp(self):
        category = make_category()
        self.product = make_product("호두 깜빠뉴", category, slug="walnut-campagne")
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def try_reserve(self, quantity, date, time, store=None, slug="walnut-campagne", now=NOW):
        """화면으로 예약해 보고 (결과 문구, 새로 저장된 (예약, 알림) 수)를 돌려준다."""
        before = saved_counts()
        with frozen_now(now):
            message = reserve(self.client, store or self.store, slug, quantity, date, time)["message"]
        after = saved_counts()
        return message, (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])

    def assert_result(self, result, expected):
        """expected가 None이면 예약 완료, 아니면 그 안내 문구로 거절."""
        message, saved = result
        if expected is None:
            self.assertRegex(message, DONE)
            self.assertEqual(saved, ACCEPTED)
        else:
            self.assertEqual((message, saved), (expected, REJECTED))


class PickupFeatureTest(PickupCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepts_and_saves(self):
        # Given: 예약이 없는 본점 (setUp)
        # When: 수요일 11:00, 2개
        result = self.try_reserve(2, "2026-12-02", "11:00")
        # Then: 예약 완료 · 예약 1건 · 알림 1건
        self.assert_result(result, None)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_opening_hours(self):
        hours = "픽업 시각은 08:00~19:30 사이여야 합니다."
        for time, expected in [("19:30", None), ("19:31", hours), ("08:00", None), ("07:59", hours)]:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given: 예약이 없는 본점
                result = self.try_reserve(2, "2026-12-02", time)  # When: 수요일의 그 시각
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time(self):
        lead = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
        for time, expected in [("16:00", None), ("15:59", lead)]:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given: 지금 14:00, 예약 없음
                result = self.try_reserve(2, "2026-12-01", time)  # When: 오늘 그 시각
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_date_range(self):
        days = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
        # 12-08(화) = 7일째, 12-09(수) = 8일째, 11-28(토) = 지난 날짜
        for date, expected in [("2026-12-08", None), ("2026-12-09", days), ("2026-11-28", days)]:
            with self.subTest(date=date):
                Reservation.objects.all().delete()  # Given: 지금 12-01(화) 14:00, 예약 없음
                result = self.try_reserve(2, date, "11:00")  # When: 그 날짜 11:00
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity(self):
        count = "한 번에 1~10개까지 예약할 수 있습니다."
        for quantity, expected in [(1, None), (10, None), (0, count), (11, count)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given: 예약 없음(한도 12개)
                result = self.try_reserve(quantity, "2026-12-02", "11:00")  # When: 그 수량
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_limit(self):
        over = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
        for quantity, expected in [(2, None), (3, over)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()
                self.assert_result(self.try_reserve(10, "2026-12-02", "11:00"), None)  # Given: 한도 12, 11:00에 10개
                result = self.try_reserve(quantity, "2026-12-02", "11:00")  # When: 같은 시각에 더 예약
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    def test_rp6_default_limit(self):
        DailyCapacity.objects.all().delete()  # Given: 한도를 정하지 않은 상품(20개), 11:00에 20개
        self.assert_result(self.try_reserve(10, "2026-12-02", "11:00"), None)
        self.assert_result(self.try_reserve(10, "2026-12-02", "11:00"), None)
        result = self.try_reserve(1, "2026-12-02", "11:00")  # When: 1개 더
        # Then: 남은 수량 0개로 거절
        self.assert_result(result, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 0개).")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-003
    def test_rp6_counts_only_same_store_product_date(self):
        other_store = make_pickup_store("강남", opens=8, closes=20, closed_weekday=6)
        make_product("우유 식빵", make_category("식빵"), slug="milk-loaf")
        cases = [
            ("다른 매장", {"store": other_store}, "2026-12-02"),
            ("다른 상품", {"slug": "milk-loaf"}, "2026-12-02"),
            ("다른 날짜", {}, "2026-12-03"),
        ]
        for what, other, date in cases:
            with self.subTest(what):
                Reservation.objects.all().delete()
                self.assert_result(self.try_reserve(10, date, "11:00", **other), None)  # Given: 다른 곳의 10개
                result = self.try_reserve(10, "2026-12-02", "11:00")  # When: 본점 호두 깜빠뉴 12-02에 10개
                self.assert_result(result, None)  # Then: 다른 곳의 예약은 세지 않고 받는다

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_message_only(self):
        count = "한 번에 1~10개까지 예약할 수 있습니다."
        days = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
        hours = "픽업 시각은 08:00~19:30 사이여야 합니다."
        lead = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
        # Given: 12-01 15:00에 10개(그날 09:00에 예약). 한도 12개
        self.assert_result(self.try_reserve(10, "2026-12-01", "15:00", now="2026-12-01 09:00"), None)
        cases = [
            ("수량+8일째+07:59", 11, "2026-12-09", "07:59", count),
            ("8일째+07:59", 2, "2026-12-09", "07:59", days),
            ("영업시간+2시간", 2, "2026-12-01", "07:59", hours),
            ("2시간+한도", 3, "2026-12-01", "15:00", lead),
        ]
        for what, quantity, date, time, expected in cases:
            with self.subTest(what):
                result = self.try_reserve(quantity, date, time)  # When: 지금 14:00에 여러 규칙을 함께 어긴 예약
                self.assert_result(result, expected)  # Then: 우선순위가 가장 높은 안내 하나, 저장 없음

    # 기능: 「예약 현황」 표에 날짜 · 매장 · 상품별 예약 합계와 하루 한도가 보이고, 넘으면 「한도 초과」로 보인다 (S1) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_s1_status_table(self):
        # Given: 저장돼 있던 예약 — 12-02는 합계 12개(08:00 · 12:00), 12-03은 13개. 한도 12개
        for pickup, quantity in [("2026-12-02 08:00", 4), ("2026-12-02 12:00", 8), ("2026-12-03 11:00", 13)]:
            Reservation.objects.create(store=self.store, product=self.product, quantity=quantity,
                                       pickup_at=at(pickup), created_at=at(NOW))
        # When: 예약 화면 열기
        with frozen_now(NOW):
            rows = status_rows(self.client.get("/reservations/new/"))
        # Then: 날짜별 한 행
        store = "본점 (08:00~20:00, 월요일 휴무)"
        self.assertEqual(rows, [
            ["12-02(수)", store, "호두 깜빠뉴", "12개", "12개", "정상"],
            ["12-03(목)", store, "호두 깜빠뉴", "13개", "12개", "한도 초과"],
        ])

    # 기능: 입력이 잘못되면 「입력을 확인해 주세요」로 안내하고 저장하지 않는다 (S2) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_s2_invalid_input(self):
        invalid = "입력을 확인해 주세요(매장, 상품, 수량, 날짜, 시각)."
        good = {"quantity": 2, "date": "2026-12-02", "time": "11:00"}
        cases = [
            ("수량이 글자", {"quantity": "두 개"}),
            ("날짜가 빈 칸", {"date": ""}),
            ("없는 시각", {"time": "25:00"}),
            ("없는 매장", {"store": Store(pk=999999)}),
            ("없는 상품", {"slug": "no-such-bread"}),
        ]
        for what, wrong in cases:
            with self.subTest(what):
                result = self.try_reserve(**{**good, **wrong})  # When: 한 칸을 잘못 넣은 예약
                self.assert_result(result, invalid)  # Then: 입력 안내, 저장 없음

    # 기능: 매장 선택 칸에 그 매장의 영업시간과 휴무 요일이 보인다 (S3) · F-PICKUP-012 · T-PICKUP-012-FUNC-001
    def test_s3_store_options(self):
        make_pickup_store("강남", opens=9, closes=18, closed_weekday=6)  # Given: 설정이 다른 매장
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")  # When: 예약 화면 열기
        select = re.search(r'<select name="store".*?</select>', html, flags=re.S).group(0)
        options = [text.strip() for text in re.findall(r"<option[^>]*>(.*?)</option>", select, flags=re.S)]
        # Then: 매장마다 영업시간 · 휴무
        self.assertEqual(options, ["강남 (09:00~18:00, 일요일 휴무)", "본점 (08:00~20:00, 월요일 휴무)"])

    # 기능: 메뉴의 「픽업 예약」 링크로 예약 화면이 열린다 (S4) · F-COMMON-003 · T-COMMON-003-FUNC-001
    def test_s4_menu_link(self):
        home = self.client.get("/products/").content.decode("utf-8")  # Given: 상품 목록 화면
        link = re.search(r'<a href="([^"]+)"[^>]*>픽업 예약</a>', home)
        self.assertIsNotNone(link, "메뉴에 「픽업 예약」 링크가 없다")
        with frozen_now(NOW):
            response = self.client.get(link.group(1))  # When: 메뉴 링크를 누른다
        # Then: 예약 화면
        self.assertContains(response, "<h1>픽업 예약</h1>", html=True)
        self.assertContains(response, "예약하기")


def status_rows(response):
    """「예약 현황」 표의 행마다 화면에 보이는 칸 글자 목록."""
    table = re.search(r'id="reservation-status".*?</table>', response.content.decode("utf-8"), flags=re.S).group(0)
    rows = [re.findall(r"<td[^>]*data-col[^>]*>(.*?)</td>", row, flags=re.S) for row in table.split("</tr>")]
    return [[re.sub(r"<[^>]+>", "", cell).strip() for cell in row] for row in rows if row]

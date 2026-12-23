"""문제 3 재현 테스트 — 받으면 안 되는 픽업 예약이 들어온다(고치기 전에는 실패가 정상, 고친 뒤 통과).

지금 시각은 2026-12-01(화) 14:00(서울)로 고정한다.
"""

from reservations.models import Reservation
from reservations.tests.flow import make_pickup_store
from reservations.tests.test_3_features import PickupCase


class PickupProblemTest(PickupCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_main_store_closed_monday(self):
        closed = "선택한 날(월요일)은 본점 휴무일입니다."
        for date, expected in [("2026-12-07", closed), ("2026-12-06", None)]:  # E2(월) · E3(일)
            with self.subTest(date=date):
                Reservation.objects.all().delete()  # Given: 본점은 월요일 휴무, 예약 없음
                result = self.try_reserve(2, date, "11:00")  # When: 그 날짜 11:00, 2개
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_other_store_closed_sunday(self):
        store = make_pickup_store("강남", opens=8, closes=20, closed_weekday=6)  # 일요일 휴무
        closed = "선택한 날(일요일)은 강남 휴무일입니다."
        for date, expected in [("2026-12-06", closed), ("2026-12-05", None)]:  # 일 · 토
            with self.subTest(date=date):
                Reservation.objects.all().delete()  # Given: 일요일 휴무 매장, 예약 없음
                result = self.try_reserve(2, date, "11:00", store=store)  # When: 그 날짜 11:00, 2개
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-003
    def test_c1_closed_day_outranks_hours(self):
        # Given: 본점은 월요일 휴무
        result = self.try_reserve(2, "2026-12-07", "07:59")  # When: 휴무일 + 영업시간 밖
        self.assert_result(result, "선택한 날(월요일)은 본점 휴무일입니다.")  # Then: 휴무 안내 하나만 (제약 1)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_total_across_times(self):
        over = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
        # (먼저 있던 예약 시각, 이번 수량, 결과): E8 · E9, 그리고 UTC로는 전날인 08:00 예약
        for before, quantity, expected in [("11:00", 3, over), ("11:00", 2, None), ("08:00", 3, over)]:
            with self.subTest(before=before, quantity=quantity):
                Reservation.objects.all().delete()
                self.assert_result(self.try_reserve(10, "2026-12-02", before), None)  # Given: 한도 12, 먼저 10개
                result = self.try_reserve(quantity, "2026-12-02", "12:00")  # When: 같은 날 12:00에 예약
                self.assert_result(result, expected)  # Then: 화면 결과와 저장 수

# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 어느 테스트를 먼저 돌릴지 여기서 찾는다. 선별 · 유지 규칙은 CLAUDE.md 「공통 규칙」, ID 규칙은 「이름 규칙」을 따른다.

- 문제 2 · 3 행은 수정 뒤 코드다. 고치면서 바뀐 파일을 여기에 고쳐 적는다. 여기에 없는 파일이 바뀌면 전부 돌린다.
- 새 기능의 ID(`F-PRICING-009` · `F-COMMON-*` · `F-CATALOG-013` · `F-PICKUP-010`~`012`)는 처음 표에 없던 기능에 이어서 매긴 것이다. 검증 기준 번호는 `S1`~`S4`다.
- 테스트 칸은 `테스트 ID → manage.py test 라벨`이다. 여러 개면 `<br>`로 잇는다. 라벨은 그대로 명령에 붙여 쓴다.
- 문제 1 테스트는 베이스라인 뒤라 주석에 ID가 없다. 이 표가 ID를 적는 곳이다.
- `PRICING`의 001~007은 문제 2의 검증 기준(P1~P4 · C1 · G1 · G2) 몫이다. 문제 1의 회원가 칸은 008이다.

## 공용 코드 — 모든 화면이 실행한다

이 파일이 바뀌면 테스트를 전부 돌린다.

| 코드 | 하는 일 | 표시 |
|---|---|---|
| `templates/base.html` | 모든 화면의 틀 · 메뉴 | 공용 |
| `templates/partials/header_extra.html` | 머리글의 등급 선택 · 배너 | 공용 |
| `templates/partials/nav_extra.html` | 메뉴 추가 항목 | 공용 |
| `catalog/context_processors.py:member` | 회원 등급 · 장바구니 수 · 할인율을 모든 화면에 넘긴다 | 공용 |
| `catalog/pricing.py:discount_rate` · `member_price` | 할인율과 회원가를 계산한다(`discount_rate`는 모든 화면이 실행) | 공용 |
| `catalog/urls.py` | 상품 · 장바구니 · 주문 주소(메뉴 링크도 쓴다) | 공용 |
| `reservations/urls.py` | 픽업 예약 주소(메뉴 링크가 쓴다) | 공용 |
| `bakery/urls.py` | 주소 연결 | 공용 |
| `bakery/settings.py` | 앱 설정 | 공용 |
| `bakery/diagnostics.py:DiagnosticsMiddleware` | 모든 요청을 지나는 처리 | 공용 |

## 기능

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r1_active_only` | 문제 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r2_order` | 문제 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names`<br>`catalog/models.py:ProductQuerySet.with_list_data`<br>`templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r3_ingredients` | 문제 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total`<br>`catalog/models.py:ProductQuerySet.with_list_data`<br>`templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r4_stock` | 문제 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary`<br>`catalog/models.py:ProductQuerySet.with_list_data`<br>`templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r5_rating` | 문제 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/pricing.py:member_price`(공용)<br>`templates/catalog/product_list.html`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r6_link` | 문제 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list`<br>`catalog/models.py:ProductQuerySet.with_list_data` | T-CATALOG-007-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_r7_fresh` | 문제 1 · R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 상품만 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_c1_category_filter` | 문제 1 · C1 |
| F-CATALOG-009 | 제목 옆의 「N개」는 보이는 상품 수와 같다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_c2_count` | 문제 1 · C2 |
| F-CATALOG-010 | 종류 이름 칸에 그 상품의 종류가 보인다 | `catalog/views.py:product_list`<br>`catalog/models.py:ProductQuerySet.with_list_data`<br>`templates/catalog/product_list.html` | T-CATALOG-010-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_c3_category_name` | 문제 1 · C3 |
| F-PRICING-008 | 골드 회원이면 목록에 회원가 칸이 보이고, 일반이면 없다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/templatetags/member.py:member_price`<br>`catalog/templatetags/bakery_format.py:won`<br>`catalog/context_processors.py:member`(공용)<br>`catalog/shop_views.py:set_tier`<br>`templates/catalog/product_list.html` | T-PRICING-008-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_c4_member_price` | 문제 1 · C4 |
| F-CATALOG-011 | 상품 상세의 리뷰 별점도 목록과 같게 보인다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/models.py:Product.rating_summary`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-011-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatureTest.test_c5_detail_rating` | 문제 1 · C5 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`<br>`catalog/views.py:category_nav`<br>`catalog/models.py:ProductQuerySet.with_list_data` | T-CATALOG-012-REG-001 → `catalog.tests.test_1_problem.ProductListQueryCountTest.test_g1_query_count` | 문제 1 · G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/templatetags/member.py:member_price`<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:order_complete`<br>`catalog/shop_views.py:set_tier`<br>`catalog/context_processors.py:member`(공용)<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_p1_basic_sees_list_price` | 문제 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:set_tier`<br>`catalog/templatetags/member.py:member_price`<br>`bakery/settings.py`(공용) | T-PRICING-002-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_p2_member_price` | 문제 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:cart_add`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:order_complete`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_p3_line_and_total` | 문제 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/pricing.py:discount_rate`(공용)<br>`templates/partials/header_extra.html`(공용)<br>`catalog/context_processors.py:member`(공용)<br>`bakery/settings.py`(공용) | T-PRICING-004-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_p4_banner_rate` | 문제 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/cart.html` | T-PRICING-005-REG-001 → `catalog.tests.test_2_problem.MemberPriceProblemTest.test_c1_cart_matches_detail` | 문제 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py`(공용)<br>`catalog/context_processors.py:member`(공용)<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`templates/partials/header_extra.html`(공용)<br>`bakery/settings.py`(공용) | T-PRICING-006-REG-001 → `catalog.tests.test_2_problem.MemberPriceProblemTest.test_g1_screens_follow_setting` | 문제 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py`(공용)<br>`catalog/context_processors.py:member`(공용)<br>`catalog/shop_views.py`<br>`catalog/templatetags/member.py`<br>`templates/partials/header_extra.html`(공용)<br>`bakery/settings.py`(공용) | T-PRICING-007-REG-001 → `catalog.tests.test_2_problem.MemberPriceProblemTest.test_g2_single_source` | 문제 2 · G2 |
| F-PRICING-009 | 지난 주문 금액은 저장된 값 그대로 보인다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:order_complete`<br>`templates/catalog/order_complete.html` | T-PRICING-009-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_s1_past_order_keeps_amount` | 문제 2 · S1 |
| F-COMMON-001 | 주문하면 주문 · 주문 줄이 저장되고 장바구니가 비워진다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:order_create`<br>`catalog/models.py:Order`<br>`catalog/models.py:OrderLine` | T-COMMON-001-INT-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_s2_order_saves_and_clears_cart` | 문제 2 · S2 |
| F-COMMON-002 | 머리글의 회원 등급 선택이 유지된다 | `catalog/shop_views.py:set_tier`<br>`templates/partials/header_extra.html`(공용)<br>`catalog/context_processors.py:member`(공용) | T-COMMON-002-INT-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_s3_tier_selection_kept` | 문제 2 · S3 |
| F-CATALOG-013 | 상품 상세에 재료 · 영업 매장 재고 · 리뷰가 보인다 | `catalog/pricing.py:member_price`(공용)<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-013-FUNC-001 → `catalog.tests.test_2_features.MemberPriceFeatureTest.test_s4_detail_contents` | 문제 2 · S4 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:Reservation`<br>`reservations/models.py:Notification`<br>`templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_ok_accepts_and_saves` | 문제 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:PickupSetting`<br>`bakery/settings.py`(공용)<br>`templates/reservations/new.html` | T-PICKUP-002-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp2_opening_hours` | 문제 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py`(공용)<br>`templates/reservations/new.html` | T-PICKUP-003-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp3_lead_time` | 문제 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py`(공용)<br>`templates/reservations/new.html` | T-PICKUP-004-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp4_date_range` | 문제 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py`(공용)<br>`templates/reservations/new.html` | T-PICKUP-005-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp5_quantity` | 문제 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:DailyCapacity`<br>`reservations/models.py:Reservation`<br>`bakery/settings.py`(공용)<br>`templates/reservations/new.html` | T-PICKUP-006-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp6_same_time_limit`<br>T-PICKUP-006-FUNC-002 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp6_default_limit`<br>T-PICKUP-006-FUNC-003 → `reservations.tests.test_3_features.PickupFeatureTest.test_rp6_counts_only_same_store_product_date` | 문제 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-007-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_prio_first_message_only` | 문제 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:PickupSetting`<br>`templates/reservations/new.html` | T-PICKUP-008-REG-001 → `reservations.tests.test_3_problem.PickupProblemTest.test_c1_main_store_closed_monday`<br>T-PICKUP-008-REG-002 → `reservations.tests.test_3_problem.PickupProblemTest.test_c1_other_store_closed_sunday`<br>T-PICKUP-008-REG-003 → `reservations.tests.test_3_problem.PickupProblemTest.test_c1_closed_day_outranks_hours` | 문제 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:DailyCapacity`<br>`reservations/models.py:Reservation`<br>`templates/reservations/new.html` | T-PICKUP-009-REG-001 → `reservations.tests.test_3_problem.PickupProblemTest.test_c2_daily_total_across_times` | 문제 3 · C2 |
| F-PICKUP-010 | 예약 현황 표에 합계 · 한도 · 「한도 초과」가 보인다 | `reservations/views.py:reservation_new`<br>`reservations/status.py:daily_status`<br>`templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_s1_status_table` | 문제 3 · S1 |
| F-PICKUP-011 | 입력이 잘못되면 안내한다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-011-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_s2_invalid_input` | 문제 3 · S2 |
| F-PICKUP-012 | 매장 선택 칸에 영업시간 · 휴무가 보인다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:PickupSetting.label`<br>`templates/reservations/new.html` | T-PICKUP-012-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_s3_store_options` | 문제 3 · S3 |
| F-COMMON-003 | 메뉴의 「픽업 예약」 링크로 화면이 열린다 | `templates/partials/nav_extra.html`(공용)<br>`reservations/urls.py`(공용) | T-COMMON-003-FUNC-001 → `reservations.tests.test_3_features.PickupFeatureTest.test_s4_menu_link` | 문제 3 · S4 |

# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 코드(파일:줄)와 `harness/CONTRACT-1.md` 「재현」 표의 측정값이다.

## 요청이 지나가는 길

| 순서 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:4` → `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | 판매 중 상품을 고르고(29), 종류가 있으면 거른다(32-34). 연결된 종류 · 재료 · 재고 · 리뷰는 미리 읽지 않는다 |
| 템플릿 | `templates/catalog/product_list.html:17-28` | 상품마다 `category.name`, `ingredient_names`, `stock_total`, `rating_summary`(두 번)를 읽는다 |
| 모델 | `catalog/models.py:51-72` | 세 속성이 부를 때마다 DB에 묻는다 |

## 원인

상품 한 줄을 그릴 때마다 쿼리가 5번 나간다(N+1 쿼리).

| 읽는 값 | 템플릿 | 코드 | 상품당 쿼리 |
|---|---|---|---|
| 종류 이름 | `product_list.html:20` | `product.category` (뷰에 `select_related` 없음, `views.py:29`) | 1 |
| 주요 재료 | `product_list.html:23` | `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 재고 | `product_list.html:24` | `models.py:62` `self.stocks.filter(...).aggregate(...)` | 1 |
| 별점 | `product_list.html:27` (`class`에서 한 번, 칸 내용에서 한 번) | `models.py:68` `self.reviews.filter(...).aggregate(...)` | 2 |

`order_by("category__display_order", ...)`는 정렬에만 종류 표를 쓰고 종류 객체는 채우지 않는다. `rating_summary`는 `@property`라 값을 기억하지 않는다.

고정 쿼리: 상품 목록 1(`html:5`에서 실행) + 종류 필터 1(`views.py:37` → `html:8`). 종류를 고르면 종류 찾기 1이 더 있다(`views.py:33`). 회원 등급은 쿠키 세션에서 읽어 쿼리가 없다(`settings.py:31`).

### 계산과 측정 대조

| 화면 | 상품 수 | 계산 | 측정 | 같나 |
|---|---|---|---|---|
| 케이크 | 20 | 5×20 + 3 = 103 | 103 | 같다 |
| 식빵·하드빵 | 120 | 5×120 + 3 = 603 | 603 | 같다 |
| 전체 | 600 | 5×600 + 2 = 3,002 | 3,002 | 같다 |

## 고치는 방법 비교

| | 방법 A: 한꺼번에 미리 읽고 속성이 그것을 쓴다 (추천) | 방법 B: 뷰에서 표시할 값을 계산해 템플릿에 넘긴다 |
|---|---|---|
| 내용 | `select_related("category")`와 `Prefetch`(재료 가나다순 · 영업 매장 재고 · 숨김 아닌 리뷰). 속성은 미리 읽은 값이 있으면 쓰고, 없으면 지금처럼 묻는다 | `annotate`(서브쿼리)로 재고 합 · 리뷰 합/수를 구해 새 이름으로 넘긴다 |
| 바꾸는 파일 | 2개: `views.py`, `models.py` | 2개: `views.py`, `product_list.html`. 단 R3~R5 식이 목록과 상세 두 곳에 생긴다. 한 곳으로 두려면 `models.py`까지 3개 |
| 쿼리 수 | 전체 5, 종류 선택 6 (계산값) | 더 적게 가능 (재고 · 리뷰를 상품 쿼리에 합침) |
| 주의 | 리뷰 · 재고 행을 메모리로 읽는다. 리뷰가 많이 늘면 읽는 양도 는다 | JOIN으로 합치면 재고 합이 부풀 수 있어 서브쿼리가 필요하다 |

**추천: 방법 A.** 파일이 적고, R3~R5의 계산(반올림 · 외 N개 · 품절)이 지금 자리에 그대로 남으며, 템플릿을 바꾸지 않는다.

- 읽는 조건(`Prefetch`)은 `models.py`의 QuerySet 메서드에 두고 뷰는 그것을 부른다. 「영업 매장」 · 「숨김 아닌 리뷰」 조건이 속성과 같은 파일에 남는다.
- 속성 안에서 `.filter()` · `.order_by()`를 다시 부르면 미리 읽은 값을 쓰지 않는다. `to_attr`로 받은 목록을 써야 한다.
- 뷰만 고치는 방법(1개 파일)은 안 된다. 속성이 다시 DB에 묻기 때문이다.

### 완료 조건에 대한 한계

방법 A는 **쿼리 수**를 상품 수와 무관하게 만든다. 그러나 제약 1(페이지를 나누지 않는다) 때문에 화면을 그리는 시간은 줄 수에 따라 여전히 는다. 고친 뒤 시간이 얼마가 되는지는 재 보지 않아 모른다. 개선 요청서의 「시간이 함께 늘지 않는다」는 그대로는 보장할 수 없다.

## 수정 범위

- 수정 파일: `catalog/views.py`, `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html`, `templates/catalog/product_detail.html`, `catalog/shop_views.py`(금액 차이는 요청 2), `catalog/templatetags/member.py`, `catalog/context_processors.py`, `reservations/`, seed, `bakery/diagnostics.py`, `harness/`의 `.py`

## 수정 파일을 고른 근거 — 검색 결과

`*.py` · `*.html` 전체에서 검색했다.

`ingredient_names|stock_total|rating_summary`

```
catalog\models.py:52:    def ingredient_names(self):
catalog\models.py:60:    def stock_total(self):
catalog\models.py:66:    def rating_summary(self):
templates\catalog\product_detail.html:21:  <h2>리뷰 <span class="muted">{{ product.rating_summary }}</span></h2>
templates\catalog\product_list.html:23:      <td data-col="ingredients">{{ product.ingredient_names }}</td>
templates\catalog\product_list.html:24:      {% with stock=product.stock_total %}
templates\catalog\product_list.html:27:      <td data-col="rating" ...>{{ product.rating_summary }}</td>   (class와 칸 내용에서 두 번)
```

`product_list|Product\.objects` (앱 코드만 추림. seed · harness · 테스트 도구 · 주소 링크는 뺐다)

```
catalog\urls.py:9:       path("products/", views.product_list, name="product_list"),
catalog\views.py:27:     def product_list(request):
catalog\views.py:29:     products = Product.objects.filter(is_active=True).order_by("category__display_order", "name")
catalog\views.py:18:     "product_count": Product.objects.filter(is_active=True).count(),        (홈의 상품 수)
catalog\shop_views.py:62, 82:  Product.objects.in_bulk(...)                                    (장바구니 · 주문)
reservations\views.py:21, 32:  Product.objects...                                              (픽업 예약)
```

- 목록 쿼리는 `views.py:29`에서만 만든다 → `views.py`
- 다시 묻는 코드는 `models.py`의 세 속성이다 → `models.py`
- 템플릿 · 장바구니 · 예약은 바꿀 코드를 만들지 않거나 따로 쿼리를 만든다 → 그대로 둔다

## 함께 영향받는 화면

| 바꿀 코드 | 쓰는 곳 | 영향 |
|---|---|---|
| `views.product_list` | 상품 목록(전체 · 종류 선택) | 목록의 모든 칸 |
| `models.ingredient_names` | `product_list.html:23` 뿐 | 목록 |
| `models.stock_total` | `product_list.html:24` 뿐 (상세는 `shop_views.py:25`로 따로 읽는다) | 목록 |
| `models.rating_summary` | `product_list.html:27`, `product_detail.html:21` | 목록 + **상품 상세의 리뷰 별점** |

홈(`category_nav`는 바꾸지 않는다), 장바구니 · 주문, 픽업 예약(`reservations/views.py:21`의 별도 쿼리)은 영향이 없다.

## 지킬 기능 후보

- R1~R7 (`docs/rules-1.md`)
- 새 기능: 종류를 고르면 그 종류의 상품만 보인다 / 제목 옆 「N개」가 줄 수와 같다 / 골드 회원이면 회원가 칸이 보인다(값은 지금 목록 계산 그대로) / 상품 상세의 리뷰 별점이 목록과 같은 규칙으로 보인다

`notes/keep-1.md`에는 지금 「품절」 한 줄만 있다.

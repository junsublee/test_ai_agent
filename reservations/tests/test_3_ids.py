"""ID 검사 — 매핑의 ID 형식 · 중복과, 문제 3 테스트 주석이 매핑과 어긋나는 곳."""

from django.test import SimpleTestCase

from catalog.tests.ids import find_problems


class FeatureIdTest(SimpleTestCase):
    def test_ids_match_feature_map(self):
        problems = find_problems("reservations", 3)
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

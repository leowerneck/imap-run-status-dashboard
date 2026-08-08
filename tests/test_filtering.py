from unittest import TestCase

from query_app.frontend.filtering import matches_search_expression


class SearchExpressionTests(TestCase):
    def test_wildcard(self) -> None:
        self.assertTrue(matches_search_expression("alpha_middle_omega", "alpha*omega"))
        self.assertFalse(matches_search_expression("alpha_middle_beta", "alpha*omega"))

    def test_double_wildcard_does_not_cross_underscore(self) -> None:
        self.assertTrue(matches_search_expression("alphaMiddleomega", "alpha**omega"))
        self.assertTrue(matches_search_expression("alphaomega", "alpha**omega"))
        self.assertFalse(
            matches_search_expression("alpha_middle_omega", "alpha**omega")
        )
        self.assertTrue(
            matches_search_expression("alpha_middle_omega", "^alpha_**_omega$")
        )

    def test_start_and_end_anchors(self) -> None:
        self.assertTrue(matches_search_expression("alpha_beta", "^alpha"))
        self.assertFalse(matches_search_expression("xalpha_beta", "^alpha"))
        self.assertTrue(matches_search_expression("alpha_beta", "beta$"))
        self.assertTrue(matches_search_expression("alpha_beta", "^alpha_beta$"))
        self.assertFalse(matches_search_expression("xalpha_beta", "^alpha_beta$"))

    def test_negation(self) -> None:
        self.assertTrue(matches_search_expression("alpha_beta", "-gamma"))
        self.assertFalse(matches_search_expression("alpha_beta", "-beta"))

    def test_spaces_combine_terms_with_and(self) -> None:
        self.assertTrue(matches_search_expression("alpha_beta", "alpha beta"))
        self.assertTrue(matches_search_expression("alpha_beta", "^alpha -gamma beta$"))
        self.assertFalse(matches_search_expression("alpha_beta", "alpha gamma"))

    def test_matching_is_case_insensitive(self) -> None:
        self.assertTrue(matches_search_expression("Alpha_Beta", "alpha*BETA"))

    def test_empty_expression_matches(self) -> None:
        self.assertTrue(matches_search_expression("anything", ""))

    def test_anchored_empty_pattern(self) -> None:
        self.assertTrue(matches_search_expression("", "^$"))
        self.assertFalse(matches_search_expression("anything", "^$"))
        self.assertFalse(matches_search_expression("", "-^$"))
        self.assertTrue(matches_search_expression("anything", "-^$"))

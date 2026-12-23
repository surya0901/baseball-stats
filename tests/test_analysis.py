import unittest

import pandas as pd

from analysis import league_by_year, load, rate_per_600, salary_by_year, team_vs_league


def batting(rows):
    return pd.DataFrame(rows, columns=["playerID", "yearID", "teamID", "AB", "HR", "SO"])


class Rates(unittest.TestCase):
    def test_rate_per_600(self):
        self.assertEqual(rate_per_600(pd.Series([20]), pd.Series([600])).iloc[0], 20)
        self.assertEqual(rate_per_600(pd.Series([5]), pd.Series([300])).iloc[0], 10)

    def test_league_rate_is_weighted_by_at_bats(self):
        # A regular with 600 at-bats and a pitcher who homered in his only one.
        # Averaging their personal rates would give 310. The league rate is 21/601.
        frame = batting([("a", 2000, "X", 600, 20, 100), ("b", 2000, "X", 1, 1, 0)])
        result = league_by_year(frame)
        self.assertAlmostEqual(result.loc[2000, "hr_per_600"], 600 * 21 / 601)

    def test_a_season_with_no_strikeout_records_stays_missing(self):
        frame = batting([("a", 1890, "X", 400, 3, None), ("b", 1890, "X", 200, 1, None)])
        self.assertTrue(pd.isna(league_by_year(frame).loc[1890, "so_per_600"]))

    def test_at_bats_with_no_strikeout_figure_do_not_count_as_zero_strikeouts(self):
        frame = batting([("a", 1888, "X", 600, 5, 60), ("b", 1888, "X", 400, 2, None)])
        self.assertAlmostEqual(league_by_year(frame).loc[1888, "so_per_600"], 60)

    def test_a_season_mostly_without_strikeout_figures_is_left_blank(self):
        frame = batting([("a", 1884, "X", 300, 5, 60), ("b", 1884, "X", 700, 2, None)])
        self.assertTrue(pd.isna(league_by_year(frame).loc[1884, "so_per_600"]))

    def test_team_is_compared_with_everyone_else_and_only_in_its_own_seasons(self):
        frame = batting([
            ("a", 1990, "OLD", 600, 30, 0),     # before the team existed: must be ignored
            ("b", 2000, "NEW", 600, 30, 0),
            ("c", 2000, "OLD", 600, 12, 0),
            ("d", 2000, "OTH", 600, 18, 0),
        ])
        result = team_vs_league(frame, "NEW")
        self.assertEqual(list(result.index), [2000])
        self.assertEqual(result.loc[2000, "team"], 30)
        self.assertEqual(result.loc[2000, "rest_of_league"], 15)


class Salaries(unittest.TestCase):
    def test_summary(self):
        frame = pd.DataFrame({"yearID": [2000] * 10, "salary": [1] * 9 + [91]})
        result = salary_by_year(frame)
        self.assertEqual(result.loc[2000, "median"], 1)
        self.assertEqual(result.loc[2000, "mean"], 10)
        self.assertEqual(result.loc[2000, "top"], 91)
        self.assertAlmostEqual(result.loc[2000, "top_decile_share"], 0.91)


class RealData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.batting, cls.salaries = load()

    def test_files_are_complete_and_keys_are_unique(self):
        self.assertEqual(len(self.batting), 128_598)
        self.assertEqual(len(self.salaries), 26_428)
        self.assertFalse(self.batting.duplicated(["playerID", "yearID", "stint"]).any())
        self.assertFalse(self.salaries.duplicated(["yearID", "teamID", "playerID"]).any())
        self.assertTrue((self.salaries["salary"] > 0).all())

    def test_league_totals_match_a_direct_sum(self):
        year = self.batting[self.batting["yearID"] == 2019]
        expected = 600 * year["HR"].sum() / year["AB"].sum()
        self.assertAlmostEqual(league_by_year(self.batting).loc[2019, "hr_per_600"], expected)

    def test_headline_numbers(self):
        league = league_by_year(self.batting)
        self.assertEqual(league["hr_per_600"].idxmax(), 2019)
        self.assertLess(league.loc[1919, "hr_per_600"], 4)
        self.assertGreater(league.loc[2025, "hr_per_600"], 20)

        rockies = team_vs_league(self.batting, "COL")
        self.assertEqual(rockies.index.min(), 1993)
        gap = rockies["team"] - rockies["rest_of_league"]
        self.assertGreater(gap.loc[:2001].mean(), 2)
        self.assertLess(abs(gap.loc[2002:].mean()), 0.5)


if __name__ == "__main__":
    unittest.main()

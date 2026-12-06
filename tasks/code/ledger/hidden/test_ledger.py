"""Hidden tests for CODE-M. The graded module sits next to this file as ledger.py."""
import unittest

from ledger import LedgerError, balances


class Result(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            balances(["2026-01-01,gauze,10", "2026-01-02,gauze,-3", "2026-01-02,tape,+4"]),
            [("gauze", 7, "2026-01-02"), ("tape", 4, "2026-01-02")],
        )

    def test_empty(self):
        self.assertEqual(balances([]), [])

    def test_only_skipped(self):
        self.assertEqual(balances(["", "   ", "# header", "  # indented comment"]), [])

    def test_whitespace_stripped(self):
        self.assertEqual(balances(["  2026-01-01 ,  gauze , +5  "]), [("gauze", 5, "2026-01-01")])

    def test_zero_balance_kept(self):
        self.assertEqual(balances(["2026-01-01,a,2", "2026-01-03,a,-2"]), [("a", 0, "2026-01-03")])

    def test_sorted_by_item(self):
        got = balances(["2026-01-01,b,1", "2026-01-01,a_2,1", "2026-01-01,a,1"])
        self.assertEqual([t[0] for t in got], ["a", "a_2", "b"])

    def test_last_date_per_item(self):
        got = balances(["2026-01-01,a,5", "2026-01-02,b,1", "2026-01-04,a,-1", "2026-01-09,b,1"])
        self.assertEqual(got, [("a", 4, "2026-01-04"), ("b", 2, "2026-01-09")])

    def test_same_date_allowed(self):
        self.assertEqual(balances(["2026-01-01,a,1", "2026-01-01,a,1"]), [("a", 2, "2026-01-01")])

    def test_balance_is_int(self):
        self.assertIs(type(balances(["2026-01-01,a,+07"])[0][1]), int)

    def test_leading_zeros_quantity(self):
        self.assertEqual(balances(["2026-01-01,a,+07"]), [("a", 7, "2026-01-01")])

    def test_leap_day(self):
        self.assertEqual(balances(["2028-02-29,a,1"]), [("a", 1, "2028-02-29")])

    def test_remove_to_exactly_zero(self):
        self.assertEqual(balances(["2026-01-01,a,3", "2026-01-01,a,-3"]), [("a", 0, "2026-01-01")])


class Errors(unittest.TestCase):
    def check(self, lines, msg):
        with self.assertRaises(LedgerError) as ctx:
            balances(lines)
        self.assertEqual(str(ctx.exception), msg)

    def test_error_class(self):
        self.assertTrue(issubclass(LedgerError, ValueError))

    def test_too_few_fields(self):
        self.check(["2026-01-01,gauze"], "line 1: expected 3 fields, got 2")

    def test_too_many_fields(self):
        self.check(["2026-01-01,a,1,x"], "line 1: expected 3 fields, got 4")

    def test_line_numbers_count_skipped(self):
        self.check(["# c", "", "bad"], "line 3: expected 3 fields, got 1")

    def test_bad_date_calendar(self):
        self.check(["2026-02-30,a,1"], "line 1: bad date '2026-02-30'")

    def test_bad_date_compact(self):
        self.check(["20260101,a,1"], "line 1: bad date '20260101'")

    def test_bad_date_short_month(self):
        self.check(["2026-1-01,a,1"], "line 1: bad date '2026-1-01'")

    def test_bad_date_not_leap(self):
        self.check(["2026-02-29,a,1"], "line 1: bad date '2026-02-29'")

    def test_bad_date_field_is_stripped(self):
        self.check(["  2026-13-01  ,a,1"], "line 1: bad date '2026-13-01'")

    def test_bad_item_upper(self):
        self.check(["2026-01-01,Gauze,1"], "line 1: bad item 'Gauze'")

    def test_bad_item_empty(self):
        self.check(["2026-01-01,,1"], "line 1: bad item ''")

    def test_bad_item_digit_first(self):
        self.check(["2026-01-01,1a,1"], "line 1: bad item '1a'")

    def test_bad_item_dash(self):
        self.check(["2026-01-01,a-b,1"], "line 1: bad item 'a-b'")

    def test_bad_quantity_decimal(self):
        self.check(["2026-01-01,a,1.5"], "line 1: bad quantity '1.5'")

    def test_bad_quantity_empty(self):
        self.check(["2026-01-01,a,"], "line 1: bad quantity ''")

    def test_bad_quantity_sign_only(self):
        self.check(["2026-01-01,a,+"], "line 1: bad quantity '+'")

    def test_bad_quantity_inner_space(self):
        self.check(["2026-01-01,a,- 3"], "line 1: bad quantity '- 3'")

    def test_zero_quantity(self):
        self.check(["2026-01-01,a,0"], "line 1: zero quantity")

    def test_zero_quantity_signed(self):
        self.check(["2026-01-01,a,-00"], "line 1: zero quantity")

    def test_date_order(self):
        self.check(["2026-01-02,a,1", "2026-01-01,a,1"], "line 2: date 2026-01-01 is before 2026-01-02")

    def test_date_order_skips_comments(self):
        self.check(["2026-01-05,a,1", "# 2026-01-01 note", "2026-01-03,a,1"], "line 3: date 2026-01-03 is before 2026-01-05")

    def test_item_checked_before_date_order(self):
        self.check(["2026-01-02,a,1", "2026-01-01,B,1"], "line 2: bad item 'B'")

    def test_date_checked_before_item(self):
        self.check(["2026-13-01,Bad,0"], "line 1: bad date '2026-13-01'")

    def test_negative_first_movement(self):
        self.check(["2026-01-01,a,-1"], "line 1: a has 0, cannot remove 1")

    def test_negative(self):
        self.check(["2026-01-01,gauze,2", "2026-01-01,gauze,-5"], "line 2: gauze has 2, cannot remove 5")

    def test_negative_is_per_item(self):
        self.check(["2026-01-01,a,9", "2026-01-01,b,-1"], "line 2: b has 0, cannot remove 1")

    def test_first_problem_wins(self):
        self.check(["2026-02-30,a,1", "2026-01-01,B,1"], "line 1: bad date '2026-02-30'")


if __name__ == "__main__":
    unittest.main()

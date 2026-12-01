"""Unit tests verifying Incentive Bonus 2026 against all 4 reference images."""

import unittest
from calculator import DEFAULT_PRESETS, calculate_incentive_bonus


class TestIncentiveBonus2026(unittest.TestCase):
    def test_example_1_grade_a_workers(self):
        p = DEFAULT_PRESETS["A"]
        result = calculate_incentive_bonus(
            salary=14000,
            bonus_multiplier=p["bonus_multiplier"],       # 3.0
            incentive_multiplier=p["incentive_multiplier"],  # 2.5
            rates=p["rates"],
            position_allowance=p["allowances"]["Workers"],  # 6000
            employee_name="น.ส.ใจดี",
            position_level="Workers",
            grade="A",
        )
        self.assertEqual(result.breakdowns["PD"].amount, 9800.0)
        self.assertEqual(result.breakdowns["QC"].amount, 700.0)
        self.assertEqual(result.breakdowns["FC"].amount, 3150.0)
        self.assertEqual(result.breakdowns["DL"].amount, 3150.0)
        self.assertEqual(result.breakdowns["Turnover"].amount, 2100.0)
        self.assertEqual(result.breakdowns["Discount"].amount, 2100.0)
        self.assertEqual(result.incentive_total, 21000.0)
        self.assertEqual(result.base_bonus, 42000.0)          # 3.0 * 14,000
        self.assertEqual(result.position_allowance, 6000.0)   # Workers +6,000
        self.assertEqual(result.grand_total, 69000.0)         # 42,000 + 6,000 + 21,000

    def test_example_2_grade_b_level_2_up(self):
        p = DEFAULT_PRESETS["B"]
        result = calculate_incentive_bonus(
            salary=14000,
            bonus_multiplier=p["bonus_multiplier"],       # 2.5
            incentive_multiplier=p["incentive_multiplier"],  # 2.0
            rates=p["rates"],
            position_allowance=p["allowances"]["Level 2 Up"],  # 3000
            employee_name="น.ส.ใจดี",
            position_level="Level 2 Up",
            grade="B",
        )
        self.assertEqual(result.breakdowns["PD"].amount, 7840.0)
        self.assertEqual(result.breakdowns["QC"].amount, 560.0)
        self.assertEqual(result.breakdowns["FC"].amount, 2520.0)
        self.assertEqual(result.breakdowns["DL"].amount, 2520.0)
        self.assertEqual(result.breakdowns["Turnover"].amount, 1680.0)
        self.assertEqual(result.breakdowns["Discount"].amount, 1680.0)
        self.assertEqual(result.incentive_total, 16800.0)
        self.assertEqual(result.base_bonus, 35000.0)          # 2.5 * 14,000
        self.assertEqual(result.position_allowance, 3000.0)   # Level 2 Up +3,000
        self.assertEqual(result.grand_total, 54800.0)         # 35,000 + 3,000 + 16,800

    def test_grade_c_rates_and_incentive_base_1(self):
        p = DEFAULT_PRESETS["C"]
        result = calculate_incentive_bonus(
            salary=14000,
            bonus_multiplier=p["bonus_multiplier"],       # 2.0
            incentive_multiplier=p["incentive_multiplier"],  # 1.0
            rates=p["rates"],
            position_allowance=p["allowances"]["Workers"],  # 6000
            grade="C",
        )
        # PD: (1.920 - 1.0) * 14000 = 12880
        self.assertEqual(result.breakdowns["PD"].amount, 12880.0)
        self.assertEqual(result.base_bonus, 28000.0)
        self.assertEqual(result.position_allowance, 6000.0)

    def test_grade_e_and_f_allowances(self):
        pe = DEFAULT_PRESETS["E"]
        res_e = calculate_incentive_bonus(
            salary=14000,
            bonus_multiplier=pe["bonus_multiplier"],
            incentive_multiplier=pe["incentive_multiplier"],
            rates=pe["rates"],
            position_allowance=pe["allowances"]["Workers"],
            grade="E",
        )
        self.assertEqual(res_e.base_bonus, 0.0)
        self.assertEqual(res_e.incentive_total, 0.0)
        self.assertEqual(res_e.position_allowance, 6000.0)
        self.assertEqual(res_e.grand_total, 6000.0)

        pf = DEFAULT_PRESETS["F"]
        res_f = calculate_incentive_bonus(
            salary=14000,
            bonus_multiplier=pf["bonus_multiplier"],
            incentive_multiplier=pf["incentive_multiplier"],
            rates=pf["rates"],
            position_allowance=pf["allowances"]["Workers"],
            grade="F",
        )
        self.assertEqual(res_f.grand_total, 0.0)


if __name__ == "__main__":
    unittest.main()

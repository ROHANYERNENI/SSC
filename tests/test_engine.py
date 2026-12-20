import unittest

from nadi.engine import assess
from nadi.parser import parse


def assess_text(text):
    p = parse(text)
    return assess(p.symptoms, p.negated, p.duration_days,
                  p.severity, p.age, p.sex)


class TestEngine(unittest.TestCase):
    def test_probabilities_sum_to_one(self):
        result = assess({"fever", "chills"})
        self.assertAlmostEqual(sum(p for _, p in result.ranked), 1.0,
                               places=6)

    def test_malaria_pattern(self):
        result = assess_text("3 din se bukhar, thand lag rahi hai, "
                             "sir dard, badan dard")
        self.assertEqual(result.top[0].key, "malaria")

    def test_common_cold_is_low(self):
        result = assess_text("halka bukhar, naak beh rahi hai, "
                             "gala kharab")
        self.assertEqual(result.level, "LOW")
        self.assertEqual(result.top[0].key, "viral_fever")

    def test_red_flag_overrides(self):
        result = assess_text("seene me dard hai aur saans phool raha hai")
        self.assertEqual(result.level, "URGENT")
        self.assertTrue(result.red_flags)

    def test_snakebite_urgent(self):
        result = assess_text("pamu karichindi, vaapu vachindi")
        self.assertEqual(result.level, "URGENT")
        self.assertEqual(result.top[0].key, "snakebite")

    def test_negated_fever_lowers_malaria(self):
        with_fever = assess({"fever", "chills", "headache"})
        without = assess({"chills", "headache"}, negated={"fever"})
        p_with = dict((c.key, p) for c, p in with_fever.ranked)["malaria"]
        p_without = dict((c.key, p) for c, p in without.ranked)["malaria"]
        self.assertLess(p_without, p_with)

    def test_child_seen_earlier(self):
        adult = assess({"diarrhoea", "vomiting"}, age=30)
        child = assess({"diarrhoea", "vomiting"}, age=3)
        self.assertGreater(child.score, adult.score)

    def test_tb_pattern(self):
        result = assess_text("2 hafte se khansi, vajan kam ho gaya, "
                             "raat ko paseena")
        self.assertEqual(result.top[0].key, "tuberculosis")

    def test_pregnancy_red_flag(self):
        result = assess_text("pregnant hai, sir dard bahut zyada, "
                             "pairon me sujan")
        self.assertIn(result.level, ("HIGH", "URGENT"))
        self.assertEqual(result.top[0].key, "pre_eclampsia")

    def test_reasons_are_explainable(self):
        result = assess_text("bukhar aur thand lag rahi hai")
        self.assertTrue(any("Malaria" in r for r in result.reasons))

    def test_score_bounds(self):
        result = assess({"fever", "confusion", "seizures", "bleeding"},
                        severity="severe", age=2)
        self.assertLessEqual(result.score, 100)
        self.assertEqual(result.level, "URGENT")


if __name__ == "__main__":
    unittest.main()

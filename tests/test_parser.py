import unittest

from nadi.parser import parse


class TestParser(unittest.TestCase):
    def test_english(self):
        p = parse("fever and headache since 2 days")
        self.assertEqual(p.symptoms, {"fever", "headache"})
        self.assertEqual(p.duration_days, 2)

    def test_hinglish(self):
        p = parse("3 din se bukhar hai, thand lag rahi hai, sir dard bhi")
        self.assertTrue({"fever", "chills", "headache"} <= p.symptoms)
        self.assertEqual(p.duration_days, 3)

    def test_telugu(self):
        p = parse("jvaram undi, daggu, gonthu noppi")
        self.assertTrue({"fever", "cough", "sore_throat"} <= p.symptoms)

    def test_negation_english(self):
        p = parse("cough but no fever")
        self.assertIn("cough", p.symptoms)
        self.assertIn("fever", p.negated)

    def test_negation_hinglish(self):
        p = parse("bukhar nahi hai, sirf khansi hai")
        self.assertIn("fever", p.negated)
        self.assertIn("cough", p.symptoms)

    def test_negation_telugu(self):
        p = parse("jvaram ledu, daggu undi")
        self.assertIn("fever", p.negated)
        self.assertIn("cough", p.symptoms)

    def test_duration_weeks(self):
        self.assertEqual(parse("khansi 2 hafte se").duration_days, 14)

    def test_severity(self):
        self.assertEqual(parse("bahut zyada sir dard").severity, "severe")
        self.assertEqual(parse("halka bukhar").severity, "mild")

    def test_age_and_sex(self):
        p = parse("45 saal ka aadmi, seene me dard")
        self.assertEqual(p.age, 45)
        self.assertEqual(p.sex, "M")
        self.assertEqual(parse("pregnant hai").sex, "F")

    def test_empty(self):
        p = parse("")
        self.assertEqual(p.symptoms, set())


if __name__ == "__main__":
    unittest.main()

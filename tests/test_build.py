import unittest
from build import convert

class ConversionTest(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(convert({"version":3,"rules":[{"domain":["exact.example"],"domain_suffix":["example.com"],"domain_keyword":["test"],"domain_regex":[r"^a\d+\.example$"],"ip_cidr":["192.0.2.1/24","2001:db8::/32"]}]}),
          {"domain":["+.example.com","exact.example"],"ipcidr":["192.0.2.0/24","2001:db8::/32"],"classical":["DOMAIN-KEYWORD,test",r"DOMAIN-REGEX,^a\d+\.example$"]})
    def test_unknown(self):
        for rule in [{"invert":True,"domain":["a.example"]},{"type":"logical","rules":[]},{"domain":["*.example"]}]:
            with self.assertRaises(ValueError):
                convert({"version":3,"rules":[rule]})
    def test_empty(self):
        with self.assertRaises(ValueError):
            convert({"version":3,"rules":[]})

    def test_regex_commas(self):
        pattern = r"^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$"
        self.assertEqual(convert({"version":3,"rules":[{"domain_regex":[pattern]}]})["classical"],["DOMAIN-REGEX,"+pattern])
        with self.assertRaises(ValueError):
            convert({"version":3,"rules":[{"domain_keyword":["bad,keyword"]}]})

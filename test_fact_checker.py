import unittest
from main import (
    TextPreprocessor, ClaimExtractor, SimpleTranslator,
    FactComparator, FactChecker, FactCheckResult
)

class TestTextPreprocessor(unittest.TestCase):
    def test_remove_emojis(self):
        text = "I love Python 😊 #coding"
        result = TextPreprocessor.remove_emojis(text)
        self.assertNotIn('😊', result)
        self.assertIn('Python', result)
    
    def test_remove_noise(self):
        text = "@user Check this http://example.com #hashtag"
        result = TextPreprocessor.remove_noise(text)
        self.assertNotIn('http', result)
        self.assertNotIn('@', result)
        self.assertNotIn('#', result)
    
    def test_preprocess_full(self):
        text = "This is great! 🎉 #awesome http://test.com"
        result = TextPreprocessor.preprocess(text)
        self.assertNotIn('🎉', result)
        self.assertNotIn('http', result)
        self.assertIn('This', result)
        self.assertNotIn('#', result)

class TestClaimExtractor(unittest.TestCase):
    def test_extract_simple_claim(self):
        text = "Water is essential for life"
        claims = ClaimExtractor.extract_claims(text)
        self.assertGreater(len(claims), 0)
        self.assertTrue(any('Water' in claim for claim in claims))
    
    def test_extract_multiple_claims(self):
        text = "The Earth is round. Earth revolves around the Sun. This is science."
        claims = ClaimExtractor.extract_claims(text)
        self.assertGreaterEqual(len(claims), 1)
    
    def test_minimum_claim_length(self):
        text = "This is bad. OK."
        claims = ClaimExtractor.extract_claims(text)
        self.assertTrue(all(len(c.split()) >= 3 for c in claims if 'keyword' in c.lower()
                           or any(kw in c.lower() for kw in ['is', 'are'])))

class TestSimpleTranslator(unittest.TestCase):
    def test_detect_english(self):
        text = "Hello world"
        lang = SimpleTranslator.detect_language(text)
        self.assertEqual(lang, 'en')
    
    def test_detect_hindi(self):
        text = "नमस्ते दुनिया"
        lang = SimpleTranslator.detect_language(text)
        self.assertEqual(lang, 'hi')
    
    def test_already_english(self):
        text = "This is already in English"
        result = SimpleTranslator.translate_to_english(text)
        self.assertEqual(result, text)

class TestFactComparator(unittest.TestCase):
    def test_similarity_identical(self):
        similarity = FactComparator.calculate_similarity(
            "The Earth is round",
            "The Earth is round"
        )
        self.assertEqual(similarity, 1.0)
    
    def test_similarity_different(self):
        similarity = FactComparator.calculate_similarity(
            "The Earth is round",
            "The Moon is made of cheese"
        )
        self.assertLess(similarity, 0.5)
    
    def test_find_best_match(self):
        facts = [
            {'statement': 'Water is liquid', 'verdict': 'TRUE'},
            {'statement': 'Fire is hot', 'verdict': 'TRUE'},
        ]
        claim = "Water is a liquid"
        match, score, method, keywords = FactComparator.find_best_match(claim, facts)
        self.assertEqual(match, 'Water is liquid')
        self.assertGreater(score, 0.8)
        self.assertIsInstance(keywords, list)

class TestFactChecker(unittest.TestCase):
    def setUp(self):
        self.facts = [
            {'statement': 'The Earth is round', 'verdict': 'TRUE'},
            {'statement': 'Water boils at 100 degrees', 'verdict': 'TRUE'},
            {'statement': 'The Earth is flat', 'verdict': 'FALSE'},
        ]
        self.checker = FactChecker(self.facts)
    
    def test_check_single_post(self):
        results = self.checker.check_post("The Earth is round")
        self.assertGreater(len(results), 0)
        self.assertIsInstance(results[0], FactCheckResult)
    
    def test_check_multiple_posts(self):
        posts = [
            "The Earth is round",
            "Water boils at 100 degrees",
            "The Earth is flat"
        ]
        results = self.checker.check_posts(posts)
        self.assertGreaterEqual(len(results), 3)
    
    def test_result_structure(self):
        results = self.checker.check_post("The Earth is round")
        result = results[0]
        self.assertIsNotNone(result.post)
        self.assertIsNotNone(result.claim)
        self.assertIn(result.verdict, ['TRUE', 'FALSE', 'UNCERTAIN'])
        self.assertGreaterEqual(result.confidence, 0.0)
        self.assertLessEqual(result.confidence, 1.0)
    
    def test_true_verdict(self):
        results = self.checker.check_post("The Earth is round")
        result = results[0]
        self.assertIn(result.verdict, ['TRUE', 'UNCERTAIN'])
        if result.verdict == 'TRUE':
            self.assertGreaterEqual(result.confidence, 0.75)
    
    def test_false_verdict(self):
        results = self.checker.check_post("The Earth is flat")
        result = results[0]
        if result.verdict == 'FALSE':
            self.assertGreaterEqual(result.confidence, 0.75)

class TestIntegration(unittest.TestCase):
    def test_full_pipeline_with_emojis(self):
        facts = [{'statement': 'Water is essential', 'verdict': 'TRUE'}]
        checker = FactChecker(facts)
        post = "Water is essential for life 💧 #science"
        results = checker.check_post(post)
        self.assertGreater(len(results), 0)
        self.assertTrue(any(len(r.claim) > 3 for r in results))
    
    def test_confidence_scores(self):
        facts = [
            {'statement': 'London is the capital of England', 'verdict': 'TRUE'},
        ]
        checker = FactChecker(facts)
        results1 = checker.check_post("London is the capital of England")
        results2 = checker.check_post("London is in England")
        if results1 and results2:
            self.assertGreater(results1[0].confidence, results2[0].confidence)

def run_tests():
    unittest.main(argv=[''], verbosity=2, exit=False)

if __name__ == '__main__':
    run_tests()

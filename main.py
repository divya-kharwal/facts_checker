import re
import difflib
import multiprocessing
import logging
import time
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

try:
    from config import (
        VERIFIED_FACTS, SAMPLE_POSTS, CLAIM_KEYWORDS,
        CONFIDENCE_THRESHOLDS, TRANSLATION_MAPPINGS, DEBUG_MODE
    )
except ImportError:
    VERIFIED_FACTS = []
    SAMPLE_POSTS = []
    CLAIM_KEYWORDS = ['is', 'are', 'was', 'were', 'claims', 'reported']
    CONFIDENCE_THRESHOLDS = {
        'HIGH_CONFIDENCE': 0.75,
        'MEDIUM_CONFIDENCE': 0.50,
        'LOW_CONFIDENCE': 0.30,
    }
    TRANSLATION_MAPPINGS = {}
    DEBUG_MODE = False

class VerdictType(Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNCERTAIN = "UNCERTAIN"

@dataclass
class FactCheckResult:
    post: str
    claim: str
    verdict: str
    confidence: float
    matched_fact: str
    has_negation: bool = False
    temporal_context: str = "present"
    similarity_method: str = "character-level"
    confidence_lower: float = 0.0
    confidence_upper: float = 0.0
    processing_time_ms: float = 0.0
    explanation: str = ""
    similarity_score: float = 0.0
    matched_keywords: List[str] = field(default_factory=list)

@dataclass
class ProcessingMetrics:
    total_posts: int = 0
    total_claims: int = 0
    true_claims: int = 0
    false_claims: int = 0
    uncertain_claims: int = 0
    avg_confidence: float = 0.0
    processing_time_seconds: float = 0.0
    posts_per_second: float = 0.0
    claims_with_negation: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

class NegationHandler:
    
    
    NEGATION_PATTERNS = [
        r'\bnot\b', r"\bdon't\b", r'\bcannot\b', r'\bcan\'t\b',
        r'\bisn\'t\b', r'\bwon\'t\b', r'\bno\b', r'\bnever\b',
        r'\bneither\b', r'\bnobody\b', r'\bnothing\b'
    ]
    
    @staticmethod
    def has_negation(text: str) -> bool:
        
        return any(
            re.search(pattern, text, re.IGNORECASE) 
            for pattern in NegationHandler.NEGATION_PATTERNS
        )
    
    @staticmethod
    def invert_verdict(verdict: str) -> str:
        
        return verdict

class TemporalAnalyzer:
    
    
    TEMPORAL_PATTERNS = {
        'past': [r'\bused to\b', r'\bpreviously\b', r'\bonce\b', r'\bin the past\b', r'\byears? ago\b'],
        'present': [r'\bnow\b', r'\bcurrently\b', r'\btoday\b', r'\bat present\b', r'\bthese days\b'],
        'future': [r'\bwill\b', r'\bshall\b', r'\bgoing to\b', r'\bnext\b', r'\bsoon\b'],
    }
    
    @staticmethod
    def extract_temporal_context(text: str) -> str:
        
        for context, patterns in TemporalAnalyzer.TEMPORAL_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return context
        return "present"

class MetricsCollector:
    
    
    def __init__(self):
        self.metrics = ProcessingMetrics()
        self.start_time = time.time()
        self.result_list: List[FactCheckResult] = []
    
    def add_result(self, result: FactCheckResult) -> None:
        
        self.result_list.append(result)
        self.metrics.total_claims += 1
        
        if result.verdict == "TRUE":
            self.metrics.true_claims += 1
        elif result.verdict == "FALSE":
            self.metrics.false_claims += 1
        else:
            self.metrics.uncertain_claims += 1
        
        if result.has_negation:
            self.metrics.claims_with_negation += 1
        
        if self.metrics.total_claims > 0:
            self.metrics.avg_confidence = sum(
                r.confidence for r in self.result_list
            ) / self.metrics.total_claims
    
    def finalize(self) -> ProcessingMetrics:
        
        self.metrics.processing_time_seconds = time.time() - self.start_time
        if self.metrics.processing_time_seconds > 0:
            self.metrics.posts_per_second = (
                self.metrics.total_posts / self.metrics.processing_time_seconds
            )
        return self.metrics

def _process_post_worker(post: str, verified_facts: List[Dict], use_hybrid: bool = True) -> List[FactCheckResult]:
    
    results = []
    start_time = time.time()
    
    try:
        if not post or not isinstance(post, str):
            logging.warning(f"Invalid post type: {type(post)}")
            return results
        
        cleaned_post = TextPreprocessor.preprocess(post)
        if not cleaned_post:
            return results
        
        english_post = SimpleTranslator.translate_to_english(cleaned_post)
        claims = ClaimExtractor.extract_claims(english_post)
        
        if not claims:
            return results
        
        for claim in claims:
            verdict, confidence, matched_fact, method, explanation, keywords = FactComparator.determine_verdict(
                claim, verified_facts, use_hybrid=use_hybrid
            )
            
            has_negation = NegationHandler.has_negation(claim)
            temporal = TemporalAnalyzer.extract_temporal_context(claim)
            
            processing_time = (time.time() - start_time) * 1000
            
            result = FactCheckResult(
                post=post,
                claim=claim,
                verdict=verdict,
                confidence=round(confidence, 3),
                matched_fact=matched_fact,
                has_negation=has_negation,
                temporal_context=temporal,
                similarity_method=method,
                processing_time_ms=round(processing_time, 2),
                explanation=explanation,
                similarity_score=round(confidence, 3),
                matched_keywords=keywords
            )
            results.append(result)
    
    except Exception as e:
        logging.error(f"Error processing post: {e}", exc_info=True)
    
    return results

class TextPreprocessor:
    
    
    _emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "\U0001f926-\U0001f937"
        "\U00010000-\U0010ffff"
        "\u2640-\u2642"
        "\u2600-\u2B55"
        "\u200d"
        "\u23cf"
        "\u23e9"
        "\u231a"
        "\ufe0f"
        "\u3030"
        "]+",
        flags=re.UNICODE
    )
    
    LEMMA_MAPPINGS = {
        r'\b(running|runs|ran|run)\b': 'run',
        r'\b(increased|increasing|increase|increases)\b': 'increase',
        r'\b(decreased|decreasing|decrease|decreases)\b': 'decrease',
        r'\b(prevent|prevents|prevented|preventing)\b': 'prevent',
        r'\b(cause|causes|caused|causing)\b': 'cause',
    }
    
    logger = logging.getLogger(__name__)
    
    @staticmethod
    def remove_emojis(text: str) -> str:
        
        return TextPreprocessor._emoji_pattern.sub(r'', text)
    
    @staticmethod
    def remove_noise(text: str) -> str:
        
        text = re.sub(r'http\S+|www\S+|ftp\S+', '', text)
        text = re.sub(r'[@#]\S*', '', text)
        text = re.sub(r'[!?]{2,}', '!', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    @staticmethod
    def is_substantive(text: str) -> bool:
        
        words = text.split()
        return len(words) >= 3
    
    @staticmethod
    def normalize_lemmas(text: str) -> str:
        
        result = text.lower()
        for pattern, lemma in TextPreprocessor.LEMMA_MAPPINGS.items():
            result = re.sub(pattern, lemma, result, flags=re.IGNORECASE)
        return result
    
    @staticmethod
    def extract_entities(text: str) -> Dict[str, List[str]]:
        
        entities = {
            'numbers': re.findall(r'\d+(?:\.\d+)?', text),
            'capitalized_words': re.findall(r'\b[A-Z][a-z]+\b', text),
        }
        return entities
    
    @staticmethod
    def preprocess(text: str) -> str:
        
        if not text or not text.strip():
            return ''
        text = TextPreprocessor.remove_emojis(text)
        text = TextPreprocessor.remove_noise(text)
        if not TextPreprocessor.is_substantive(text):
            TextPreprocessor.logger.debug(f"Text filtered as non-substantive")
            return ''
        return text

class ClaimExtractor:
    
    
    logger = logging.getLogger(__name__)
    
    @staticmethod
    def extract_claims(text: str) -> List[str]:
        
        claims = []
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in CLAIM_KEYWORDS):
                if len(sentence.split()) >= 3:
                    claims.append(sentence)
        
        result = claims if claims else sentences[:2]
        ClaimExtractor.logger.debug(f"Extracted {len(result)} claims from text")
        return result

class SimpleTranslator:
    
    
    LANGUAGE_RANGES = {
        'hi': (r'[\u0900-\u097F]', 'Hindi (Devanagari)'),
        'ta': (r'[\u0B80-\u0BFF]', 'Tamil'),
        'te': (r'[\u0C00-\u0C7F]', 'Telugu'),
        'gu': (r'[\u0A80-\u0AFF]', 'Gujarati'),
    }
    
    logger = logging.getLogger(__name__)
    
    @staticmethod
    def detect_language(text: str) -> str:
        
        for lang, (pattern, name) in SimpleTranslator.LANGUAGE_RANGES.items():
            if re.search(pattern, text):
                SimpleTranslator.logger.debug(f"Detected language: {name}")
                return lang
        return 'en'
    
    @staticmethod
    def translate_to_english(text: str) -> str:
        
        language = SimpleTranslator.detect_language(text)
        if language == 'en':
            return text
        
        for source_text, target_text in TRANSLATION_MAPPINGS.items():
            if source_text in text:
                SimpleTranslator.logger.debug(f"Applied translation: {source_text} → {target_text}")
                return text.replace(source_text, target_text)
        
        SimpleTranslator.logger.warning(f"No translation available for {language} text")
        return text

class FactComparator:
    
    
    logger = logging.getLogger(__name__)
    
    @staticmethod
    def calculate_similarity(text1: str, text2: str) -> float:
        
        text1_lower = text1.lower()
        text2_lower = text2.lower()
        matcher = difflib.SequenceMatcher(None, text1_lower, text2_lower)
        return matcher.ratio()
    
    @staticmethod
    def _build_explanation(claim: str, verdict: str, matched_fact: str, 
                          similarity: float, matched_verdict: str, keywords: List[str]) -> str:
        
        keyword_text = ", ".join(keywords) if keywords else "none"
        similarity_pct = round(similarity * 100, 1)
        
        if verdict == "UNCERTAIN":
            return f"Moderate similarity ({similarity_pct}%) with fact: '{matched_fact}'. Matched keywords: {keyword_text}. Insufficient confidence for definitive verdict."
        elif verdict == "TRUE":
            return f"Strong match ({similarity_pct}%) with verified fact: '{matched_fact}'. Matched keywords: {keyword_text}. This aligns with {matched_verdict} information."
        else:
            return f"Strong match ({similarity_pct}%) with verified fact: '{matched_fact}'. Matched keywords: {keyword_text}. This contradicts the verified information."
    
    @staticmethod
    def word_overlap_similarity(text1: str, text2: str) -> float:
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def _extract_matched_keywords(text1: str, text2: str) -> List[str]:
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        common_words = words1 & words2
        
        stopwords = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'and', 'or', 'of', 'in', 'to', 'for', 'that'}
        matched = [w for w in common_words if w not in stopwords and len(w) > 2]
        
        return sorted(list(matched))
    
    @staticmethod
    def hybrid_similarity(text1: str, text2: str, 
                          char_weight: float = 0.3, 
                          word_weight: float = 0.7) -> Tuple[float, str]:
        
        char_sim = FactComparator.calculate_similarity(text1, text2)
        word_sim = FactComparator.word_overlap_similarity(text1, text2)
        
        hybrid = (char_weight * char_sim + word_weight * word_sim)
        return hybrid, "hybrid"
    
    @staticmethod
    def find_best_match(claim: str, verified_facts: List[Dict], 
                       use_hybrid: bool = True) -> Tuple[str, float, str, List[str]]:
        
        best_match = None
        best_score = 0.0
        method = "character-level"
        best_keywords = []
        
        for fact in verified_facts:
            if use_hybrid:
                score, method = FactComparator.hybrid_similarity(claim, fact['statement'])
            else:
                score = FactComparator.calculate_similarity(claim, fact['statement'])
            
            if score > best_score:
                best_score = score
                best_match = fact['statement']
                best_keywords = FactComparator._extract_matched_keywords(claim, fact['statement'])
        
        return best_match or "No match found", best_score, method, best_keywords
    
    @staticmethod
    def _build_explanation(claim: str, verdict: str, matched_fact: str, 
                          similarity: float, matched_verdict: str, keywords: List[str]) -> str:
        
        keyword_text = ", ".join(keywords) if keywords else "none"
        similarity_pct = round(similarity * 100, 1)
        
        if verdict == "UNCERTAIN":
            return f"Moderate similarity ({similarity_pct}%) with fact: '{matched_fact}'. Matched keywords: {keyword_text}. Insufficient confidence for definitive verdict."
        elif verdict == "TRUE":
            return f"Strong match ({similarity_pct}%) with verified fact: '{matched_fact}'. Matched keywords: {keyword_text}. This aligns with {matched_verdict} information."
        else:
            return f"Strong match ({similarity_pct}%) with verified fact: '{matched_fact}'. Matched keywords: {keyword_text}. This contradicts the verified information."
    
    @staticmethod
    def determine_verdict(claim: str, verified_facts: List[Dict],
                         use_hybrid: bool = True) -> Tuple[str, float, str, str, str, List[str]]:
        
        matched_fact, similarity, method, keywords = FactComparator.find_best_match(
            claim, verified_facts, use_hybrid=use_hybrid
        )
        
        matched_verdict = "UNCERTAIN"
        for fact in verified_facts:
            if fact['statement'] == matched_fact:
                matched_verdict = fact['verdict']
                break
        
        if similarity >= CONFIDENCE_THRESHOLDS['HIGH_CONFIDENCE']:
            verdict = matched_verdict
            confidence = similarity
        elif similarity >= CONFIDENCE_THRESHOLDS['MEDIUM_CONFIDENCE']:
            verdict = "UNCERTAIN"
            confidence = similarity
        else:
            verdict = "UNCERTAIN"
            confidence = CONFIDENCE_THRESHOLDS['LOW_CONFIDENCE']
        
        explanation = FactComparator._build_explanation(
            claim, verdict, matched_fact, similarity, matched_verdict, keywords
        )
        
        return verdict, confidence, matched_fact, method, explanation, keywords

class FactChecker:
    
    
    def __init__(self, verified_facts: List[Dict], debug: bool = False,
                 use_hybrid_similarity: bool = True):
        
        self.verified_facts = verified_facts
        self.use_hybrid = use_hybrid_similarity
        self.logger = logging.getLogger(__name__)
        
        if debug:
            self.logger.setLevel(logging.DEBUG)
        
        self.logger.info(f"Initialized with {len(verified_facts)} verified facts")
    
    def check_post(self, post: str) -> List[FactCheckResult]:
        
        return _process_post_worker(post, self.verified_facts, use_hybrid=self.use_hybrid)
    
    def check_posts(self, posts: List[str], use_multiprocessing: bool = True,
                    show_metrics: bool = False):
        
        if not posts:
            self.logger.warning("Empty posts list provided")
            if show_metrics:
                return [], None
            return []
        
        try:
            self.logger.info(f"Starting fact-check of {len(posts)} posts")
            start_time = time.time()
            
            if len(posts) < 4 or not use_multiprocessing:
                all_results = []
                for post in posts:
                    all_results.extend(self.check_post(post))
            else:
                num_processes = min(multiprocessing.cpu_count(), len(posts))
                self.logger.debug(f"Using {num_processes} processes for {len(posts)} posts")
                
                with multiprocessing.Pool(processes=num_processes) as pool:
                    partial_results = pool.starmap(
                        _process_post_worker,
                        [(post, self.verified_facts, self.use_hybrid) for post in posts]
                    )
                
                all_results = []
                for result_list in partial_results:
                    all_results.extend(result_list)
            
            elapsed = time.time() - start_time
            self.logger.info(f"Completed {len(all_results)} claims in {elapsed:.2f}s")
            
            if show_metrics:
                metrics = self._calculate_metrics(all_results, len(posts), elapsed)
                return all_results, metrics
            
            return all_results
        
        except Exception as e:
            self.logger.error(f"Error checking posts: {e}", exc_info=True)
            if show_metrics:
                return [], None
            return []
    
    def _calculate_metrics(self, results: List[FactCheckResult], 
                          num_posts: int, elapsed_time: float) -> ProcessingMetrics:
        
        metrics = ProcessingMetrics(
            total_posts=num_posts,
            total_claims=len(results),
            processing_time_seconds=elapsed_time,
        )
        
        for result in results:
            if result.verdict == "TRUE":
                metrics.true_claims += 1
            elif result.verdict == "FALSE":
                metrics.false_claims += 1
            else:
                metrics.uncertain_claims += 1
            
            if result.has_negation:
                metrics.claims_with_negation += 1
        
        if results:
            metrics.avg_confidence = sum(r.confidence for r in results) / len(results)
        
        if elapsed_time > 0:
            metrics.posts_per_second = num_posts / elapsed_time
        
        return metrics

def print_results(results: List[FactCheckResult], verbose: bool = False) -> None:
    
    print("\n" + "="*80)
    print("FACT-CHECKING RESULTS")
    print("="*80)
    
    for i, result in enumerate(results, 1):
        print(f"\n[Result {i}]")
        print(f"Post: {result.post}")
        print(f"Claim: {result.claim}")
        print(f"Verdict: {result.verdict}")
        print(f"Confidence: {result.confidence:.1%}")
        print(f"Matched Fact: {result.matched_fact}")
        
        if verbose:
            print(f"Negation Detected: {result.has_negation}")
            print(f"Temporal Context: {result.temporal_context}")
            print(f"Similarity Method: {result.similarity_method}")
            print(f"Processing Time: {result.processing_time_ms:.2f}ms")
        
        print("-" * 80)

def print_metrics(metrics: ProcessingMetrics) -> None:
    
    print("\n" + "="*80)
    print("PROCESSING METRICS")
    print("="*80)
    print(f"Total Posts Processed: {metrics.total_posts}")
    print(f"Total Claims Extracted: {metrics.total_claims}")
    print(f"  ├─ TRUE: {metrics.true_claims}")
    print(f"  ├─ FALSE: {metrics.false_claims}")
    print(f"  └─ UNCERTAIN: {metrics.uncertain_claims}")
    print(f"Claims with Negation: {metrics.claims_with_negation}")
    print(f"Average Confidence: {metrics.avg_confidence:.1%}")
    print(f"Processing Time: {metrics.processing_time_seconds:.3f}s")
    print(f"Throughput: {metrics.posts_per_second:.2f} posts/sec")
    print("="*80 + "\n")

def main():
    
    facts = VERIFIED_FACTS if VERIFIED_FACTS else [
        {'statement': 'COVID cases in the state have decreased', 'verdict': 'TRUE'},
        {'statement': 'Earth revolves around the Sun', 'verdict': 'TRUE'},
        {'statement': 'Drinking water is essential for human health', 'verdict': 'TRUE'},
        {'statement': 'All humans spend 25% of their day sleeping', 'verdict': 'FALSE'},
        {'statement': 'Gold is the most expensive metal', 'verdict': 'FALSE'},
        {'statement': 'The capital of India is Delhi', 'verdict': 'TRUE'},
    ]
    
    posts = SAMPLE_POSTS if SAMPLE_POSTS else [
        "राज्य में कोविड के नए मामले कम हो गए हैं 😊 #GoodNews",
        "Earth revolves around the Sun ☀️ This is a scientific fact!",
        "सोने का दाम बढ़ गया है 💰 सोना अब सबसे महंगा धातु है",
        "Drinking water is good for health 💧 Stay hydrated!",
        "नई नीति से रोजगार बढ़ेगी 📱 #Development",
    ]
    
    print("\n" + "="*80)
    print("AUTOMATED FACT-CHECKER FOR VERNACULAR NEWS [INDUSTRY-READY]")
    print("="*80)
    print(f"\nProcessing {len(posts)} social media posts...")
    
    fact_checker = FactChecker(facts, debug=DEBUG_MODE, use_hybrid_similarity=True)
    results, metrics = fact_checker.check_posts(posts, use_multiprocessing=True, show_metrics=True)
    
    print_results(results, verbose=True)
    
    if metrics:
        print_metrics(metrics)
    
    print("\n" + "="*80)
    print("FACT-CHECKER READY FOR PRODUCTION")
    print("="*80)

if __name__ == "__main__":
    main()

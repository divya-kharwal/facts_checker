VERIFIED_FACTS = [
    {
        'statement': 'COVID cases in the state have decreased',
        'verdict': 'TRUE'
    },
    {
        'statement': 'Earth revolves around the Sun',
        'verdict': 'TRUE'
    },
    {
        'statement': 'Drinking water is essential for human health',
        'verdict': 'TRUE'
    },
    {
        'statement': 'All humans spend 25% of their day sleeping',
        'verdict': 'FALSE'
    },
    {
        'statement': 'Gold is the most expensive metal',
        'verdict': 'FALSE'
    },
    {
        'statement': 'The capital of India is Delhi',
        'verdict': 'TRUE'
    },
    {
        'statement': 'Vaccines cause autism',
        'verdict': 'FALSE'
    },
    {
        'statement': 'Climate change is real and caused by human activity',
        'verdict': 'TRUE'
    },
    {
        'statement': 'The earth is flat',
        'verdict': 'FALSE'
    },
    {
        'statement': 'Regular exercise improves health',
        'verdict': 'TRUE'
    },
]

SAMPLE_POSTS = [
    "राज्य में कोविड के नए मामले कम हो गए हैं 😊 #GoodNews",
    "Earth revolves around the Sun ☀️ This is a scientific fact!",
    "सोने का दाम बढ़ गया है 💰 सोना अब सबसे महंगा धातु है",
    "Drinking water is good for health 💧 Stay hydrated!",
    "नई नीति से रोजगार बढ़ेगी 📱 #Development",
]

SUPPORTED_LANGUAGES = {
    'en': 'English',
    'hi': 'Hindi (Devanagari)',
    'ta': 'Tamil',
    'te': 'Telugu',
    'gu': 'Gujarati',
}

TRANSLATION_MAPPINGS = {
    'राज्य में कोविड के नए मामले कम हो गए हैं': 
        'COVID cases in the state have decreased',
    'नई नीति से रोजगार बढ़ेगी': 
        'New policy will increase employment',
    'सोने का दाम बढ़ गया है': 
        'Gold price has increased',
    'गुड न्यूज': 'Good News',
    'डेवलपमेंट': 'Development',
}

CONFIDENCE_THRESHOLDS = {
    'HIGH_CONFIDENCE': 0.75,
    'MEDIUM_CONFIDENCE': 0.50,
    'LOW_CONFIDENCE': 0.30,
}
CLAIM_KEYWORDS = [
    'is', 'are', 'was', 'were', 'will be', 'can',
    'says', 'claims', 'reported', 'according to',
    'shows', 'proves', 'demonstrates',
    'found', 'discovered', 'revealed', 'announced',
]

MINIMUM_CLAIM_LENGTH = 3
EMOJI_REMOVAL_ENABLED = True
REMOVE_URLS = True
REMOVE_MENTIONS = True
REMOVE_HASHTAGS = True
NORMALIZE_WHITESPACE = True
VERBOSE_MODE = True
SHOW_MATCHED_FACT = True
SHOW_CONFIDENCE_SCORE = True
SHOW_SUMMARY_STATS = True
DEBUG_MODE = False
LOG_CLAIMS_EXTRACTION = False
LOG_TRANSLATION = False

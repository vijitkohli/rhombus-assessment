"""Turn a natural-language prompt into a regex using Gemini.

Results are cached in Redis, so the same prompt only calls the LLM once.
The regex is validated before we hand it to Spark.
"""

import hashlib
import re

import google.generativeai as genai
from django.conf import settings
from django.core.cache import cache

MODEL_NAME = 'gemini-2.5-flash'

CACHE_PREFIX = 'llm_regex:'

# Reject regexes that are too long or look like they could cause
# catastrophic backtracking (ReDoS).
MAX_REGEX_LENGTH = 1000
# Matches a quantified group whose body is a single quantified atom, like
# (a+)+ or ([a-z]*)* . Patterns like (?:[a-z]+\.)+ are fine because the '.'
# separates each repeat, so they are not matched here.
NESTED_QUANTIFIER = re.compile(
    r'\((?:\?:)?(?:\[[^\]]*\]|\\?[^\[\](){}])(?:[*+]|\{\d*,?\d*\})\)(?:[*+]|\{\d*,?\d*\})'
)

SYSTEM_PROMPT = (
    "You are a regex generator. Convert the user's natural-language description "
    "into a single regular expression. Output ONLY the raw regex pattern. "
    "No explanation, no markdown, no code fences, no quotes, no leading/trailing "
    "whitespace. Use standard PCRE-compatible syntax."
)


class RegexValidationError(Exception):
    """Raised when a generated pattern is invalid or unsafe to run."""


def normalize(prompt):
    return prompt.lower().strip()


def strip_fences(text):
    """Remove markdown code fences if the model adds them anyway."""
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```[a-zA-Z]*\n?', '', text)
        text = re.sub(r'\n?```$', '', text)
    return text.strip().strip('`').strip()


def validate_regex(pattern):
    """Check the pattern is non-empty, not too long, safe, and compiles."""
    if not pattern:
        raise RegexValidationError('Empty pattern.')
    if len(pattern) > MAX_REGEX_LENGTH:
        raise RegexValidationError(
            f'Pattern too long ({len(pattern)} > {MAX_REGEX_LENGTH}).'
        )
    if NESTED_QUANTIFIER.search(pattern):
        raise RegexValidationError(
            'Pattern contains nested quantifiers (ReDoS risk).'
        )
    try:
        re.compile(pattern)
    except re.error as exc:
        raise RegexValidationError(f'Invalid regex: {exc}') from exc
    return pattern


def call_gemini(prompt):
    if not settings.GEMINI_API_KEY:
        raise RegexValidationError('GEMINI_API_KEY is not configured.')
    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(MODEL_NAME, system_instruction=SYSTEM_PROMPT)
    response = model.generate_content(prompt)
    return strip_fences(response.text)


def get_regex(prompt):
    """Return a validated regex for a prompt, using the cache when possible."""
    # Hash the prompt so the cache key is a safe fixed length.
    digest = hashlib.sha256(normalize(prompt).encode()).hexdigest()
    key = CACHE_PREFIX + digest

    cached = cache.get(key)
    if cached is not None:
        return cached

    pattern = validate_regex(call_gemini(prompt))
    cache.set(key, pattern, timeout=None)  # keep forever - prompt->regex is stable
    return pattern

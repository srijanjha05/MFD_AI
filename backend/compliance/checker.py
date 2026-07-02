import re
from dataclasses import dataclass, field

DISCLAIMER_TEMPLATE = "\n\n— {rm_name}, Compoundexpress Relationship Manager"

# reengagement_28 drafts must literally end with this placeholder (the RM's
# cue to personalise before sending) — the disclaimer sign-off has to be
# inserted before it, not appended after, or the placeholder would no longer
# be the true final line.
PERSONALISATION_PLACEHOLDER = "[Add personal note here]"

# RED: Competitor comparison — requires a comparison phrase AND a competitor/generic reference
COMPETITOR_COMPARISON_PHRASES = [
    "better than", "beats", "superior to", "outperforms", "way ahead of",
    "crushes", "destroys the competition",
]

COMPETITOR_REFERENCES = [
    "the competition", "other platforms",
]

# RED: Platform-performance guarantee phrases
UPTIME_GUARANTEE_PHRASES = [
    "100% uptime", "never goes down", "always works", "guaranteed uptime",
    "zero downtime", "never fails", "100% reliable",
]

# RED: Cross-MFD business name heuristic — matches "<ProperCaseWords> <BusinessSuffix>".
# Prefix words must start with uppercase so that lowercase conjunctions/verbs ("note that",
# "flag that") are not mistakenly captured as part of a business name.
BUSINESS_NAME_RE = re.compile(
    r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\s+'
    r'(?:Advisors?|Wealth|Financial\s+Services?|Capital|Investments?|Associates?)\b'
)

SALUTATION_WORDS = {"dear", "hi", "hello", "hey"}

# Hallucinated numbers
PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
RUPEE_RE = re.compile(r"(?:₹|Rs\.?\s*)\s*([\d,]+(?:\.\d+)?)")

# AMBER: Informal/unprofessional language
INFORMAL_WORD_RE = re.compile(
    r'\b(?:lol|gonna|wanna|bro|dude|omg|btw|pls|plz|gotta|yo|ya)\b',
    re.IGNORECASE,
)

# AMBER: Predictions stated as certainties
CERTAINTY_PATTERNS = [
    (re.compile(r"\bwill\s+definitely\b", re.IGNORECASE), "will definitely"),
    (re.compile(r"\bguaranteed\s+to\s+happen\b", re.IGNORECASE), "guaranteed to happen"),
    (re.compile(r"\b100%\s+will\b", re.IGNORECASE), "100% will"),
]


@dataclass
class ComplianceResult:
    badge: str
    blocked: bool
    reasons: list = field(default_factory=list)
    final_content: str = ""


def _numeric_values(vars_used: dict) -> set:
    values = set()
    for v in vars_used.values():
        try:
            values.add(round(float(str(v).replace(",", "")), 2))
        except (ValueError, TypeError):
            continue
    return values


class ComplianceChecker:
    def check(self, content: str, vars_used: dict, intended_mfd_name: str = None) -> ComplianceResult:
        reasons = []
        amber_reasons = []
        lower = content.lower()

        # RED: Competitor comparison (phrase + generic/competitor reference)
        found_comparison = any(phrase in lower for phrase in COMPETITOR_COMPARISON_PHRASES)
        if found_comparison:
            if any(ref in lower for ref in COMPETITOR_REFERENCES):
                matched = next(p for p in COMPETITOR_COMPARISON_PHRASES if p in lower)
                reasons.append(f"Unverified competitor comparison: '{matched}' with competitor reference")

        # RED: Platform-performance guarantees
        for phrase in UPTIME_GUARANTEE_PHRASES:
            if phrase in lower:
                reasons.append(f"Platform-performance guarantee phrase found: '{phrase}'")

        # RED: Cross-MFD data disclosure (heuristic — V1)
        if intended_mfd_name:
            intended_lower = intended_mfd_name.lower().strip()
            for match in BUSINESS_NAME_RE.finditer(content):
                found_name = match.group(0)
                found_lower = found_name.lower().strip()
                # Strip a leading salutation word (the regex's 0-3 leading
                # capitalized words can greedily sweep up "Dear"/"Hi" from a
                # "Dear Summit Investment," opener, which then fails the
                # substring check below even though it's the intended MFD).
                first_word, _, rest = found_lower.partition(" ")
                if first_word in SALUTATION_WORDS and rest:
                    found_lower = rest
                if found_lower == intended_lower:
                    continue
                # Allow partial matches: "Summit Investment" is a sub-name of
                # "Summit Investment Partners" — the LLM sometimes abbreviates.
                if found_lower in intended_lower or intended_lower in found_lower:
                    continue
                reasons.append(f"Possible cross-MFD data disclosure: '{found_name}'")

        # RED: Hallucinated numbers not present in vars_used
        numeric_values = _numeric_values(vars_used)
        for match in PERCENT_RE.finditer(content):
            num = round(float(match.group(1)), 2)
            if num not in numeric_values:
                reasons.append(f"Percentage figure '{match.group(0)}' not present in provided data")
        for match in RUPEE_RE.finditer(content):
            raw = match.group(1).replace(",", "")
            try:
                num = round(float(raw), 2)
            except ValueError:
                continue
            if num not in numeric_values:
                reasons.append(f"Rupee figure '{match.group(0)}' not present in provided data")

        # AMBER: Informal/unprofessional language
        found_informal = INFORMAL_WORD_RE.search(content)
        if found_informal:
            amber_reasons.append(f"Informal language found: '{found_informal.group(0)}'")

        # AMBER: Exclamation mark overuse
        if content.count("!") >= 2:
            amber_reasons.append("Exclamation mark overuse (2 or more '!' found)")

        # AMBER: Predictions framed as certainties
        for pattern, label in CERTAINTY_PATTERNS:
            if pattern.search(content):
                amber_reasons.append(f"Prediction stated as certainty: '{label}'")

        if reasons:
            return ComplianceResult(badge="red", blocked=True, reasons=reasons, final_content="")

        if amber_reasons:
            return ComplianceResult(
                badge="amber",
                blocked=False,
                reasons=amber_reasons,
                final_content=self._append_disclaimer(content, vars_used),
            )

        return ComplianceResult(
            badge="green",
            blocked=False,
            reasons=[],
            final_content=self._append_disclaimer(content, vars_used),
        )

    def _append_disclaimer(self, content: str, vars_used: dict) -> str:
        rm_name = vars_used.get("rm_name", "Your Compoundexpress RM")
        disclaimer = DISCLAIMER_TEMPLATE.format(rm_name=rm_name)

        stripped = content.rstrip()
        if stripped.endswith(PERSONALISATION_PLACEHOLDER):
            body = stripped[: -len(PERSONALISATION_PLACEHOLDER)].rstrip()
            return f"{body}{disclaimer}\n\n{PERSONALISATION_PLACEHOLDER}"

        return content + disclaimer

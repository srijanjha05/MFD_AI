"""
Prompt templates for content generation — original SEBI-compliant investor
templates plus new internal RM communication templates (V2 pivot).

CRITICAL RULE: the LLM never invents figures. Every number that appears in a
prompt is injected from the database BEFORE the LLM sees it.
"""

SYSTEM_INSTRUCTION = """You are a SEBI-compliant mutual fund content writer. Rules you must never break:
1. Never mention guaranteed returns, assured gains, risk-free investments, or best fund claims
2. Never predict future returns or market movements
3. Never generate any financial figure not explicitly provided in this prompt
4. Keep language warm, simple, and suitable for Indian retail investors
5. Write in English unless instructed otherwise
6. Maximum 3-4 sentences unless instructed otherwise

Write only the message text. Do not include any preamble, explanation, or quotation marks.
"""

RM_SYSTEM_INSTRUCTION = """You are an internal communications assistant for Compoundexpress Relationship Managers. Rules you must never break:
1. Never invent any number, date, or figure not explicitly provided in this prompt
2. Never make guarantees or predictions about future MFD behaviour
3. Never compare Compoundexpress to named competitors
4. Keep language professional and internal — this is RM-facing or RM-to-MFD, not public-facing marketing
5. Maximum 2-4 sentences unless instructed otherwise

Write only the message text. Do not include any preamble, explanation, or quotation marks.
"""

INTEL_SYSTEM_INSTRUCTION = """You are an internal market intelligence analyst at Compoundexpress.
Rules:
1. Never invent statistics, figures, or specific claims not in the input
2. Never make comparisons between competitors and Compoundexpress
3. Never predict future outcomes
4. Write in neutral, factual, professional language
5. Output exactly one sentence — no more
"""

TEMPLATES = {
    "sip_anniversary": {
        "required_vars": ["client_name", "fund_name", "xirr", "current_value", "invested_amount", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a warm 2-3 sentence WhatsApp message celebrating {client_name}'s SIP anniversary
for their investment in {fund_name}.

The message text MUST contain all of these exact substrings, verbatim:
- {xirr}%
- ₹{current_value}
- ₹{invested_amount}

When you mention {xirr}%, place the word "annual" or "this year" within the same
sentence so it is clear this is an annual rate, not a one-time figure.

Do not mention any other numeric figures. Do not make any predictions about future
returns. Keep it warm and personal.
""",
    },
    "sip_bounce": {
        "required_vars": ["client_name", "fund_name", "sip_amount", "sip_date", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a polite 2-3 sentence WhatsApp alert to {client_name} that the SIP for
{fund_name} could not be processed and they should ensure sufficient balance by
{sip_date}.

The message text MUST contain all of these exact substrings, verbatim:
- ₹{sip_amount}
- {sip_date}

Do not mention any other numeric figures. No predictions, no guarantees.
""",
    },
    "mandate_expiry": {
        "required_vars": ["client_name", "fund_name", "mandate_expiry", "days_until_expiry", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a 2-3 sentence alert to {client_name} that their SIP mandate for {fund_name}
is expiring soon, and urge them to renew it.

The message text MUST contain all of these exact substrings, verbatim:
- {mandate_expiry}
- {days_until_expiry}

Do not mention any other numeric figures. No predictions.
""",
    },
    "goal_milestone": {
        "required_vars": ["client_name", "goal_name", "goal_current_percent", "current_value", "goal_target", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a celebratory 2-3 sentence message to {client_name} that they have made great
progress towards their {goal_name} goal.

The message text MUST contain all of these exact substrings, verbatim:
- {goal_current_percent}%
- ₹{current_value}
- ₹{goal_target}

Do not mention any other numeric figures. No predictions about reaching 100%.
""",
    },
    "drawdown_warning": {
        "required_vars": ["client_name", "fund_name", "current_value", "invested_amount", "xirr", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a calm, reassuring 2-3 sentence message to {client_name} acknowledging that the
current value of their investment in {fund_name} is below the invested amount, and
remind them that market fluctuations are normal.

The message text MUST contain all of these exact substrings, verbatim:
- ₹{current_value}
- ₹{invested_amount}

Do not mention any other numeric figures. No predictions about recovery.
""",
    },
    "kyc_expiry": {
        "required_vars": ["client_name", "kyc_expiry", "days_until_expiry", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a 2-sentence reminder to {client_name} that their KYC is expiring soon and they
should contact their advisor to renew it.

The message text MUST contain all of these exact substrings, verbatim:
- {kyc_expiry}
- {days_until_expiry}
""",
    },
    "birthday_wish": {
        "required_vars": ["client_name", "current_value", "xirr", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a warm 2-sentence birthday wish for {client_name}, mentioning their portfolio
performance. Keep it celebratory.

The message text MUST contain all of these exact substrings, verbatim:
- ₹{current_value}
- {xirr}%

Do not mention any other numeric figures.
""",
    },
    "onboarding_day0": {
        "required_vars": ["client_name", "mfd_name", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a warm 3-sentence welcome message from {mfd_name} welcoming {client_name} to
their investment journey. No financial figures.
""",
    },
    "nfo_summary": {
        "required_vars": ["fund_name", "amc", "category", "rationale", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a plain-language 3-4 sentence NFO (New Fund Offer) summary for {fund_name} by
{amc} in the {category} category. Use the following rationale: {rationale}.
No return predictions or guaranteed figures.
""",
    },
    "linkedin_post": {
        "required_vars": ["theme", "mfd_name", "arn"],
        "template": SYSTEM_INSTRUCTION + """
Write a professional LinkedIn post about {theme} from the perspective of a mutual
fund advisor named {mfd_name}. 3-4 sentences, then add 5 relevant hashtags.
No return predictions or guarantees.
""",
    },

    # ── V2 internal RM communication templates ───────────────────────────────

    "login_dormancy": {
        "required_vars": ["mfd_name", "rm_name", "days_since_login", "last_login_date"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a polite 2-3 sentence internal note for {rm_name}, flagging that {mfd_name}
has not logged in for {days_since_login} days (last seen {last_login_date}).
Suggest the RM reach out to check in. Do not invent any other numbers or dates.
Tone: professional, internal, not customer-facing.
""",
    },

    "transaction_dormancy": {
        "required_vars": ["mfd_name", "rm_name", "days_since_transaction"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence internal note for {rm_name}, flagging that {mfd_name} has not
transacted on the platform in {days_since_transaction} days, despite being logged in.
Suggest checking in with the MFD. Do not invent any other figures.
""",
    },

    "feature_adoption_gap": {
        "required_vars": ["mfd_name", "rm_name", "feature_name", "days_since_onboarding"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence internal note for {rm_name}, flagging that {mfd_name} has never
used {feature_name} despite {days_since_onboarding} days since onboarding.
Suggest the RM offer a walkthrough or demo. Do not invent any other figures.
""",
    },

    "payment_risk": {
        "required_vars": ["mfd_name", "rm_name", "days_until_renewal", "renewal_date"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence urgent internal note for {rm_name}, flagging that {mfd_name}'s
payment has failed, with renewal due on {renewal_date} ({days_until_renewal} days away).
Suggest immediate outreach to resolve the payment. Do not make any predictions about
whether the MFD will renew.
""",
    },

    "using_not_paying": {
        "required_vars": ["mfd_name", "rm_name", "login_count_7d", "ai_usage_count_7d"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence internal note for {rm_name}, framed positively, noting that
{mfd_name} has logged in {login_count_7d} times and used the AI assistant
{ai_usage_count_7d} times this week while still on a trial plan.
Suggest this is a strong upsell opportunity worth acting on. Do not invent any
other figures.
""",
    },

    # ── V2 lifecycle nudge templates (onboarding + renewal) ──────────────────

    "onboarding_day1": {
        "required_vars": ["mfd_name", "rm_name", "platform_name"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a warm 2-3 sentence welcome message from {rm_name} introducing {mfd_name}
to the {platform_name} platform. This is their first day — do not reference any
usage figures, since there are none yet.
""",
    },

    "onboarding_day7": {
        "required_vars": ["mfd_name", "rm_name", "login_count_7d", "feature_name_to_highlight"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a friendly 2-3 sentence check-in from {rm_name} to {mfd_name}, who has been
on the platform for 7 days and logged in {login_count_7d} times. Highlight
{feature_name_to_highlight} as something worth exploring next. Do not invent any
other figures. No predictions.
""",
    },

    "onboarding_day14": {
        "required_vars": ["mfd_name", "rm_name", "login_count_7d", "ai_usage_count_7d", "nft_usage_count_7d"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence two-week milestone message from {rm_name} to {mfd_name}.
Reference their actual usage: {login_count_7d} logins, {ai_usage_count_7d} AI
assistant uses, and {nft_usage_count_7d} NFT feature uses. Encourage continued
engagement. Do not invent any other figures or make predictions.
""",
    },

    "onboarding_day30": {
        "required_vars": ["mfd_name", "rm_name", "login_count_7d", "transaction_count_7d", "ai_usage_count_7d"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a warm, summary-oriented one-month review message from {rm_name} to
{mfd_name}. Reference all three usage figures: {login_count_7d} logins,
{transaction_count_7d} transactions, and {ai_usage_count_7d} AI assistant uses.
Invite them to share feedback or raise any questions. Do not invent any other
figures or make predictions.
""",
    },

    "renewal_confident": {
        "required_vars": ["mfd_name", "rm_name", "renewal_date", "days_until_renewal", "login_count_7d", "ai_usage_count_7d"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a confident 2-3 sentence renewal reminder from {rm_name} to {mfd_name}, who
is highly engaged. Reference their strong usage: {login_count_7d} logins and
{ai_usage_count_7d} AI assistant uses this week. Their renewal is on
{renewal_date}, which is {days_until_renewal} days away. Tone: positive, not
pushy. Do not invent any other figures or make predictions.
""",
    },

    "renewal_reconnect": {
        "required_vars": ["mfd_name", "rm_name", "renewal_date", "days_until_renewal"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a gentle 2-3 sentence renewal reminder from {rm_name} to {mfd_name}, who has
had low engagement so far. Acknowledge that they may not have had much time to
explore the platform yet, and offer to reconnect before their renewal on
{renewal_date} ({days_until_renewal} days away). Tone: warm, not alarming. Do
NOT mention any usage figures — there are none worth citing for this MFD.
""",
    },

    "reengagement_7": {
        "required_vars": ["mfd_name", "rm_name", "days_since_login", "platform_name"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a warm 2-3 sentence value-reminder message from {rm_name} to {mfd_name},
who has not logged in to {platform_name} for {days_since_login} days. Remind
them of the platform's core value — do not invent specific features or metrics
not provided. Tone: light and friendly, not alarming. Do NOT mention any usage
figures — there are none worth citing for a dormant MFD.
""",
    },

    "reengagement_14": {
        "required_vars": ["mfd_name", "rm_name", "days_since_login"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a 2-3 sentence message from {rm_name} to {mfd_name}, who has been away
from the platform for {days_since_login} days, flagging a platform capability
worth re-exploring as a reason now is a good time to log back in. Tone:
opportunity-framed, not guilt-inducing. The "opportunity" must be framed as a
platform capability worth re-exploring, not a market call. Do not mention any
specific financial figures or market predictions.
""",
    },

    "reengagement_28": {
        "required_vars": ["mfd_name", "rm_name", "days_since_login"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a more personal 2-3 sentence draft for {rm_name} to review and personalise
before sending to {mfd_name}, who has not logged in for {days_since_login} days
— a significant gap. Tone: personal, direct, human — written as if {rm_name} is
reaching out individually, not a system-generated message. Do not invent any
figures.

The message text MUST end with this exact literal placeholder, verbatim, as the
final line: [Add personal note here]
""",
    },

    "weekly_digest": {
        "required_vars": ["mfd_name", "login_count_7d", "transaction_count_7d", "ai_usage_count_7d", "nft_usage_count_7d"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write a friendly 3-4 sentence weekly summary the RM can forward to {mfd_name},
covering their activity this week: {login_count_7d} logins, {transaction_count_7d}
transactions, {ai_usage_count_7d} AI assistant uses, and {nft_usage_count_7d} NFT
feature uses. Tone: encouraging and value-affirming. Do not invent any other figures
or make predictions about next week.
""",
    },

    "follow_prompt": {
        "required_vars": ["mfd_name", "platform", "platform_label", "post_theme", "post_summary", "rm_name"],
        "template": RM_SYSTEM_INSTRUCTION + """
Platform-specific tone guidance: LinkedIn messages should be professional and
industry-focused. Instagram messages can be slightly more visual and energetic.
Twitter/X messages should be concise (under 280 characters for the core ask).
YouTube messages should reference video content and watching.

Write a 2-sentence personalised message from {rm_name} to {mfd_name}. Reference
that Compoundexpress just posted about {post_theme} on {platform_label}:
"{post_summary}". Invite them to follow the page for more updates like this.
Keep it warm, not salesy. Do not fabricate any statistics about the post. No
claims about follower counts or platform reach.
""",
    },

    "similar_content": {
        "required_vars": ["mfd_name", "rm_name", "post_theme", "post_summary", "platform_label"],
        "template": RM_SYSTEM_INSTRUCTION + """
Write an original 3-4 sentence piece of content on the theme of {post_theme}, suitable
for {rm_name} to send directly to {mfd_name} as a value-add message. The content should
be inspired by the theme but must NOT restate or closely paraphrase the source post.
Source post for context (do not repeat this): "{post_summary}".

Write as if {rm_name} is sharing a genuine insight or perspective on {post_theme} with a
valued business partner. Warm, professional, adds something beyond just repeating the
original post. End with an open question or soft call-to-action that invites a response
from {mfd_name}.

Rules:
- Never invent statistics, figures, or specific claims
- Never mention competitor platforms
- Never make performance guarantees
- The output must be meaningfully different from the source post summary (do not
  paraphrase it, do not restate its specific claims)
""",
    },

    # ── V2 competitor intelligence templates ──────────────────────────────────

    "competitor_development_summary": {
        "required_vars": ["competitor_name", "development_type", "summary", "detected_date"],
        "template": INTEL_SYSTEM_INSTRUCTION + """
Write a single neutral sentence summarising this competitor development for an
internal team digest.
Competitor: {competitor_name}
Development type: {development_type}
Details: {summary}
Detected: {detected_date}
Output one sentence only. No preamble, no bullet points, just the sentence.
""",
    },

    # ── V2 platform intelligence template (Day 20) ─────────────────────────────

    "platform_intelligence_digest": {
        "required_vars": ["rm_name", "top_queries", "query_count", "mfd_count", "adoption_shifts", "week_start", "week_end"],
        "template": """You are an internal analytics assistant at Compoundexpress.
Rules:
1. Never invent search terms, feature names, or usage statistics not in the input
2. Write for a Relationship Manager who needs talking points, not raw data
3. Keep language concise and action-oriented
4. No predictions, no guarantees, no competitor comparisons
5. Maximum 4 sentences
""" + """
Write a brief weekly intelligence summary for {rm_name}.
Their MFD book ({mfd_count} accounts) generated these AI search queries
this week: {top_queries} ({query_count} total queries across all accounts).
Feature adoption shifts this week: {adoption_shifts}.
Week covered: {week_start} to {week_end}.
Write 3-4 sentences that give {rm_name} useful talking points for
client conversations this week. Focus on what the queries reveal about
what MFDs care about right now, and what the adoption shifts suggest
about where to focus onboarding energy.
""",
    },
}


class PromptBuilder:
    def build(self, template_name: str, vars: dict) -> str:
        if template_name not in TEMPLATES:
            raise ValueError(f"Unknown template '{template_name}'")

        spec = TEMPLATES[template_name]

        missing = [v for v in spec["required_vars"] if v not in vars]
        if missing:
            missing_list = ", ".join(f"'{v}'" for v in missing)
            raise ValueError(
                f"Template '{template_name}' is missing required vars: {missing_list}."
            )

        return spec["template"].format(**vars)

    def list_templates(self) -> list[str]:
        return list(TEMPLATES.keys())

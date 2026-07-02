The Four Approaches to Sentiment Analysis

Approach 1 — Free Public APIs (Recommended)
What it is: Using official, documented APIs that platforms provide for programmatic access. No scraping, no ToS violations, no fragility.
Sources available:
Google News RSS

No authentication required at all. You send a GET request to a URL and get back structured XML with article titles, snippets, source names, and publication dates. Works for any search query — "Compoundexpress", "WealthDesk", "MFD platform India". Free forever, no rate limits worth worrying about. This is the single easiest starting point and should be the first thing you implement regardless of which other approaches you choose.
Reddit API

Reddit built and maintains a proper API specifically for developers. You register a free app, get OAuth credentials, and then query any subreddit or run a site-wide search. For CE, the relevant communities are r/IndiaInvestments, r/mutualfunds, and r/personalfinanceindia — where actual MFDs and retail investors discuss platforms openly and honestly. This is arguably the highest-quality sentiment signal available for free because Reddit users are candid in a way that news articles aren't. Setup takes about 20 minutes.
NewsAPI

A dedicated news aggregation API. Free tier gives 100 requests per day, which is more than enough for daily brand monitoring across a handful of keywords. Returns structured JSON with article title, description, source name, URL, and publication date. Covers major Indian financial publications including Economic Times, Mint, Business Standard, Moneycontrol.
Serper

A Google Search API — you send a search query and get back Google's results as clean JSON, without scraping Google yourself. 2,500 free searches per month. The value here is intent-based queries: "Compoundexpress" reviews, "Compoundexpress" complaints, "Compoundexpress" alternatives. These surface a different signal than news monitoring — they show you what people are actively looking for when they Google CE.
YouTube Data API v3

Part of Google Cloud's free tier. 10,000 units per day, search costs 100 units, so 100 free searches per day. Useful for finding finance YouTubers who review or mention the platform. Indian personal finance YouTube is large and influential.
Pros: legitimate, stable, free, reliable, no legal risk, doesn't break when websites update their HTML.
Cons: LinkedIn, Twitter/X, and Instagram are not available through free APIs. Reddit and YouTube require a one-time registration of a developer app (~20-30 minutes each).
Implementation complexity: Low. Each source is 1-2 hours to integrate. Total implementation: 2-3 days for all sources plus the Gemini classification layer.
Cost: Zero.

Approach 2 — Third-Party Sentiment/Social Listening SaaS Tools
What it is: Paid tools that have already solved the data collection problem and give you pre-processed sentiment data through their own APIs. You pay for the service rather than building the infrastructure.
Options in this category:
Brandwatch — enterprise-grade social listening. Covers Twitter/X, Instagram, Facebook, Reddit, news, blogs, forums. Genuinely comprehensive. Cost: starts at $1,000+/month. Not viable for this project.
Mention.com — more affordable. Monitors news, blogs, forums, some social media. Free trial exists, paid plans from ~$41/month. Has an API you can integrate into your backend.
Talkwalker — enterprise, expensive, but very comprehensive for Indian markets.
Brand24 — designed for exactly this use case (brand monitoring for smaller companies). ~$79/month for the basic plan. Has a clean REST API. Covers Twitter/X, Instagram, Facebook, Reddit, news, blogs, podcasts. This is the most realistic paid option if budget is available.
Awario — ~$29/month. Covers news, Reddit, Twitter/X, web mentions. API available on higher tiers.
Keyhole — specialises in social media analytics. Covers Instagram, Twitter/X, Facebook, LinkedIn. ~$79/month.
Pros: covers all platforms including LinkedIn and Twitter/X which free APIs can't reach. Pre-processed data. No infrastructure to build. Saves 2-3 days of development time.
Cons: all of them cost money monthly. Most have free trials of 7-14 days — useful for a demo but not for ongoing use without budget. API quality varies. You're dependent on a third party's data collection.
Implementation complexity: Low to Medium. Most provide REST APIs with good documentation. Integration into your existing backend is 1 day of work once you have credentials.
Cost: $29-$79/month minimum for anything useful.

Approach 3 — Web Scraping
What it is: Writing code that mimics a browser, loads web pages, and extracts text from the HTML. No API, no official access — you're reading the page the way a human would, but automatically.
Technical approaches within scraping:
Basic HTTP scraping (BeautifulSoup + requests)

Sends a plain HTTP GET request, parses the returned HTML. Works on simple, static pages. Won't work on any major social platform since they all require JavaScript execution and often serve different HTML to bots vs browsers. Works for some news sites and basic blog pages.
Headless browser scraping (Playwright or Selenium)

Runs a real browser (Chrome or Firefox) in the background, fully executes JavaScript, waits for dynamic content to load, then extracts data. Can access pages that basic HTTP scraping can't. Tools like Playwright are free and open source. This can technically access LinkedIn, Instagram, and Twitter/X pages if you're logged in as a real user.
Rotating proxy + headless browser

Combines Playwright with a pool of IP addresses to avoid rate limiting and bot detection. Proxy services cost money (cheapest viable option is ~$10-20/month). Without proxies, scraping is usually blocked within a day or two.
Pros: can theoretically reach any public web page including LinkedIn and Instagram. No API rate limits imposed by the platform (until you get blocked).
Cons — and these are serious:
Legally grey to outright prohibited. Every major platform's Terms of Service explicitly forbids automated scraping. LinkedIn won a court case (hiQ v. LinkedIn) that ultimately limited third-party scraping rights. You're not going to get sued as a student intern, but it's worth being honest with your manager about the ToS implications.
Technically fragile. Platforms actively detect and block scrapers using browser fingerprinting, CAPTCHA challenges, rate limiting, and bot-detection ML models. Major platforms (LinkedIn, Instagram, Twitter/X) will block naive scrapers within hours. Getting around this reliably requires constant maintenance and either residential proxies or sophisticated evasion techniques.
Maintenance burden is high. When LinkedIn changes their HTML structure (which happens regularly), your scraper silently breaks and starts returning empty data. You don't always know it broke until someone notices the data stopped updating.
High chance of account bans. If you scrape while logged into a real CE LinkedIn account, LinkedIn may ban that account.
Implementation complexity: Medium to High. A basic scraper for news sites is easy. A reliable scraper for LinkedIn or Instagram that survives for more than a week without breaking is genuinely difficult and requires ongoing maintenance.
Cost: Free for basic scraping. $10-50/month for proxy services if you need to scale or avoid blocks. Time cost is high due to maintenance.
Honest recommendation: Use scraping only as a last resort for sources that have no API and where the data is genuinely irreplaceable. For most sources relevant to CE, there are better alternatives.

Approach 4 — Hybrid Approach (What Most Production Systems Actually Do)
What it is: Combining free APIs for the sources that support them, one paid SaaS tool for the platforms that don't, and manual input for anything that falls through the gaps. This is the pragmatic real-world architecture.
How it works in practice:
Automated via free APIs: Google News RSS, Reddit, NewsAPI, Serper, YouTube. These cover news publications, Reddit communities, YouTube, and Google search results. No cost, reliable, maintainable.
Automated via one paid tool (optional): Brand24 or Mention.com for Twitter/X and Instagram coverage. $29-79/month. Decision depends on whether your manager considers those platforms important enough to justify the cost for a B2B fintech company in India whose primary audience (MFDs) is more likely on LinkedIn and Reddit than Instagram.
Manual input for LinkedIn: an RM or admin manually pastes notable LinkedIn posts or comments into the system via the company_posts endpoint you already built. LinkedIn is genuinely important for a B2B company, but given the API restrictions, manual curation of the highest-signal LinkedIn content is more reliable than any automated approach.
Alert-based escalation: rather than trying to capture everything, set up keyword alerts on Google Alerts (free, sends email when CE is mentioned in news) so a human is aware of significant mentions and can manually add them.
Pros: covers everything that matters, doesn't rely on scraping, cost is either zero or one small monthly tool subscription.
Cons: requires someone to manually monitor LinkedIn and paste notable content. Not fully automated.
Implementation complexity: Low for the free API layer. Medium for integrating a paid tool if chosen.
Cost: Zero to $29-79/month depending on whether a paid tool is included.

The Sentiment Classification Layer
This is separate from the data collection question above and applies regardless of which approach you choose. Once you have raw text from any source, you need to classify its sentiment.
Option A — Gemini Flash 2.0 (already in your stack, free)

You're already using Gemini for content generation. The same model handles zero-shot sentiment classification well with a structured prompt asking it to return JSON with sentiment, aspect, intensity, and key phrase. No new service needed, no new cost, integrates directly into your existing pipeline. This is the obvious choice given your stack.
Option B — Dedicated sentiment APIs

AWS Comprehend, Google Natural Language API, Azure Text Analytics — all have free tiers but add external dependencies and cost at scale. Not necessary when Gemini is already doing the heavy lifting for you.
Option C — Open source models (VADER, TextBlob, transformers)

VADER is a rule-based sentiment analyser specifically tuned for social media text. It runs locally, zero cost, zero API calls. Very fast. Less accurate than Gemini for nuanced text but good for high-volume classification where you want to avoid API rate limits. Could be used as a first-pass filter — VADER scores everything quickly, Gemini only gets called for the high-signal pieces.

Comparison Table for Your Presentation
ApproachLinkedInTwitter/XInstagramRedditNewsCostLegal RiskMaintenanceFree APIs only❌ Manual❌ No❌ Manual✅ Full✅ FullFreeNoneLowPaid SaaS tool✅ Full✅ Full✅ Full✅ Full✅ Full$29-79/moNoneVery LowWeb scraping⚠️ Fragile⚠️ Fragile⚠️ Fragile⚠️ Better via API⚠️ WorksFree-$50/moMedium-HighVery HighHybrid (recommended)✅ Manual✅ Paid tool✅ Paid tool✅ Free API✅ Free API$0-79/moNoneLow

What to Recommend to Your Manager
Present it as a phased approach:
Phase 1 — Free, build in 2-3 days: Google News RSS + Reddit + NewsAPI + Serper + YouTube + Gemini classification. Covers news, forums, and search results. Zero cost, fully automated, live within the current project timeline.
Phase 2 — Optional paid add-on: Evaluate Brand24 ($29/month) after Phase 1 is live to add Twitter/X and Instagram coverage. Try the free trial first to assess whether the volume and quality of mentions on those platforms justifies the cost for CE specifically.
Phase 3 — LinkedIn manual process: assign one person 15 minutes per week to paste notable LinkedIn mentions into the system. Honest, maintainable, avoids the API problem entirely.
The honest framing for your manager: web scraping is not recommended because it creates legal risk, breaks constantly, and requires disproportionate maintenance for data you can get more reliably through legitimate channels. The free API approach covers the highest-signal sources for a B2B fintech company. LinkedIn and Twitter/X are the gaps, and the solution is either a $29/month tool or a lightweight manual process — not scraping.
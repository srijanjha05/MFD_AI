// alert.trigger_metrics is the raw prompt-var dict that produced the AI
// content (days_since_login, login_count_7d, etc.) — see migration 018.
// mfd_name/rm_name are identity fields already shown elsewhere on the card,
// not metrics, so they're filtered out here.
const HIDDEN_KEYS = new Set(["mfd_name", "rm_name"]);

const LABEL_OVERRIDES = {
  days_since_login: "Days since login",
  last_login_date: "Last login",
  days_since_transaction: "Days since transaction",
  days_since_onboarding: "Days since onboarding",
  feature_name: "Missing feature",
  days_until_renewal: "Days until renewal",
  renewal_date: "Renewal date",
  is_payment_failed: "Payment failed",
  login_count_7d: "Logins (7d)",
  ai_usage_count_7d: "AI Assistant uses (7d)",
  nft_usage_count_7d: "NFT feature uses (7d)",
  transaction_count_7d: "Transactions (7d)",
  feature_name_to_highlight: "Feature to highlight",
};

function humanizeKey(key) {
  return LABEL_OVERRIDES[key] || key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export function formatTriggerMetrics(metrics) {
  if (!metrics || typeof metrics !== "object") return [];
  return Object.entries(metrics)
    .filter(([key, value]) => !HIDDEN_KEYS.has(key) && value !== null && value !== undefined && value !== "")
    .map(([key, value]) => ({ label: humanizeKey(key), value: String(value) }));
}

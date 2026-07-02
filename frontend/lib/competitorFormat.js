const UNIT_LABELS = {
  crore: "Cr",
  lakh: "L",
};

// mentioned_amount/mentioned_amount_unit are read straight from
// competitor_developments — never re-derived from the summary text.
export function formatMentionedAmount(amount, unit, currency = "INR") {
  if (amount === null || amount === undefined) return null;
  const symbol = currency === "INR" ? "₹" : currency;
  const unitLabel = UNIT_LABELS[unit] || "";
  return `${symbol}${amount}${unitLabel ? " " + unitLabel : ""}`;
}

export function formatPriceRange(priceMin, priceMax, period) {
  if (priceMin === null && priceMax === null) return null;
  const periodLabel = period ? `/${period}` : "";
  if (priceMin != null && priceMax != null && priceMin !== priceMax) {
    return `₹${priceMin.toLocaleString("en-IN")}-${priceMax.toLocaleString("en-IN")}${periodLabel}`;
  }
  const single = priceMin ?? priceMax;
  return `₹${single.toLocaleString("en-IN")}${periodLabel}`;
}

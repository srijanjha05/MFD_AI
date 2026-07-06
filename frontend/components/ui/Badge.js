export default function Badge({ variant = "neutral", size = "sm", children }) {
  const variants = {
    // Sentiment
    positive: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
    negative: "bg-red-500/20 text-red-400 border border-red-500/30",
    neutral: "bg-slate-500/20 text-slate-400 border border-slate-500/30",
    mixed: "bg-purple-500/20 text-purple-400 border border-purple-500/30",
    // Alert types
    payment_risk: "bg-red-500/20 text-red-400 border border-red-500/30",
    login_dormant_28: "bg-red-500/20 text-red-400 border border-red-500/30",
    login_dormant_14: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    login_dormant_7: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    using_not_paying: "bg-blue-500/20 text-blue-400 border border-blue-500/30",
    follow_prompt: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    similar_content: "bg-blue-500/20 text-blue-400 border border-blue-500/30",
    onboarding: "bg-teal-500/20 text-teal-400 border border-teal-500/30",
    renewal: "bg-purple-500/20 text-purple-400 border border-purple-500/30",
    reengagement: "bg-orange-500/20 text-orange-400 border border-orange-500/30",
    // Relevance
    high: "bg-red-500/20 text-red-400 border border-red-500/30",
    medium: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    low: "bg-slate-500/20 text-slate-400 border border-slate-500/30",
    // Development types
    funding: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
    partnership: "bg-blue-500/20 text-blue-400 border border-blue-500/30",
    leadership_change: "bg-purple-500/20 text-purple-400 border border-purple-500/30",
    pricing_change: "bg-orange-500/20 text-orange-400 border border-orange-500/30",
    feature_launch: "bg-sky-500/20 text-sky-400 border border-sky-500/30",
    other: "bg-slate-500/20 text-slate-400 border border-slate-500/30",
    // Status
    dispatched: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
    pending: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    rejected: "bg-red-500/20 text-red-400 border border-red-500/30",
    warning: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
    // CE teal accent
    teal: "bg-ce-teal/20 text-ce-teal border border-ce-teal/30",
  };

  const sizes = {
    xs: "px-2 py-0.5 text-[10px] font-semibold",
    sm: "px-2.5 py-1 text-xs font-semibold",
    md: "px-3 py-1 text-sm font-medium",
  };

  const cls = variants[variant] || variants.neutral;
  const sz = sizes[size] || sizes.sm;

  return (
    <span className={`inline-flex items-center rounded-full ${cls} ${sz} uppercase tracking-wide`}>
      {children}
    </span>
  );
}

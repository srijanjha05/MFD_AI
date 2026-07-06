export default function StatCard({ title, value, subtitle, trend, trendDirection, icon: Icon }) {
  const trendColor =
    trendDirection === "up" ? "text-emerald-400" : trendDirection === "down" ? "text-red-400" : "text-ce-muted";
  const trendArrow = trendDirection === "up" ? "↑" : trendDirection === "down" ? "↓" : "→";

  return (
    <div className="bg-ce-card border border-ce-border rounded-xl p-6 shadow-card hover:shadow-card-hover hover:border-ce-teal/30 transition-all duration-200">
      <div className="flex items-start justify-between mb-4">
        <p className="text-ce-muted text-sm font-medium">{title}</p>
        {Icon && (
          <div className="p-2 bg-ce-teal/10 rounded-lg">
            <Icon size={18} className="text-ce-teal" />
          </div>
        )}
      </div>
      <p className="text-3xl font-bold text-white mb-1">{value}</p>
      {subtitle && <p className="text-ce-subtle text-sm">{subtitle}</p>}
      {trend && <p className={`text-sm mt-1 ${trendColor}`}>{trendArrow} {trend}</p>}
    </div>
  );
}

export default function SentimentBar({ positive = 0, negative = 0, neutral = 0, mixed = 0, showLabels = true, height = "h-2" }) {
  const total = positive + negative + neutral + mixed;
  if (total === 0) return <div className={`${height} bg-ce-elevated rounded-full w-full`} />;

  const pct = (v) => `${Math.round((v / total) * 100)}%`;

  return (
    <div>
      <div className={`flex ${height} rounded-full overflow-hidden w-full gap-px`}>
        {positive > 0 && <div style={{ width: pct(positive) }} className="bg-emerald-500 transition-all duration-700" />}
        {neutral > 0 && <div style={{ width: pct(neutral) }} className="bg-slate-500 transition-all duration-700" />}
        {mixed > 0 && <div style={{ width: pct(mixed) }} className="bg-purple-500 transition-all duration-700" />}
        {negative > 0 && <div style={{ width: pct(negative) }} className="bg-red-500 transition-all duration-700" />}
      </div>
      {showLabels && (
        <div className="flex gap-3 mt-2 flex-wrap">
          {positive > 0 && <span className="text-emerald-400 text-xs">{pct(positive)} positive</span>}
          {negative > 0 && <span className="text-red-400 text-xs">{pct(negative)} negative</span>}
          {neutral > 0 && <span className="text-slate-400 text-xs">{pct(neutral)} neutral</span>}
          {mixed > 0 && <span className="text-purple-400 text-xs">{pct(mixed)} mixed</span>}
        </div>
      )}
    </div>
  );
}

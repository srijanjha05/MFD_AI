export default function Card({ children, className = "", hover = true, glow = false }) {
  return (
    <div
      className={`
      bg-ce-card border border-ce-border rounded-xl shadow-card
      ${hover ? "hover:shadow-card-hover hover:border-ce-teal/20 transition-all duration-200" : ""}
      ${glow ? "shadow-teal-glow border-ce-teal/30" : ""}
      ${className}
    `}
    >
      {children}
    </div>
  );
}

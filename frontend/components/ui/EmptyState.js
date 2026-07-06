export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {Icon && (
        <div className="p-4 bg-ce-elevated rounded-full mb-4">
          <Icon size={28} className="text-ce-subtle" />
        </div>
      )}
      <h3 className="text-white font-semibold text-base mb-2">{title}</h3>
      {description && <p className="text-ce-muted text-sm mb-6 max-w-sm">{description}</p>}
      {action}
    </div>
  );
}

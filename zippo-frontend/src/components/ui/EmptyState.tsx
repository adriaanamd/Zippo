type EmptyStateProps = {
  title: string;
  copy: string;
  action: string;
  onAction: () => void;
};

export function EmptyState({ title, copy, action, onAction }: EmptyStateProps) {
  return (
    <div className="empty-state">
      <div className="empty-mark">Z</div>
      <h1>{title}</h1>
      <p>{copy}</p>
      <button className="button" onClick={onAction}>
        {action}
      </button>
    </div>
  );
}

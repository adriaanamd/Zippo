import { buttonClass } from "@/lib/styles/primitives";

type EmptyStateProps = {
  title: string;
  copy: string;
  action: string;
  onAction: () => void;
};

export function EmptyState({ title, copy, action, onAction }: EmptyStateProps) {
  return (
    <div className="mx-auto my-[100px] max-w-[500px] p-10 text-center">
      <div className="mx-auto mb-5 grid h-[70px] w-[70px] place-items-center rounded-[20px] bg-rose text-[30px] font-black text-burgundy">
        Z
      </div>
      <h1 className="mb-2 font-serif text-[42px] font-normal">{title}</h1>
      <p className="mb-4 text-muted">{copy}</p>
      <button className={buttonClass()} onClick={onAction}>
        {action}
      </button>
    </div>
  );
}

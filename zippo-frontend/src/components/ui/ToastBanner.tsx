import { CheckIcon } from "@/components/icons/CheckIcon";

export function ToastBanner({ message }: { message: string }) {
  if (!message) return null;
  return (
    <div className="toast" role="status">
      <CheckIcon />
      {message}
    </div>
  );
}

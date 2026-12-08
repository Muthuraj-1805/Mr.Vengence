import { OwnerWorkspace } from "@/components/shared/owner-workspace";

export default function SessionsPage() {
  return (
    <>
      <h1 className="mb-6 text-3xl font-bold">Session management</h1>
      <OwnerWorkspace view="sessions" />
    </>
  );
}

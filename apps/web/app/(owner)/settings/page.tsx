import { OwnerWorkspace } from "@/components/shared/owner-workspace";

export default function Page() {
  return (
    <>
      <h1 className="mb-6 text-3xl font-bold">Application settings</h1>
      <OwnerWorkspace view="settings" />
    </>
  );
}

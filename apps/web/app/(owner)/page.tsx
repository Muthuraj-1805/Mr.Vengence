import { Dashboard } from "@/components/shared/dashboard";
import { OwnerWorkspace } from "@/components/shared/owner-workspace";

export default function Home() {
  return (
    <>
      <Dashboard />
      <OwnerWorkspace view="overview" />
    </>
  );
}

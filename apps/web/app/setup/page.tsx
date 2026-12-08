import { redirect } from "next/navigation";
import { AuthForm } from "@/components/shared/auth-form";
import { setupRequired } from "@/lib/owner-api";

export default async function SetupPage() {
  if (!(await setupRequired())) redirect("/login");
  return (
    <main className="px-4 py-12">
      <AuthForm setup />
    </main>
  );
}

import { redirect } from "next/navigation";
import { AuthForm } from "@/components/shared/auth-form";
import { ownerSession, setupRequired } from "@/lib/owner-api";

export default async function LoginPage() {
  if (await setupRequired()) redirect("/setup");
  if (await ownerSession()) redirect("/");
  return (
    <main className="px-4 py-12">
      <AuthForm />
    </main>
  );
}

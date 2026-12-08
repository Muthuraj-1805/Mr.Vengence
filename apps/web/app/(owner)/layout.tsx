import Link from "next/link";
import { redirect } from "next/navigation";
import { ownerSession, setupRequired } from "@/lib/owner-api";
import { OwnerWorkspace } from "@/components/shared/owner-workspace";

const navigation = [
  {
    label: "Command",
    links: [
      ["Dashboard", "/"],
      ["Activity", "/activity"],
    ],
    planned: [],
  },
  {
    label: "Identity",
    links: [["Owner profile", "/identity"]],
    planned: ["Digital identity", "Character"],
  },
  {
    label: "Intelligence",
    links: [],
    planned: ["Chat", "Memory", "Knowledge", "Agents"],
  },
  {
    label: "Discipline",
    links: [],
    planned: [
      "Discipline Centre",
      "Commitments",
      "Goals",
      "Failure History",
      "Daily Judgment",
    ],
  },
  {
    label: "System",
    links: [
      ["Security", "/security"],
      ["Active sessions", "/security/sessions"],
      ["Settings", "/settings"],
    ],
    planned: ["Integrations"],
  },
];

export default async function ProtectedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const identity = await ownerSession();
  if (!identity) redirect((await setupRequired()) ? "/setup" : "/login");
  return (
    <div className="mx-auto grid max-w-[1520px] md:grid-cols-[235px_minmax(0,1fr)]">
      <aside className="border-b border-red-950 bg-zinc-950 p-5 md:min-h-screen md:border-r">
        <Link
          href="/"
          className="block text-xl font-black tracking-[0.25em] text-rose-300"
        >
          ALTER
        </Link>
        <p className="mb-5 text-xs tracking-widest text-zinc-400">
          THE RUTHLESS SELF
        </p>
        <nav
          aria-label="Primary"
          className="grid grid-cols-2 gap-4 md:grid-cols-1"
        >
          {navigation.map((section) => (
            <section key={section.label}>
              <h2 className="mb-1 text-xs font-semibold uppercase tracking-widest text-rose-300">
                {section.label}
              </h2>
              {section.links.map(([label, href]) => (
                <Link
                  key={href}
                  className="block rounded px-2 py-1 text-sm hover:bg-zinc-800 focus-visible:bg-zinc-800"
                  href={href}
                >
                  {label}
                </Link>
              ))}
              {section.planned.map((label) => (
                <p key={label} className="px-2 py-0.5 text-xs text-zinc-400">
                  {label} · Planned
                </p>
              ))}
            </section>
          ))}
        </nav>
        <div className="mt-5">
          <OwnerWorkspace view="logout" />
        </div>
      </aside>
      <main className="min-w-0 p-5 md:p-9">{children}</main>
    </div>
  );
}

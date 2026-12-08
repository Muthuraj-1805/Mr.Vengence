import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ALTER | The Ruthless Self",
  description: "ALTER owner workspace",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-background text-foreground">
        {children}
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "NEXORA STUDIO",
  description: "Studio de design numérique intelligent — de l'idée au produit fonctionnel.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>
        <header className="border-b border-nexora-border">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
            <Link href="/" className="flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-nexora-primary font-bold text-white">
                N
              </span>
              <span className="font-semibold tracking-wide">NEXORA STUDIO</span>
            </Link>
            <nav className="flex items-center gap-6 text-sm text-nexora-muted">
              <Link href="/" className="hover:text-nexora-text">
                Workspace
              </Link>
              <Link href="/configuration" className="hover:text-nexora-text">
                Configuration
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
        <footer className="border-t border-nexora-border py-6 text-center text-xs text-nexora-muted">
          NEXORA AI DESIGN STUDIO — mode semi-autonome, validations humaines obligatoires
        </footer>
      </body>
    </html>
  );
}

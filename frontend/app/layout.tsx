import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Radar do 9",
    template: "%s · Radar do 9",
  },
  description:
    "Scouting explicável de centroavantes com dados, cobertura e incerteza visíveis.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <a className="skip-link" href="#conteudo">
          Pular para o conteúdo
        </a>
        <header className="site-header">
          <div className="shell header-inner">
            <Link className="brand" href="/" aria-label="Radar do 9 — início">
              <span className="brand-mark" aria-hidden="true">9</span>
              <span>
                <strong>Radar do 9</strong>
                <small>evidência para scouting</small>
              </span>
            </Link>
            <nav aria-label="Navegação principal">
              <Link href="/">Ranking</Link>
              <Link href="/compare">Comparar</Link>
            </nav>
          </div>
        </header>
        <main id="conteudo" className="shell main-content">
          {children}
        </main>
        <footer className="site-footer">
          <div className="shell">
            <p>
              Ferramenta de apoio à análise humana. Pontuações indicam hipóteses,
              não certezas de contratação.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}


import "./style.css";
import { Activity, Bookmark, Menu } from "lucide-react";
import { route } from "./data";
export default function Layout({ children }: { children: React.ReactNode }) {
  const links = [
    "Jobs",
    "Results",
    "Admit cards",
    "Answer keys",
    "Calendar",
  ].map((s) => (
    <a key={s} href={route(s)}>
      {s}
    </a>
  ));
  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
      </head>
      <body>
        <header>
          <div className="wrap bar">
            <a className="brand" href="/">
              <i>
                <Activity size={25} />
              </i>
              Sarkari<span>Pulse</span>
              <sup>AI</sup>
            </a>
            <nav>{links}</nav>
            <a className="btn saved" href="/saved">
              <Bookmark size={16} />
              Saved
            </a>
            <details className="mobile">
              <summary aria-label="Navigation">
                <Menu />
              </summary>
              {links}
            </details>
          </div>
        </header>
        {children}
        <footer>
          <div className="wrap bar">
            <b>SarkariPulse AI</b> Independent exam guide · Check official
            notices before applying.
            <div className="links">
              {[
                "About",
                "Privacy",
                "Terms",
                "Disclaimer",
                "Contact",
                "Admin",
              ].map((t) => (
                <a key={t} href={route(t)}>
                  {t}
                </a>
              ))}
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}

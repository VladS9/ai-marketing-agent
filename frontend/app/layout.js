import "./globals.css";
export const metadata = { title: "AI Marketing Agent", description: "Dashboard" };
export default function RootLayout({ children }) {
  return (
    <html lang="ro" className="dark">
      <body className="antialiased" style={{ background: "#0a0a0f", color: "#f1f1f9" }}>
        {children}
      </body>
    </html>
  );
}

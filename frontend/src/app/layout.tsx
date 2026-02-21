import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SyllabusGuard",
  description: "Hallucination-resistant academic AI system",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

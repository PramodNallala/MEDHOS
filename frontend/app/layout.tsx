import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "MEDHOS | AI-Native Operating Layer",
  description: "AI-Native Operating Layer for Educational Institutions. People | Process | AI | Campuses — A Brighter Tomorrow.",
  applicationName: "MEDHOS",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

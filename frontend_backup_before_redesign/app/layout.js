import "./globals.css";

export const metadata = {
  title: "MFD AI Marketing Manager",
  description: "AI Marketing Manager for Mutual Fund Distributors",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

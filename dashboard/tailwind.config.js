/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        atlas: {
          // Neutral, near-black surface ramp. Deliberately low chroma.
          ink: "#0a0a0b",
          panel: "#101012",
          raised: "#16161a",
          line: "#232327",
          "line-strong": "#2f2f35",
          // Text ramp.
          fg: "#ececef",
          muted: "#9a9aa3",
          faint: "#6c6c76",
          // A single cool accent carries interaction; everything else is neutral.
          accent: "#7c93b8",
          "accent-soft": "#2a3444",
          // Semantic, desaturated so they read as status rather than decoration.
          ok: "#6fa287",
          warn: "#b89a63",
          stop: "#b08080",
          info: "#7c93b8",
          mock: "#8d82ad",
        },
      },
      fontFamily: {
        sans: [
          "Inter var",
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      fontSize: {
        "2xs": ["0.6875rem", { lineHeight: "1rem" }],
      },
      letterSpacing: {
        label: "0.14em",
      },
      borderRadius: {
        card: "0.625rem",
      },
      boxShadow: {
        card: "0 1px 2px rgba(0, 0, 0, 0.4)",
        pop: "0 8px 24px -8px rgba(0, 0, 0, 0.7)",
      },
    },
  },
  plugins: [],
};

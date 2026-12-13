import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Serene, trustworthy palette: warm ivory ground, deep indigo ink, muted gold.
        ivory: {
          50: "#fdfcf7",
          100: "#faf6ec",
          200: "#f3ecd9",
          300: "#e9dcbf",
        },
        indigo: {
          night: "#1e1b4b",
          deep: "#2a2560",
          ink: "#312e81",
        },
        gold: {
          DEFAULT: "#b08d3f",
          soft: "#c9a86a",
          pale: "#e7d8ae",
        },
        saffron: "#c25e2a",
      },
      fontFamily: {
        serif: ["Georgia", "Cambria", "Times New Roman", "Noto Serif Devanagari", "Noto Serif Telugu", "Noto Serif Tamil", "Noto Serif Kannada", "Noto Serif Malayalam", "Noto Serif Bengali", "Noto Serif Gujarati", "serif"],
        sans: ["ui-sans-serif", "system-ui", "Segoe UI", "Helvetica", "Arial", "Noto Sans Devanagari", "Noto Sans Telugu", "Noto Sans Tamil", "Noto Sans Kannada", "Noto Sans Malayalam", "Noto Sans Bengali", "Noto Sans Gujarati", "Nirmala UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(30,27,75,0.04), 0 8px 24px rgba(30,27,75,0.06)",
      },
    },
  },
  plugins: [],
};

export default config;

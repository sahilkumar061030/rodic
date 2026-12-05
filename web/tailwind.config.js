/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: "#0a1020",
          soft: "#1a2338",
          muted: "#5a6478",
        },
        paper: "#f4f6fb",
        surface: "#ffffff",
        brand: {
          50: "#eef3ff",
          100: "#dce7ff",
          200: "#bccfff",
          300: "#93b0ff",
          400: "#6287fb",
          500: "#3f62f2",
          600: "#2a45dd",
          700: "#2236b3",
          800: "#1f318d",
          900: "#1d2d6f",
        },
        accent: {
          400: "#9d7bff",
          500: "#7c5cff",
          600: "#6a3ff0",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(10, 16, 32, 0.05), 0 12px 32px -20px rgba(10, 16, 32, 0.35)",
        lift: "0 2px 4px rgba(10, 16, 32, 0.05), 0 24px 48px -24px rgba(10, 16, 32, 0.4)",
        glow: "0 0 0 1px rgba(63, 98, 242, 0.18), 0 12px 32px -12px rgba(63, 98, 242, 0.45)",
      },
      borderRadius: {
        xl2: "1.125rem",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(6px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-400px 0" },
          "100%": { backgroundPosition: "400px 0" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.28s ease-out both",
        shimmer: "shimmer 1.4s linear infinite",
      },
    },
  },
  plugins: [],
};

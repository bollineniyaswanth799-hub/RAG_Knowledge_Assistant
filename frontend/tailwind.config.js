/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0B1730",
          900: "#102447",
        },
        brand: {
          50: "#EFF6FF",
          100: "#DBEAFE",
          500: "#1F69C8",
          600: "#1858A8",
        },
        canvas: "#F7F9FC",
        ink: "#17243A",
        muted: "#59677D",
        line: "#E5EAF2",
      },
      boxShadow: {
        soft: "0 8px 26px rgba(16, 36, 71, 0.07)",
        panel: "0 18px 50px rgba(11, 23, 48, 0.12)",
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          '"Segoe UI"',
          "sans-serif",
        ],
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up 240ms ease-out both",
      },
    },
  },
  plugins: [],
};

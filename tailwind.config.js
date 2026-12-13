/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        navy: {
          700: "#1F2937",
          800: "#182234",
          900: "#111827",
          950: "#0B1120",
        },
        brand: {
          50: "#eef2ff",
          100: "#e0e7ff",
          200: "#c7d2fe",
          300: "#a5b4fc",
          400: "#818cf8",
          500: "#6366F1",
          600: "#5457e5",
          700: "#4649c3",
          800: "#3a3e9e",
          900: "#333882",
        },
        accent: {
          blue: "#0EA5E9",
          violet: "#8B5CF6",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 16px rgba(99, 102, 241, 0.08)",
        "card-hover":
          "0 4px 8px rgba(15, 23, 42, 0.06), 0 12px 32px rgba(99, 102, 241, 0.18)",
        glow: "0 0 0 3px rgba(99, 102, 241, 0.15)",
      },
      animation: {
        "fade-in": "fadeIn 0.3s ease-out",
        "slide-up": "slideUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) both",
        "slide-in-right": "slideInRight 0.35s cubic-bezier(0.16, 1, 0.3, 1)",
        "pulse-glow": "pulseGlow 2s ease-in-out infinite",
        "pulse-red": "pulseRed 2s ease-in-out infinite",
        float: "float 5s ease-in-out infinite",
        "float-slow": "float 7s ease-in-out infinite",
        "spin-slow": "spin 8s linear infinite",
        shimmer: "shimmer 2.5s linear infinite",
        "logo-glow": "logoGlow 3s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        slideInRight: {
          "0%": { opacity: "0", transform: "translateX(48px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        pulseGlow: {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(59, 130, 246, 0.4)" },
          "50%": { boxShadow: "0 0 0 6px rgba(59, 130, 246, 0)" },
        },
        pulseRed: {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(239, 68, 68, 0.35)" },
          "50%": { boxShadow: "0 0 0 7px rgba(239, 68, 68, 0)" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-8px)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        logoGlow: {
          "0%, 100%": {
            boxShadow: "0 0 18px rgba(99, 102, 241, 0.5), 0 0 36px rgba(139, 92, 246, 0.2)",
          },
          "50%": {
            boxShadow: "0 0 28px rgba(99, 102, 241, 0.8), 0 0 56px rgba(139, 92, 246, 0.4)",
          },
        },
      },
    },
  },
  plugins: [],
};

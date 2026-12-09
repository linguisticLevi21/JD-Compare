import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#001522",
          900: "#072133",
          800: "#0D2F45",
        },
        lime: {
          DEFAULT: "#7ED956",
          soft: "#ECFCCB",
          ink: "#14532D",
        },
        orange: {
          DEFAULT: "#FF7D01",
          soft: "#FFF1E6",
          ink: "#9A3412",
        },
        periwinkle: {
          DEFAULT: "#A0BBFE",
          soft: "#EEF2FF",
          ink: "#1E3A8A",
        },
        cream: {
          DEFAULT: "#FFEBD0",
        },
        teal: {
          DEFAULT: "#18606E",
          soft: "#E6F4F5",
        },
        danger: {
          DEFAULT: "#FF5754",
          soft: "#FEE2E2",
          ink: "#991B1B",
        },
        dot: {
          red: "#FF5754",
          yellow: "#FCDF5D",
          green: "#7ED956",
        },
        divider: "#A7A9A8",
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
        sans: ['"Inter"', "system-ui", "-apple-system", "sans-serif"],
      },
      borderRadius: {
        windowTop: "40px",
        windowTopMobile: "20px",
      },
    },
  },
  plugins: [],
};

export default config;

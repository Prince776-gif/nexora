import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        nexora: {
          bg: "#0a0a0f",
          surface: "#131319",
          border: "#23232e",
          primary: "#7c5cff",
          accent: "#00e5a0",
          text: "#ececf1",
          muted: "#8b8b9a",
        },
      },
    },
  },
  plugins: [],
};

export default config;

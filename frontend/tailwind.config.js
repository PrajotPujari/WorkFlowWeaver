export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#141A2E",
        paper: "#EEF1F7",
        line: "#D9DEEA",
        brand: { DEFAULT: "#3347E0", soft: "#E4E8FD" },
        notion: "#2B2F3A",
        drive: "#0F9D6B",
        teams: "#6264A7",
        ok: "#0F8A5F",
        warn: "#A8660B",
        bad: "#C23B3B",
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', "system-ui", "sans-serif"],
        body: ['"Instrument Sans"', "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
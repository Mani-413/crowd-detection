/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        emergency: {
          dark: '#0a0a0b',
          card: '#161618',
          red: '#ff4d4d',
          yellow: '#ffcc00',
          green: '#00cc66',
          blue: '#3399ff',
        }
      },
    },
  },
  plugins: [],
}

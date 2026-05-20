/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,jsx}',
    './components/**/*.{js,jsx}',
    './lib/**/*.{js,jsx}'
  ],
  theme: {
    extend: {
      colors: {
        ink: '#0f2537',
        surface: '#f6fbff',
        line: '#d7e9f3',
        mint: '#0fae8a',
        coral: '#e05243',
        saffron: '#0891b2',
        cobalt: '#1d6fea'
      },
      boxShadow: {
        soft: '0 18px 45px rgba(15, 37, 55, 0.08)'
      }
    }
  },
  plugins: [require('@tailwindcss/forms')]
}

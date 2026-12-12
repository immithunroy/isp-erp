/** @type {import('tailwindcss').Config} */
// Quantum Broadband brand: deep red #7A1218 -> brighter red, green accents.
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#fdf3f4', 100: '#fbe5e7', 200: '#f6cacf', 300: '#ee9ea6', 400: '#e1626f',
          500: '#d13443', 600: '#b81f2d', 700: '#9a1823', 800: '#7a1218', 900: '#5c0d12', 950: '#36070a',
        },
        brand: { DEFAULT: '#7a1218', deep: '#5c0d12', bright: '#d0202f', green: '#1f9d55', greenDark: '#157a41' },
        success: {
          50: '#effbf3', 100: '#d8f5e2', 200: '#b3e9c7', 300: '#80d7a3', 400: '#47bd78', 500: '#22a35a',
          600: '#1a8649', 700: '#176a3d', 800: '#165434', 900: '#13452c', 950: '#072716',
        },
        warning: {
          50: '#fffbeb', 100: '#fef3c7', 200: '#fde68a', 300: '#fcd34d', 400: '#fbbf24', 500: '#f59e0b',
          600: '#d97706', 700: '#b45309', 800: '#92400e', 900: '#78350f', 950: '#451a03',
        },
        danger: {
          50: '#fef2f2', 100: '#fee2e2', 200: '#fecaca', 300: '#fca5a5', 400: '#f87171', 500: '#ef4444',
          600: '#dc2626', 700: '#b91c1c', 800: '#991b1b', 900: '#7f1d1d', 950: '#450a0a',
        },
      },
      fontFamily: {
        brand: ['"Russo One"', 'system-ui', 'sans-serif'],
        sans: ['"Source Sans Pro"', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        serif: ['"Source Serif Pro"', 'Georgia', 'serif'],
        // Numbers use the text face with tabular figures (cleaner than a code font for money columns).
        mono: ['"Source Sans Pro"', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        emboss: '6px 6px 14px rgba(122,18,24,0.10), -6px -6px 14px rgba(255,255,255,0.85), inset 0 1px 0 rgba(255,255,255,0.7)',
        'emboss-sm': '3px 3px 8px rgba(122,18,24,0.10), -3px -3px 8px rgba(255,255,255,0.9), inset 0 1px 0 rgba(255,255,255,0.7)',
        inset: 'inset 2px 2px 5px rgba(60,10,14,0.12), inset -2px -2px 5px rgba(255,255,255,0.9)',
        glow: '0 8px 24px -6px rgba(184,31,45,0.45)',
        'glow-green': '0 8px 24px -6px rgba(31,157,85,0.45)',
      },
      backgroundImage: {
        'brand-gradient': 'linear-gradient(135deg, #5c0d12 0%, #7a1218 40%, #c11d2c 100%)',
        'brand-sheen': 'linear-gradient(180deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0) 55%)',
      },
    },
  },
  plugins: [],
}

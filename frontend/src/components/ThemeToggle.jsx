import React, { useState } from 'react'
import { Moon, Sun } from 'lucide-react'

export default function ThemeToggle() {
  const root = document.documentElement
  const [light, setLight] = useState(root.dataset.theme === 'light')
  const label = light ? 'Switch to dark theme' : 'Switch to light theme'

  function toggle() {
    const theme = light ? 'dark' : 'light'
    root.dataset.theme = theme
    setLight(!light)
    try {
      localStorage.setItem('review-theme', theme)
    } catch {
      // The current page still works when storage is blocked.
    }
  }

  return (
    <button className="btn theme-toggle" onClick={toggle} aria-label={label} title={label}>
      {light ? <Moon /> : <Sun />}
    </button>
  )
}

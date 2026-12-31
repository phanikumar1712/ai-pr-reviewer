import ThemeToggle from './ThemeToggle'
import React from 'react'
import { ArrowUpRight } from 'lucide-react'
import LoginButton from './LoginButton'
import { useAuth } from '../context/AuthContext'

export const projectUrl = 'https://github.com/phanikumar1712/ai-pr-reviewer'

export function Brand() {
  return (
    <span className="brand">
      <img src="/mark.svg" alt="" width="34" height="34" />
      AI PR Reviewer
    </span>
  )
}

export default function Header() {
  const { user } = useAuth()
  return (
    <header className="site-header">
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <div className="container bar">
        <a href="#main">
          <Brand />
        </a>
        <nav aria-label="Main">
          <a href="#connect-repos">Repositories</a>
          {user ? <a href="#history">History</a> : <a href="#features">Features</a>}
          <a href={projectUrl + '/blob/main/docs/reviews.md'} target="_blank" rel="noreferrer">
            Docs <ArrowUpRight />
          </a>
        </nav>
        <div className="row">
          <ThemeToggle />
          <LoginButton />
        </div>
      </div>
    </header>
  )
}

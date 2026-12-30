import React from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  Blocks,
  CodeXml,
  Gauge,
  GitPullRequest,
  ShieldCheck,
  TestTubeDiagonal,
} from 'lucide-react'
import ExampleReview from './ExampleReview'
import { GitHubIcon } from './LoginButton'
import { projectUrl } from './Header'

const features = [
  [ShieldCheck, 'Security', 'Find missing access checks and exposed credentials.'],
  [CodeXml, 'Code quality', 'Catch edge cases and simplify hard-to-read logic.'],
  [Gauge, 'Performance', 'Spot repeated queries and expensive loops.'],
  [TestTubeDiagonal, 'Testing', 'Identify untested paths and boundary cases.'],
  [Blocks, 'Architecture', 'Review dependencies and module boundaries.'],
]

export function Hero({ onReview }) {
  return (
    <section className="hero container">
      <div>
        <p className="eyebrow">
          <GitPullRequest /> AI code review for GitHub
        </p>
        <h1>
          Review code.
          <br />
          Merge with
          <br />
          <em>confidence.</em>
        </h1>
        <p className="hero-text">
          Get five specialist reviews on one pull request. Inspect the findings, preview fixes, and choose
          what to post to GitHub.
        </p>
        <div className="row">
          <button className="btn primary" onClick={onReview}>
            Quick Review <ArrowRight />
          </button>
          <a className="btn secondary" href="#connect-repos">
            <GitHubIcon /> Connect Repository
          </a>
        </div>
      </div>
      <ExampleReview />
    </section>
  )
}

export function Landing({ login }) {
  return (
    <>
      <section id="features" className="features container" aria-label="Review specialists">
        {features.map(([Icon, label, description]) => (
          <article key={label}>
            <Icon />
            <h2>{label}</h2>
            <p>{description}</p>
          </article>
        ))}
      </section>
      <section className="container connect-strip" id="connect-repos">
        <div>
          <h2>Connect your GitHub account</h2>
          <p>Browse pull requests, set repository rules and keep your review history.</p>
        </div>
        <button className="btn primary" onClick={login}>
          <GitHubIcon /> Sign in with GitHub
        </button>
      </section>
    </>
  )
}

export function Footer() {
  return (
    <footer className="container bar footer">
      <span>© {new Date().getFullYear()} AI PR Reviewer</span>
      <a href={projectUrl + '/issues'} target="_blank" rel="noreferrer">
        Report an issue <ArrowUpRight />
      </a>
    </footer>
  )
}

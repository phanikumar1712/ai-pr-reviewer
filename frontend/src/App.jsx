import { Hero, Landing, Footer } from './components/Landing'
import ReviewHistory from './components/ReviewHistory'
import React, { useEffect, useState } from 'react'
import Header from './components/Header'
import ReviewForm from './components/ReviewForm'
import RepoConnect from './components/RepoConnect'
import RepoList from './components/RepoList'
import ReviewDashboard from './components/ReviewDashboard'
import { useAuth } from './context/AuthContext'

export default function App() {
  const { user, loading, error, login } = useAuth()
  const [repoRefreshKey, setRepoRefreshKey] = useState(0)
  const [historyFilters, setHistoryFilters] = useState({ page: 1 })
  const [activeReview, setActiveReview] = useState(null)
  const refreshRepos = () => setRepoRefreshKey((k) => k + 1)

  const [authFailed, setAuthFailed] = useState(false)
  const [reviewInput, setReviewInput] = useState(null)

  function handleReviewStart(repo, number) {
    setReviewInput(repo + ' #' + number)
  }

  useEffect(() => {
    // Surface OAuth failures from the callback redirect (?auth_error=1)
    const params = new URLSearchParams(window.location.search)
    if (params.get('auth_error')) {
      setAuthFailed(true)
      params.delete('auth_error')
      const url = new URL(window.location.href)
      url.search = params.toString()
      window.history.replaceState({}, '', url)
    }
  }, [])

  // If a review report is active, render the full-screen dashboard workspace
  if (activeReview) {
    return (
      <ReviewDashboard
        repo={activeReview.repo}
        prNumber={activeReview.prNumber}
        publish={activeReview.publish}
        incremental={activeReview.incremental}
        reviewData={activeReview.data}
        onReset={() => setActiveReview(null)}
      />
    )
  }

  return (
    <div className="app-root">
      <Header />
      {(error || authFailed) && (
        <div role="alert" className="container error-banner">
          {error || 'GitHub sign-in failed. Please try again.'}
        </div>
      )}
      {reviewInput !== null && (
        <ReviewForm
          signedIn={Boolean(user)}
          initialValue={reviewInput}
          onCancel={() => setReviewInput(null)}
          onStart={(target) => {
            setReviewInput(null)
            setActiveReview(target)
          }}
        />
      )}
      <main id="main">
        {loading ? (
          <p className="container" role="status">
            Checking session…
          </p>
        ) : user ? (
          <div className="container workspace">
            <div className="bar">
              <h1>Repositories</h1>
              <button className="btn primary" onClick={() => setReviewInput('')}>
                Quick Review
              </button>
            </div>
            <section id="connect-repos" className="panel">
              <h2>Connect a repository</h2>
              <RepoConnect refreshKey={repoRefreshKey} onConnected={refreshRepos} />
            </section>
            <section>
              <h2>Connected repositories</h2>
              <RepoList
                onDisconnected={refreshRepos}
                refreshKey={repoRefreshKey}
                onReviewStart={handleReviewStart}
              />
            </section>
            <ReviewHistory filters={historyFilters} onChange={setHistoryFilters} onOpen={setActiveReview} />
          </div>
        ) : (
          <>
            <Hero onReview={() => setReviewInput('')} />
            <Landing login={login} />
          </>
        )}
      </main>
      <Footer />
    </div>
  )
}

import React from 'react'

export default function ReviewRisk({ report }) {
  const { risk, custom_rules: customRules, model_overrides: models = {} } = report
  if (!risk) return null
  const overrides = Object.entries(models)
  return (
    <section className="risk-card panel" data-level={risk.level} aria-label="Risk assessment">
      <h2>
        Review risk <span>{risk.level}</span>
      </h2>
      <ul>
        {risk.reasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
      <small>Based on reported findings and review coverage. Check the code before merging.</small>
      {(customRules || overrides.length > 0) && (
        <details>
          <summary>Review configuration</summary>
          {customRules && <p>Custom repository rules applied</p>}
          {overrides.map(([agent, model]) => (
            <p key={agent}>
              {agent} · {model}
            </p>
          ))}
        </details>
      )}
    </section>
  )
}

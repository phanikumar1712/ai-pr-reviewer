import React from 'react'

export default function AgentModels({ config, models, disabled, onChange }) {
  const [defaultModel, ...choices] = config.available_models
  if (!choices.length) {
    return (
      <small>All agents use {defaultModel}. Add REVIEW_MODELS on the server to enable more options.</small>
    )
  }

  function choose(agent, value) {
    const next = { ...models }
    if (value && value !== defaultModel) next[agent] = value
    else delete next[agent]
    onChange(next)
  }

  return (
    <fieldset className="model-choices" disabled={disabled}>
      <legend>Agent models</legend>
      {config.agents.map((agent) => (
        <label key={agent}>
          {agent[0].toUpperCase() + agent.slice(1)}
          <select
            value={choices.includes(models[agent]) ? models[agent] : ''}
            onChange={(event) => choose(agent, event.target.value)}
          >
            <option value="">Default · {defaultModel}</option>
            {choices.map((model) => (
              <option key={model}>{model}</option>
            ))}
          </select>
        </label>
      ))}
    </fieldset>
  )
}

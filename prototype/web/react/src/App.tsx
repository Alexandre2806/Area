import { Fragment, useState } from 'react'
import { filters, isActive, services, stateLabels, workflows } from './data'

export default function App() {
  const [filter, setFilter] = useState(filters[0])

  return (
    <main>
      <h1>Mes workflows</h1>
      <p className="muted">
        {workflows.length} workflows · {workflows.filter(isActive).length} actifs
      </p>

      {/* aria-pressed : le lecteur d'écran annonce quel filtre est choisi. */}
      <div className="filters" role="group" aria-label="Filtrer les workflows">
        {filters.map((f) => (
          <button key={f.label} aria-pressed={f === filter} onClick={() => setFilter(f)}>
            {f.label}
          </button>
        ))}
      </div>

      <ul className="cards">
        {workflows.filter(filter.keep).map((w) => (
          <li key={w.title} className={`card ${w.state}`}>
            {/* L'état n'est pas donné que par la couleur : la pastille a un nom. */}
            <span className="dot" role="img" aria-label={stateLabels[w.state]} />
            <div className="body">
              <h2>{w.title}</h2>
              <p className="chain">
                {w.services.map((s, i) => (
                  <Fragment key={i}>
                    {i > 0 && <span aria-hidden="true">→</span>}
                    <span className={`badge ${s}`} role="img" aria-label={services[s].name} title={services[s].name}>
                      {services[s].short}
                    </span>
                  </Fragment>
                ))}
              </p>
            </div>
            <p className="run">
              {w.lastRun}
              <span className="result">{w.result}</span>
            </p>
          </li>
        ))}
      </ul>
    </main>
  )
}

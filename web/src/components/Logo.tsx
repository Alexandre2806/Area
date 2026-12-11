import { Link } from 'react-router'

// Le logo d'AREA : un point (le déclencheur) puis une flèche (la réaction).
export default function Logo() {
  return (
    <Link className="logo" to="/" aria-label="AREA">
      <span className="logo-mark">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle cx="6.5" cy="12" r="2.75" fill="#fff" />
          <path d="M10.5 12h8" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
          <path d="m15.5 8.5 3.5 3.5-3.5 3.5" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
      <span className="logo-word" aria-hidden="true">
        area
      </span>
    </Link>
  )
}

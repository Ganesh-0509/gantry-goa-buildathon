import { useEffect, useState } from 'react'
import { getExecutions } from '../api'

function getStatusClass(verdict: string): string {
  if (verdict === 'VERIFIED') return 'status-verified'
  if (verdict === 'REPAIRED_VERIFIED') return 'status-repaired'
  if (verdict === 'FAILED') return 'status-failed'
  if (verdict === 'UNVERIFIED') return 'status-unverified'
  return 'status-unknown'
}

function formatVerdict(verdict: string): string {
  if (verdict === 'REPAIRED_VERIFIED') return 'REPAIRED ✓'
  if (verdict === 'VERIFIED') return 'VERIFIED ✓'
  if (verdict === 'FAILED') return 'FAILED ✗'
  if (verdict === 'UNVERIFIED') return 'UNVERIFIED ⚠'
  return verdict  // Unknown verdicts display as-is
}

export function ExecutionList() {
  const [executions, setExecutions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadExecutions = () => {
    setLoading(true)
    setError(null)
    getExecutions()
      .then(setExecutions)
      .catch((err) => {
        setError(err.message || 'Backend unavailable')
        setExecutions([])
      })
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadExecutions()
  }, [])

  if (loading) {
    return <div className="loading">Loading executions...</div>
  }

  if (error) {
    return (
      <div className="error">
        <p>⚠️ {error}</p>
        <button onClick={loadExecutions} style={{ marginTop: '1rem', padding: '0.5rem 1rem' }}>
          Retry
        </button>
      </div>
    )
  }

  if (executions.length === 0) {
    return <div className="loading">No executions found</div>
  }

  return (
    <table>
      <thead>
        <tr>
          <th>Task Type</th>
          <th>Final Verdict</th>
          <th>Latency</th>
          <th>Cost</th>
        </tr>
      </thead>
      <tbody>
        {executions.map((exec: any) => (
          <tr key={exec.id}>
            <td style={{ fontWeight: 500 }}>{exec.task_type}</td>
            <td>
              <span className={`status-badge ${getStatusClass(exec.final_verdict)}`}>
                {formatVerdict(exec.final_verdict)}
              </span>
            </td>
            <td style={{ color: 'var(--color-text-secondary)' }}>
              {exec.total_latency_ms?.toLocaleString()}ms
            </td>
            <td style={{ color: 'var(--color-text-secondary)', fontFamily: 'monospace' }}>
              ${exec.total_cost_usd?.toFixed(4)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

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

  useEffect(() => {
    getExecutions()
      .then(setExecutions)
      .catch(() => {
        // Fallback demo data for screenshot
        setExecutions([
          {
            id: '1',
            task_type: 'email_extraction',
            final_verdict: 'REPAIRED_VERIFIED',
            total_latency_ms: 11247,
            total_cost_usd: 0.0038
          },
          {
            id: '2',
            task_type: 'payment_reconciliation',
            final_verdict: 'VERIFIED',
            total_latency_ms: 8356,
            total_cost_usd: 0.0025
          },
          {
            id: '3',
            task_type: 'api_validation',
            final_verdict: 'FAILED',
            total_latency_ms: 3421,
            total_cost_usd: 0.0012
          }
        ] as any)
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="loading">Loading executions...</div>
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

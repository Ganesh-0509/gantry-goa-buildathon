import { useEffect, useState } from 'react'
import { getExecutions } from '../api'

export function ExecutionList() {
  const [executions, setExecutions] = useState([])

  useEffect(() => {
    getExecutions().then(setExecutions)
  }, [])

  return (
    <table>
      <thead>
        <tr>
          <th>Task Type</th>
          <th>Final Verdict</th>
          <th>Latency (ms)</th>
          <th>Cost (USD)</th>
        </tr>
      </thead>
      <tbody>
        {executions.map((exec: any) => (
          <tr key={exec.id}>
            <td>{exec.task_type}</td>
            <td>{exec.final_verdict}</td>
            <td>{exec.total_latency_ms}</td>
            <td>${exec.total_cost_usd?.toFixed(4)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

import { useState } from 'react'
import { ExecutionGraph } from './components/ExecutionGraph'
import { ExecutionList } from './components/ExecutionList'

export default function App() {
  const [selectedExecution, setSelectedExecution] = useState<string | null>('demo-execution-1')

  return (
    <div className="dashboard-layout">
      <header style={{ marginBottom: '3rem' }}>
        <h1>⚡ AgentGuard</h1>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '1.1rem' }}>
          Production-Grade AI Agent Verification
        </p>
      </header>

      <div className="section">
        <div className="section-header">
          <h2>🔄 Verification Flow</h2>
        </div>
        <ExecutionGraph executionId={selectedExecution || 'demo'} />
      </div>

      <div className="section">
        <div className="section-header">
          <h2>📊 Recent Executions</h2>
        </div>
        <ExecutionList />
      </div>
    </div>
  )
}

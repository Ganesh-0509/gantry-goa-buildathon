import { useState } from 'react'
import { ExecutionGraph } from './components/ExecutionGraph'
import { ExecutionList } from './components/ExecutionList'

export default function App() {
  const [selectedExecution, setSelectedExecution] = useState<string | null>(null)

  return (
    <div style={{ padding: '20px' }}>
      <h1>AgentGuard Dashboard</h1>

      {selectedExecution && (
        <div>
          <h2>Execution Flow</h2>
          <ExecutionGraph executionId={selectedExecution} />
        </div>
      )}

      <div>
        <h2>Recent Executions</h2>
        <ExecutionList />
      </div>
    </div>
  )
}

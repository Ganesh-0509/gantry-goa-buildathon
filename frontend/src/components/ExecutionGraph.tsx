import { useEffect } from 'react'
import ReactFlow, { Node, Edge } from 'reactflow'
import 'reactflow/dist/style.css'

export function ExecutionGraph({ executionId }: { executionId: string }) {
  // Static graph for now - TODO: Update dynamically from WebSocket execution state
  const nodes: Node[] = [
    { id: '1', position: { x: 100, y: 0 }, data: { label: 'Worker Agent' } },
    { id: '2', position: { x: 100, y: 100 }, data: { label: 'Layer 1: Deterministic' } },
    { id: '3', position: { x: 100, y: 200 }, data: { label: 'Layer 2: Adversarial' } },
    { id: '4', position: { x: 300, y: 150 }, data: { label: 'Self-Repair' } },
    { id: '5', position: { x: 100, y: 300 }, data: { label: 'Verified ✓' }, type: 'output' },
  ]

  const edges: Edge[] = [
    { id: 'e1-2', source: '1', target: '2' },
    { id: 'e2-3', source: '2', target: '3' },
    { id: 'e3-5', source: '3', target: '5' },
  ]

  // WebSocket connection (placeholder for now)
  useEffect(() => {
    // TODO: Connect to WebSocket /ws/{executionId}
    // Update nodes/edges based on execution state
  }, [executionId])

  return (
    <div style={{ height: '400px', border: '1px solid #ddd' }}>
      <ReactFlow nodes={nodes} edges={edges} fitView />
    </div>
  )
}

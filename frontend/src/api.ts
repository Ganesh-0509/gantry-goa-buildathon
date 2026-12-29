import axios from 'axios'

const API_BASE = '/api'

export async function executeTask(taskInput: any) {
  const response = await axios.post(`${API_BASE}/execute`, taskInput)
  return response.data
}

export async function getExecutions() {
  const response = await axios.get(`${API_BASE}/executions`)
  return response.data
}

export async function getExecution(id: string) {
  const response = await axios.get(`${API_BASE}/executions/${id}`)
  return response.data
}

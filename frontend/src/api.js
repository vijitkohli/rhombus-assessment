// Small helper functions for calling the Django API. In dev, Vite proxies
// /api to localhost:8000.

async function handle(res) {
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`)
  }
  return data
}

// Read column names from a file without creating a job.
export async function peekColumns(file) {
  const form = new FormData()
  form.append('file', file)
  return handle(await fetch('/api/columns/', { method: 'POST', body: form }))
}

// Create a job. Returns { job_id }.
export async function createJob({ file, nlPrompt, targetColumns, replacement }) {
  const form = new FormData()
  form.append('uploaded_file', file)
  form.append('nl_prompt', nlPrompt)
  form.append('target_columns', targetColumns.join(','))
  form.append('replacement_value', replacement)
  return handle(await fetch('/api/jobs/', { method: 'POST', body: form }))
}

// List all jobs, newest first.
export async function listJobs() {
  return handle(await fetch('/api/jobs/'))
}

// Delete all jobs and their files.
export async function resetAll() {
  return handle(await fetch('/api/reset/', { method: 'POST' }))
}

// Get a single job's status and progress.
export async function getJob(jobId) {
  return handle(await fetch(`/api/jobs/${jobId}/`))
}

// Ask a running job to stop.
export async function cancelJob(jobId) {
  return handle(await fetch(`/api/jobs/${jobId}/cancel/`, { method: 'POST' }))
}

// Fetch one page of the processed result.
export async function getResult(jobId, page, pageSize = 50) {
  return handle(
    await fetch(`/api/jobs/${jobId}/result/?page=${page}&page_size=${pageSize}`),
  )
}

export const TERMINAL = ['SUCCESS', 'FAILED', 'CANCELLED']
export const isTerminal = (status) => TERMINAL.includes(status)

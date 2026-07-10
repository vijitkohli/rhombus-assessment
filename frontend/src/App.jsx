import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import UploadForm from './components/UploadForm'
import JobList from './components/JobList'
import JobStatus from './components/JobStatus'
import ResultTable from './components/ResultTable'
import { listJobs, cancelJob, resetAll, isTerminal } from './api'

export default function App() {
  const queryClient = useQueryClient()
  const [selectedId, setSelectedId] = useState(null)
  const [showForm, setShowForm] = useState(true)

  const { data: jobs = [] } = useQuery({
    queryKey: ['jobs'],
    queryFn: listJobs,
    // Keep polling while any job is still running; otherwise stop.
    refetchInterval: (query) => {
      const data = query.state.data
      if (data && data.some((j) => !isTerminal(j.status))) return 1000
      return false
    },
  })

  const cancel = useMutation({
    mutationFn: cancelJob,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['jobs'] }),
  })

  const reset = useMutation({
    mutationFn: resetAll,
    onSuccess: () => {
      setSelectedId(null)
      setShowForm(true)
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
    },
  })

  const selected = jobs.find((j) => j.id === selectedId)

  function handleJobCreated(jobId) {
    setSelectedId(jobId)
    setShowForm(false)
    queryClient.invalidateQueries({ queryKey: ['jobs'] })
  }

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <div className="max-w-5xl mx-auto px-4 py-10">
        <header className="mb-6">
          <h1 className="text-2xl font-semibold">NL-to-Regex Data Processor</h1>
          <p className="text-sm text-gray-500 mt-1">
            Upload a CSV/Excel file, describe a pattern in plain English, and
            replace matches at scale.
          </p>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-[280px_1fr] gap-6">
          {/* Left: history + new-job toggle */}
          <aside className="space-y-3">
            <button
              onClick={() => { setShowForm(true); setSelectedId(null) }}
              className="w-full bg-indigo-600 text-white rounded-lg py-2 text-sm font-medium hover:bg-indigo-700"
            >
              + New job
            </button>
            <JobList jobs={jobs} selectedId={selectedId} onSelect={(id) => { setSelectedId(id); setShowForm(false) }} />

            {jobs.length > 0 && (
              <button
                onClick={() => {
                  if (confirm('Delete all jobs and their files?')) reset.mutate()
                }}
                disabled={reset.isPending}
                className="w-full text-sm text-red-600 border border-red-200 rounded-lg py-2 hover:bg-red-50 disabled:opacity-40"
              >
                {reset.isPending ? 'Clearing…' : 'Reset all'}
              </button>
            )}
          </aside>

          {/* Right: form or selected job detail */}
          <main className="space-y-6">
            {showForm && <UploadForm onJobCreated={handleJobCreated} />}

            {!showForm && selected && (
              <>
                <JobStatus
                  job={selected}
                  onCancel={() => cancel.mutate(selected.id)}
                  cancelling={cancel.isPending}
                />
                {selected.status === 'SUCCESS' && <ResultTable jobId={selected.id} />}
              </>
            )}
          </main>
        </div>
      </div>
    </div>
  )
}

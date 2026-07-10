const DOT = {
  QUEUED: 'bg-gray-400',
  RUNNING: 'bg-blue-500',
  SUCCESS: 'bg-green-500',
  FAILED: 'bg-red-500',
  CANCELLED: 'bg-amber-500',
}

// Compact history list. Click a row to open that job's detail.
export default function JobList({ jobs, selectedId, onSelect }) {
  if (jobs.length === 0) {
    return <p className="text-sm text-gray-500">No jobs yet.</p>
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 divide-y divide-gray-100">
      {jobs.map((job) => (
        <button
          key={job.id}
          onClick={() => onSelect(job.id)}
          className={`w-full text-left px-4 py-3 flex items-center gap-3 hover:bg-gray-50 ${
            job.id === selectedId ? 'bg-indigo-50' : ''
          }`}
        >
          <span className={`w-2 h-2 rounded-full shrink-0 ${DOT[job.status] || 'bg-gray-400'}`} />
          <span className="text-sm text-gray-500 shrink-0">#{job.id}</span>
          <span className="text-sm text-gray-800 truncate flex-1">{job.nl_prompt}</span>
          <span className="text-xs text-gray-500 shrink-0">
            {job.status === 'RUNNING' ? `${job.progress}%` : job.status}
          </span>
        </button>
      ))}
    </div>
  )
}

const STATUS_STYLE = {
  QUEUED: 'bg-gray-100 text-gray-700',
  RUNNING: 'bg-blue-100 text-blue-700',
  SUCCESS: 'bg-green-100 text-green-700',
  FAILED: 'bg-red-100 text-red-700',
  CANCELLED: 'bg-amber-100 text-amber-700',
}

// Shows the details and progress of one job. The job data comes from App.
export default function JobStatus({ job, onCancel, cancelling }) {
  const running = job.status === 'QUEUED' || job.status === 'RUNNING'

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-sm text-gray-500">Job #{job.id}</span>
          <span
            className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
              STATUS_STYLE[job.status] || 'bg-gray-100 text-gray-700'
            }`}
          >
            {job.status}
          </span>
        </div>
        {running && (
          <button
            onClick={onCancel}
            disabled={cancelling || job.cancel_requested}
            className="text-sm px-3 py-1 rounded-lg border border-gray-300
              text-gray-700 hover:bg-gray-50 disabled:opacity-40"
          >
            {job.cancel_requested ? 'Cancelling…' : 'Cancel'}
          </button>
        )}
      </div>

      <p className="text-sm text-gray-600">
        “{job.nl_prompt}” → <span className="font-medium">{job.replacement_value}</span>
        <span className="text-gray-400"> on {job.target_columns}</span>
      </p>

      <div>
        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-indigo-600 transition-all duration-300"
            style={{ width: `${job.progress}%` }}
          />
        </div>
        <p className="text-xs text-gray-500 mt-1">{job.progress}%</p>
      </div>

      {job.status === 'FAILED' && (
        <p className="text-sm text-red-600">{job.error_message || 'Job failed.'}</p>
      )}
      {job.status === 'CANCELLED' && (
        <p className="text-sm text-amber-700">Job was cancelled.</p>
      )}
    </div>
  )
}

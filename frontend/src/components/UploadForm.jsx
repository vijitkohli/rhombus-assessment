import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { peekColumns, createJob } from '../api'

// Step 1 of the flow: pick a file -> read its columns -> choose target
// column(s), describe the pattern, set the replacement -> create the job.
export default function UploadForm({ onJobCreated }) {
  const [file, setFile] = useState(null)
  const [columns, setColumns] = useState([])
  const [selected, setSelected] = useState([])
  const [nlPrompt, setNlPrompt] = useState('')
  const [replacement, setReplacement] = useState('')

  const peek = useMutation({
    mutationFn: peekColumns,
    onSuccess: (data) => {
      setColumns(data.columns)
      setSelected([])
    },
  })

  const submit = useMutation({
    mutationFn: createJob,
    onSuccess: (data) => onJobCreated(data.job_id),
  })

  function handleFile(e) {
    const f = e.target.files[0]
    setFile(f)
    setColumns([])
    setSelected([])
    if (f) peek.mutate(f)
  }

  function toggleColumn(col) {
    setSelected((prev) =>
      prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col],
    )
  }

  function handleSubmit(e) {
    e.preventDefault()
    submit.mutate({ file, nlPrompt, targetColumns: selected, replacement })
  }

  const canSubmit =
    file && selected.length > 0 && nlPrompt.trim() && replacement.length > 0

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-5"
    >
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          CSV / Excel file
        </label>
        <input
          type="file"
          accept=".csv,.xlsx,.xls"
          onChange={handleFile}
          className="block w-full text-sm text-gray-600 file:mr-4 file:py-2 file:px-4
            file:rounded-lg file:border-0 file:bg-indigo-50 file:text-indigo-700
            hover:file:bg-indigo-100"
        />
        {peek.isPending && (
          <p className="text-sm text-gray-500 mt-1">Reading columns…</p>
        )}
        {peek.isError && (
          <p className="text-sm text-red-600 mt-1">{peek.error.message}</p>
        )}
      </div>

      {columns.length > 0 && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Target column(s)
          </label>
          <div className="flex flex-wrap gap-2">
            {columns.map((col) => (
              <label
                key={col}
                className={`px-3 py-1.5 rounded-lg border cursor-pointer text-sm ${
                  selected.includes(col)
                    ? 'bg-indigo-600 text-white border-indigo-600'
                    : 'bg-white text-gray-700 border-gray-300'
                }`}
              >
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={selected.includes(col)}
                  onChange={() => toggleColumn(col)}
                />
                {col}
              </label>
            ))}
          </div>
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Describe the pattern
        </label>
        <input
          type="text"
          value={nlPrompt}
          onChange={(e) => setNlPrompt(e.target.value)}
          placeholder="e.g. find email addresses"
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Replace matches with
        </label>
        <input
          type="text"
          value={replacement}
          onChange={(e) => setReplacement(e.target.value)}
          placeholder="e.g. REDACTED"
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
        />
      </div>

      {submit.isError && (
        <p className="text-sm text-red-600">{submit.error.message}</p>
      )}

      <button
        type="submit"
        disabled={!canSubmit || submit.isPending}
        className="w-full bg-indigo-600 text-white rounded-lg py-2.5 font-medium
          disabled:opacity-40 disabled:cursor-not-allowed hover:bg-indigo-700"
      >
        {submit.isPending ? 'Submitting…' : 'Run replacement'}
      </button>
    </form>
  )
}

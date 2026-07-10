import { useState } from 'react'
import { useQuery, keepPreviousData } from '@tanstack/react-query'
import { getResult } from '../api'

// Renders the processed result once a job succeeds, one page at a time.
export default function ResultTable({ jobId }) {
  const [page, setPage] = useState(1)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['result', jobId, page],
    queryFn: () => getResult(jobId, page),
    placeholderData: keepPreviousData, // keep old page visible while next loads
  })

  if (isLoading) return <p className="text-sm text-gray-500">Loading result…</p>
  if (isError) return <p className="text-sm text-red-600">{error.message}</p>

  if (!data || data.total_rows === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <p className="text-sm text-gray-500">No rows in the result.</p>
      </div>
    )
  }

  const { columns, rows, page: cur, total_pages, total_rows } = data

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-medium text-gray-700">
          Result — {total_rows.toLocaleString()} rows
        </h2>
        <div className="flex items-center gap-2 text-sm">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={cur <= 1}
            className="px-2.5 py-1 rounded border border-gray-300 disabled:opacity-40"
          >
            Prev
          </button>
          <span className="text-gray-500">
            Page {cur} / {total_pages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(total_pages, p + 1))}
            disabled={cur >= total_pages}
            className="px-2.5 py-1 rounded border border-gray-300 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full text-sm border-collapse">
          <thead>
            <tr className="border-b border-gray-200">
              {columns.map((c) => (
                <th key={c} className="text-left font-medium text-gray-600 px-3 py-2">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} className="border-b border-gray-100">
                {columns.map((c) => (
                  <td key={c} className="px-3 py-2 text-gray-800 whitespace-nowrap">
                    {row[c]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

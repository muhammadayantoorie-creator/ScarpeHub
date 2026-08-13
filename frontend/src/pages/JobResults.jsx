import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { resultsAPI, exportAPI } from '../services/api';
import Table from '../components/common/Table';
import Pagination from '../components/common/Pagination';
import Input from '../components/common/Input';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Modal from '../components/common/Modal';

export default function JobResults() {
  const { id } = useParams();
  const [resultsData, setResultsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Query & Pagination State
  const [page, setPage] = useState(1);
  const [pageSize] = useState(15);
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [sortBy, setSortBy] = useState('id');
  const [order, setOrder] = useState('asc');

  // Detail Modal State
  const [selectedRecord, setSelectedRecord] = useState(null);

  const fetchResults = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await resultsAPI.getResults(id, {
        page,
        pageSize,
        search,
        sortBy,
        order,
      });
      setResultsData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load scraped results.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResults();
  }, [id, page, search, sortBy, order]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    setSearch(searchInput);
  };

  const handleDeleteRecord = async (recordId, e) => {
    if (e) e.stopPropagation();
    if (!window.confirm(`Are you sure you want to delete record #${recordId}?`)) return;
    try {
      await resultsAPI.deleteRecord(id, recordId);
      if (selectedRecord?.id === recordId) {
        setSelectedRecord(null);
      }
      fetchResults();
    } catch (err) {
      alert('Failed to delete record.');
    }
  };

  const records = resultsData?.results || [];
  const totalRecords = resultsData?.total || 0;

  // Dynamically extract all unique field keys across all records on the current page
  const dynamicKeys = Array.from(
    new Set(
      records.flatMap((r) => (r.data && typeof r.data === 'object' ? Object.keys(r.data) : []))
    )
  );

  const columns = [
    { key: 'id', label: 'ID' },
    ...dynamicKeys.map((k) => ({
      key: k,
      label: k.toUpperCase(),
      render: (_, row) => {
        const val = row.data?.[k];
        if (val === null || val === undefined || val === '') {
          return <span className="text-slate-600 text-xs italic">N/A</span>;
        }
        const strVal = String(val);
        return (
          <span className="truncate max-w-xs block text-slate-200" title={strVal}>
            {strVal}
          </span>
        );
      },
    })),
    {
      key: 'actions',
      label: 'Actions',
      render: (_, row) => (
        <div className="flex items-center gap-3" onClick={(e) => e.stopPropagation()}>
          <button
            onClick={() => setSelectedRecord(row)}
            className="text-xs text-brand-400 hover:text-brand-300 font-medium hover:underline flex items-center gap-1"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
            View Details
          </button>
          <button
            onClick={(e) => handleDeleteRecord(row.id, e)}
            className="text-xs text-red-400 hover:text-red-300 font-medium hover:underline"
          >
            Delete
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header & Export Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <Link to={`/jobs/${id}`} className="hover:text-white transition-colors">← Back to Job #{id}</Link>
          </div>
          <div className="flex items-baseline gap-3">
            <h1 className="text-2xl font-bold text-white">Scraped Results</h1>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-brand-500/10 text-brand-400 border border-brand-500/20 font-mono">
              {totalRecords} Total Records
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={async () => {
              try {
                await exportAPI.downloadCSV(id);
              } catch (err) {
                console.error("Failed to export CSV:", err);
              }
            }}
          >
            <svg className="w-3.5 h-3.5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export CSV
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={async () => {
              try {
                await exportAPI.downloadJSON(id);
              } catch (err) {
                console.error("Failed to export JSON:", err);
              }
            }}
          >
            <svg className="w-3.5 h-3.5 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export JSON
          </Button>
        </div>
      </div>

      {/* Toolbar (Search & Sort Controls) */}
      <div className="glass-card p-4 flex flex-col sm:flex-row items-center justify-between gap-4">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 w-full sm:w-80">
          <Input
            placeholder="Search within scraped text..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="w-full"
          />
          <Button type="submit" size="sm" variant="secondary">Search</Button>
        </form>

        <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400">Sort:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="input-field py-1.5 text-xs w-28"
            >
              <option value="id">ID</option>
              <option value="created_at">Date</option>
            </select>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={order}
              onChange={(e) => setOrder(e.target.value)}
              className="input-field py-1.5 text-xs w-24"
            >
              <option value="asc">Ascending</option>
              <option value="desc">Descending</option>
            </select>
          </div>
        </div>
      </div>

      {/* Dynamic Results Table */}
      {loading ? (
        <LoadingSpinner text="Loading scraped records..." />
      ) : error ? (
        <ErrorMessage message={error} onRetry={fetchResults} />
      ) : (
        <div className="space-y-4">
          <Table
            columns={columns}
            data={records}
            onRowClick={(row) => setSelectedRecord(row)}
            emptyMessage="No scraped records found for this job."
          />
          
          <Pagination
            page={page}
            totalPages={resultsData?.total_pages || 1}
            onPageChange={(p) => setPage(p)}
          />
        </div>
      )}

      {/* Record Details Modal */}
      <Modal
        isOpen={!!selectedRecord}
        onClose={() => setSelectedRecord(null)}
        title={`Scraped Record #${selectedRecord?.id}`}
        size="lg"
      >
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs text-slate-400 border-b border-surface-700/50 pb-2">
            <span>Job ID: #{selectedRecord?.job_id}</span>
            <span>Extracted At: {selectedRecord?.created_at ? new Date(selectedRecord.created_at).toLocaleString() : '-'}</span>
          </div>

          <div className="bg-surface-950 p-4 rounded-lg border border-surface-700/50 overflow-x-auto max-h-96">
            <pre className="text-xs text-emerald-400 font-mono">
              {JSON.stringify(selectedRecord?.data, null, 2)}
            </pre>
          </div>

          <div className="flex justify-between items-center pt-2">
            <Button
              variant="danger"
              size="sm"
              onClick={() => handleDeleteRecord(selectedRecord?.id)}
            >
              Delete Record
            </Button>
            <Button variant="secondary" size="sm" onClick={() => setSelectedRecord(null)}>
              Close
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

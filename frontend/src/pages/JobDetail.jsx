import React, { useState, useEffect, useRef } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { jobsAPI, exportAPI } from '../services/api';
import StatusBadge from '../components/common/StatusBadge';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Modal from '../components/common/Modal';

export default function JobDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [job, setJob] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

  const fetchJob = async () => {
    try {
      const res = await jobsAPI.getJob(id);
      setJob(res.data);
      setError('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load job details.');
    } finally {
      setLoading(false);
    }
  };

  // Initial load
  useEffect(() => {
    fetchJob();
  }, [id]);

  // Polling mechanism when job is active (pending or running)
  useEffect(() => {
    if (!job) return;
    const isJobActive = job.status === 'pending' || job.status === 'running';
    
    if (isJobActive) {
      const timer = setInterval(() => {
        fetchJob();
      }, 2000); // 2-second polling interval
      return () => clearInterval(timer);
    }
  }, [id, job?.status]);

  const handleStart = async () => {
    setActionLoading(true);
    try {
      await jobsAPI.startJob(id, {});
      await fetchJob();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to start job.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDelete = async () => {
    setActionLoading(true);
    try {
      await jobsAPI.deleteJob(id);
      navigate('/jobs');
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete job.');
      setActionLoading(false);
    }
  };

  if (loading) return <LoadingSpinner size="lg" text="Loading job monitoring dashboard..." />;
  if (error) return <ErrorMessage message={error} onRetry={fetchJob} />;
  if (!job) return <ErrorMessage message="Scraping job not found." />;

  const sanitizeErrorMessage = (msg) => {
    if (!msg) return null;
    // Strip tracebacks or internal file paths if present
    if (msg.includes('Traceback') || msg.includes('File "')) {
      return 'The scraping engine encountered an unexpected error while processing this website.';
    }
    return msg;
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Navigation Breadcrumb */}
      <div className="flex items-center gap-2 text-xs text-slate-400">
        <Link to="/jobs" className="hover:text-white transition-colors">Jobs</Link>
        <span>/</span>
        <span className="text-slate-200">Job #{job.id}</span>
      </div>

      {/* Main Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 glass-card p-6">
        <div className="space-y-1.5 min-w-0">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-white">Job #{job.id}</h1>
            <StatusBadge status={job.status} />
            {(job.status === 'pending' || job.status === 'running') && (
              <span className="flex items-center gap-1.5 text-xs text-brand-400 font-medium animate-pulse">
                <span className="w-2 h-2 rounded-full bg-brand-400"></span>
                Polling live status...
              </span>
            )}
          </div>
          <p className="text-sm text-slate-300 font-mono truncate max-w-2xl" title={job.url}>
            {job.url}
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          {job.status === 'completed' && (
            <Link to={`/jobs/${job.id}/results`}>
              <Button size="md">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
                View Results ({job.total_records || 0})
              </Button>
            </Link>
          )}

          {(job.status === 'pending' || job.status === 'failed') && (
            <Button size="md" onClick={handleStart} loading={actionLoading}>
              Start Scraping
            </Button>
          )}

          <Button size="md" variant="danger" onClick={() => setShowDeleteModal(true)}>
            Delete
          </Button>
        </div>
      </div>

      {/* Monitoring Details Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Execution Overview */}
        <div className="md:col-span-2 glass-card p-6 space-y-6">
          <h2 className="text-base font-semibold text-white border-b border-surface-700/50 pb-3">
            Scraping Progress & Metrics
          </h2>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            <div className="p-3 bg-surface-900/40 rounded-lg border border-surface-700/30">
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Status</p>
              <p className="font-semibold text-white capitalize">{job.status}</p>
            </div>
            <div className="p-3 bg-surface-900/40 rounded-lg border border-surface-700/30">
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Records Scraped</p>
              <p className="font-semibold text-brand-400 text-lg font-mono">{job.total_records || 0}</p>
            </div>
            <div className="p-3 bg-surface-900/40 rounded-lg border border-surface-700/30">
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Start Time</p>
              <p className="font-medium text-slate-300 text-xs">
                {job.started_at ? new Date(job.started_at).toLocaleTimeString() : 'Not started'}
              </p>
            </div>
            <div className="p-3 bg-surface-900/40 rounded-lg border border-surface-700/30">
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Completion Time</p>
              <p className="font-medium text-slate-300 text-xs">
                {job.completed_at ? new Date(job.completed_at).toLocaleTimeString() : 'In progress'}
              </p>
            </div>
          </div>

          {/* Error Banner when Failed */}
          {job.status === 'failed' && job.error_message && (
            <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 space-y-1">
              <div className="flex items-center gap-2 text-red-400 font-semibold text-sm">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
                <span>Scraping Operation Failed</span>
              </div>
              <p className="text-xs text-red-300 pl-6">
                {sanitizeErrorMessage(job.error_message)}
              </p>
            </div>
          )}
        </div>

        {/* Data Downloads & Quick Links */}
        <div className="glass-card p-6 space-y-4">
          <h2 className="text-base font-semibold text-white border-b border-surface-700/50 pb-3">
            Data Exports
          </h2>
          {job.total_records > 0 ? (
            <div className="space-y-3">
              <a
                href={exportAPI.getCSVUrl(job.id)}
                download
                onClick={async (e) => {
                  e.preventDefault();
                  try {
                    await exportAPI.downloadCSV(job.id);
                  } catch (err) {
                    console.error("Failed to download CSV:", err);
                  }
                }}
                className="w-full flex items-center justify-between p-3.5 rounded-lg bg-surface-900/60 hover:bg-surface-800/80 border border-surface-700/50 text-sm text-slate-200 transition-all group cursor-pointer"
              >
                <div className="flex items-center gap-2">
                  <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span>Download CSV</span>
                </div>
                <span className="text-xs font-mono text-emerald-400 font-semibold group-hover:underline">.CSV</span>
              </a>
              <a
                href={exportAPI.getJSONUrl(job.id)}
                download
                onClick={async (e) => {
                  e.preventDefault();
                  try {
                    await exportAPI.downloadJSON(job.id);
                  } catch (err) {
                    console.error("Failed to download JSON:", err);
                  }
                }}
                className="w-full flex items-center justify-between p-3.5 rounded-lg bg-surface-900/60 hover:bg-surface-800/80 border border-surface-700/50 text-sm text-slate-200 transition-all group cursor-pointer"
              >
                <div className="flex items-center gap-2">
                  <svg className="w-4 h-4 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span>Download JSON</span>
                </div>
                <span className="text-xs font-mono text-cyan-400 font-semibold group-hover:underline">.JSON</span>
              </a>
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              No scraped records available yet. Export buttons will activate automatically once data is extracted.
            </p>
          )}
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      <Modal isOpen={showDeleteModal} onClose={() => setShowDeleteModal(false)} title="Delete Job">
        <p className="text-sm text-slate-300 mb-6">
          Are you sure you want to delete Job #{job.id}? All scraped records associated with this job will be permanently removed.
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setShowDeleteModal(false)}>Cancel</Button>
          <Button variant="danger" onClick={handleDelete} loading={actionLoading}>Delete Job</Button>
        </div>
      </Modal>
    </div>
  );
}

import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar, Line, Doughnut } from 'react-chartjs-2';
import { useAuth } from '../context/AuthContext';
import { analyticsAPI, jobsAPI } from '../services/api';
import { StatCard } from '../components/common/Card';
import StatusBadge from '../components/common/StatusBadge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Button from '../components/common/Button';
import Table from '../components/common/Table';

// Register Chart.js modules
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [recentJobs, setRecentJobs] = useState([]);
  const [chartsData, setChartsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDashboard = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsAPI.getDashboardAnalytics();
      setStats(res.data);
      setRecentJobs(res.data.recent_jobs || []);
      setChartsData(res.data.charts || null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  const handleDeleteJob = async (jobId, e) => {
    e.stopPropagation();
    if (!window.confirm(`Are you sure you want to delete Job #${jobId}?`)) return;
    try {
      await jobsAPI.deleteJob(jobId);
      fetchDashboard();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete job.');
    }
  };

  if (loading) return <LoadingSpinner size="lg" text="Loading dashboard analytics & charts..." />;
  if (error) return <ErrorMessage message={error} onRetry={fetchDashboard} />;

  // ── Chart 1: Scraping Jobs by Status ────────────────────────────────────────
  const statusCounts = chartsData?.jobs_by_status || { pending: 0, running: 0, completed: 0, failed: 0 };
  const jobsByStatusChart = {
    labels: ['Pending', 'Running', 'Completed', 'Failed'],
    datasets: [
      {
        data: [statusCounts.pending, statusCounts.running, statusCounts.completed, statusCounts.failed],
        backgroundColor: ['#f59e0b', '#3b82f6', '#10b981', '#ef4444'],
        borderColor: '#0f172a',
        borderWidth: 2,
      },
    ],
  };

  // ── Chart 2: Records Scraped per Job ─────────────────────────────────────────
  const recordsPerJobData = chartsData?.records_per_job || [];
  const recordsPerJobChart = {
    labels: recordsPerJobData.map((d) => d.label),
    datasets: [
      {
        label: 'Records Scraped',
        data: recordsPerJobData.map((d) => d.records),
        backgroundColor: 'rgba(14, 165, 233, 0.6)',
        borderColor: '#0ea5e9',
        borderWidth: 1,
        borderRadius: 6,
      },
    ],
  };

  // ── Chart 3: Jobs Over Time ─────────────────────────────────────────
  const jobsOverTimeData = chartsData?.jobs_over_time || [];
  const jobsOverTimeChart = {
    labels: jobsOverTimeData.map((d) => d.date),
    datasets: [
      {
        label: 'Jobs Created',
        data: jobsOverTimeData.map((d) => d.count),
        borderColor: '#8b5cf6',
        backgroundColor: 'rgba(139, 92, 246, 0.15)',
        tension: 0.3,
        fill: true,
        pointBackgroundColor: '#8b5cf6',
        pointRadius: 4,
      },
    ],
  };

  // ── Chart 4: Success vs Failure ──────────────────────────────────────────────
  const successVsFailureData = chartsData?.success_vs_failure || { successful: 0, failed: 0 };
  const successVsFailureChart = {
    labels: ['Successful', 'Failed'],
    datasets: [
      {
        data: [successVsFailureData.successful, successVsFailureData.failed],
        backgroundColor: ['#10b981', '#ef4444'],
        borderColor: '#0f172a',
        borderWidth: 2,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: '#94a3b8', font: { size: 11, family: 'Inter' } },
      },
    },
    scales: {
      x: {
        ticks: { color: '#64748b' },
        grid: { color: 'rgba(51, 65, 85, 0.3)' },
      },
      y: {
        ticks: { color: '#64748b', precision: 0 },
        grid: { color: 'rgba(51, 65, 85, 0.3)' },
      },
    },
  };

  const doughnutOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
        labels: { color: '#94a3b8', font: { size: 11, family: 'Inter' } },
      },
    },
  };

  const tableColumns = [
    {
      key: 'url',
      label: 'URL',
      render: (val) => (
        <span className="font-medium text-slate-200 truncate max-w-xs block" title={val}>
          {val}
        </span>
      ),
    },
    {
      key: 'status',
      label: 'Status',
      render: (val) => <StatusBadge status={val} />,
    },
    {
      key: 'total_records',
      label: 'Records',
      render: (val) => <span className="text-slate-300 font-mono">{val ?? 0}</span>,
    },
    {
      key: 'created_at',
      label: 'Created',
      render: (val) => (
        <span className="text-slate-400 text-xs">
          {val ? new Date(val).toLocaleDateString() : '-'}
        </span>
      ),
    },
    {
      key: 'actions',
      label: 'Actions',
      render: (_, row) => (
        <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
          <Link
            to={`/jobs/${row.id}`}
            className="text-xs text-brand-400 hover:text-brand-300 font-medium hover:underline"
          >
            View
          </Link>
          <span className="text-slate-600">|</span>
          <Link
            to={`/jobs/${row.id}/results`}
            className="text-xs text-cyan-400 hover:text-cyan-300 font-medium hover:underline"
          >
            Results
          </Link>
          <span className="text-slate-600">|</span>
          <button
            onClick={(e) => handleDeleteJob(row.id, e)}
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
      {/* Header with New Scrape action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Welcome back, <span className="gradient-text">{user?.name?.split(' ')[0] || 'User'}</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">Real-time web scraping analytics & operations dashboard.</p>
        </div>
        <Link to="/jobs/create">
          <Button>
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
            </svg>
            New Scrape
          </Button>
        </Link>
      </div>

      {/* Summary Metric Cards (4 Cards) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Jobs"
          value={stats?.total_jobs ?? 0}
          color="brand"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          }
        />
        <StatCard
          label="Successful Jobs"
          value={stats?.successful_jobs ?? 0}
          color="emerald"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatCard
          label="Failed Jobs"
          value={stats?.failed_jobs ?? 0}
          color="red"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatCard
          label="Total Records"
          value={stats?.total_records_scraped ?? 0}
          color="amber"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4" />
            </svg>
          }
        />
      </div>

      {/* Analytics Charts Grid (4 Charts) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Jobs by Status */}
        <div className="glass-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center justify-between">
            <span>Scraping Jobs by Status</span>
            <span className="text-xs text-slate-400 font-normal">Distribution</span>
          </h3>
          <div className="h-56 relative">
            <Doughnut data={jobsByStatusChart} options={doughnutOptions} />
          </div>
        </div>

        {/* Chart 2: Records Scraped per Job */}
        <div className="glass-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center justify-between">
            <span>Records Scraped per Job</span>
            <span className="text-xs text-slate-400 font-normal">Output</span>
          </h3>
          <div className="h-56 relative">
            <Bar data={recordsPerJobChart} options={chartOptions} />
          </div>
        </div>

        {/* Chart 3: Jobs over time */}
        <div className="glass-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center justify-between">
            <span>Jobs Over Time (Past 7 Days)</span>
            <span className="text-xs text-slate-400 font-normal">Activity</span>
          </h3>
          <div className="h-56 relative">
            <Line data={jobsOverTimeChart} options={chartOptions} />
          </div>
        </div>

        {/* Chart 4: Success vs Failure */}
        <div className="glass-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center justify-between">
            <span>Success vs Failure Ratio</span>
            <span className="text-xs text-slate-400 font-normal">Reliability</span>
          </h3>
          <div className="h-56 relative">
            <Doughnut data={successVsFailureChart} options={doughnutOptions} />
          </div>
        </div>
      </div>

      {/* Recent Scraping Jobs Table */}
      <div className="glass-card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white">Recent Scraping Jobs</h2>
          <Link to="/jobs" className="text-xs text-brand-400 hover:text-brand-300 font-medium">
            View All Jobs →
          </Link>
        </div>

        <Table
          columns={tableColumns}
          data={recentJobs}
          onRowClick={(row) => navigate(`/jobs/${row.id}`)}
          emptyMessage="No recent scraping jobs. Click 'New Scrape' above to create your first job."
        />
      </div>
    </div>
  );
}

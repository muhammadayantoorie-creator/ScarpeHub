import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { jobsAPI } from '../services/api';
import Input from '../components/common/Input';
import Button from '../components/common/Button';

export default function CreateJob() {
  const [url, setUrl] = useState('');
  const [containerSelector, setContainerSelector] = useState('');
  const [paginationSelector, setPaginationSelector] = useState('');
  const [maxPages, setMaxPages] = useState(1);
  const [delay, setDelay] = useState(1.0);
  const [fields, setFields] = useState([
    { name: 'Product Name', selector: 'h2.product-title', attribute: 'text' },
  ]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleAddField = () => {
    setFields([...fields, { name: '', selector: '', attribute: 'text' }]);
  };

  const handleRemoveField = (index) => {
    setFields(fields.filter((_, i) => i !== index));
  };

  const handleFieldChange = (index, key, value) => {
    const newFields = [...fields];
    newFields[index][key] = value;
    setFields(newFields);
  };

  const validateUrl = (urlStr) => {
    if (!urlStr || !urlStr.trim()) return false;
    let formatted = urlStr.trim();
    if (!formatted.startsWith('http://') && !formatted.startsWith('https://')) {
      formatted = 'https://' + formatted;
    }
    try {
      const parsed = new URL(formatted);
      return parsed.hostname.includes('.');
    } catch {
      return false;
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    
    // 1. URL Validation
    if (!validateUrl(url)) {
      setError('Please enter a valid website URL (e.g., https://example.com/products).');
      return;
    }

    // 2. Fields Validation
    const fieldsMap = {};
    for (let i = 0; i < fields.length; i++) {
      const f = fields[i];
      if (!f.name.trim() || !f.selector.trim()) {
        setError(`Field #${i + 1} is missing a Field Name or CSS Selector.`);
        return;
      }
      fieldsMap[f.name.trim()] = f.selector.trim();
    }

    if (Object.keys(fieldsMap).length === 0) {
      setError('Please add at least one valid extraction field.');
      return;
    }

    const payload = {
      url: url.trim().startsWith('http') ? url.trim() : `https://${url.trim()}`,
      fields: fieldsMap,
      container_selector: containerSelector.trim() || null,
      pagination_selector: paginationSelector.trim() || null,
      max_pages: Math.max(1, parseInt(maxPages) || 1),
      delay: Math.max(0, parseFloat(delay) || 1.0),
    };

    setLoading(true);
    try {
      // Create job
      const res = await jobsAPI.createJob(payload);
      const createdJob = res.data;
      
      // Start job background scraping execution
      await jobsAPI.startJob(createdJob.id, payload);
      
      // Redirect to job detail page
      navigate(`/jobs/${createdJob.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create and start scraping job.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">Scraping Configuration</h1>
        <p className="text-sm text-slate-400 mt-1">Configure target URL, extraction fields, and execution options.</p>
      </div>

      <div className="glass-card p-6">
        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-sm text-red-400 flex items-center gap-2">
              <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>{error}</span>
            </div>
          )}

          {/* 1. Website URL */}
          <div>
            <h2 className="text-sm font-semibold text-white mb-3">1. Target Website</h2>
            <Input
              label="Website URL *"
              placeholder="https://example.com/products"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
          </div>

          {/* 2 & 3 & 4. Field definitions & Dynamic Add/Remove */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">2. Extraction Fields</h2>
              <button
                type="button"
                onClick={handleAddField}
                className="text-xs text-brand-400 hover:text-brand-300 font-medium flex items-center gap-1 bg-brand-500/10 px-2.5 py-1 rounded-md border border-brand-500/20"
              >
                + Add Field
              </button>
            </div>

            {fields.map((field, idx) => (
              <div key={idx} className="p-3 bg-surface-900/50 rounded-lg border border-surface-700/50 space-y-2">
                <div className="flex flex-col sm:flex-row items-center gap-2">
                  <div className="flex-1 w-full">
                    <label className="block text-[11px] text-slate-400 mb-1">Field Name</label>
                    <input
                      type="text"
                      placeholder="e.g. Product Name"
                      value={field.name}
                      onChange={(e) => handleFieldChange(idx, 'name', e.target.value)}
                      className="input-field py-1.5 text-xs w-full"
                      required
                    />
                  </div>
                  <div className="flex-1 w-full">
                    <label className="block text-[11px] text-slate-400 mb-1">CSS Selector</label>
                    <input
                      type="text"
                      placeholder="e.g. h2.product-title"
                      value={field.selector}
                      onChange={(e) => handleFieldChange(idx, 'selector', e.target.value)}
                      className="input-field py-1.5 text-xs w-full"
                      required
                    />
                  </div>
                  <div className="w-full sm:w-28">
                    <label className="block text-[11px] text-slate-400 mb-1">Type</label>
                    <select
                      value={field.attribute}
                      onChange={(e) => handleFieldChange(idx, 'attribute', e.target.value)}
                      className="input-field py-1.5 text-xs w-full"
                    >
                      <option value="text">text</option>
                      <option value="href">href</option>
                      <option value="src">src</option>
                    </select>
                  </div>
                  {fields.length > 1 && (
                    <div className="pt-4 sm:pt-4">
                      <button
                        type="button"
                        onClick={() => handleRemoveField(idx)}
                        className="p-1.5 text-slate-500 hover:text-red-400 transition-colors"
                        title="Remove field"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* 5 & 6. Maximum pages & Request delay */}
          <div className="space-y-4 pt-4 border-t border-surface-700/50">
            <h2 className="text-sm font-semibold text-white">3. Execution Options</h2>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Maximum Pages"
                type="number"
                min="1"
                max="50"
                value={maxPages}
                onChange={(e) => setMaxPages(e.target.value)}
              />
              <Input
                label="Request Delay (seconds)"
                type="number"
                step="0.5"
                min="0"
                max="10"
                value={delay}
                onChange={(e) => setDelay(e.target.value)}
              />
              <Input
                label="Container Selector (Optional)"
                placeholder="e.g. .product-card"
                value={containerSelector}
                onChange={(e) => setContainerSelector(e.target.value)}
              />
              <Input
                label="Pagination Link Selector (Optional)"
                placeholder="e.g. a.next-page"
                value={paginationSelector}
                onChange={(e) => setPaginationSelector(e.target.value)}
              />
            </div>
          </div>

          {/* Start Scraping Button */}
          <div className="flex justify-end gap-3 pt-4 border-t border-surface-700/50">
            <Button type="button" variant="secondary" onClick={() => navigate('/jobs')}>
              Cancel
            </Button>
            <Button type="submit" loading={loading}>
              Start Scraping
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}

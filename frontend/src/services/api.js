import axios from 'axios'

const BASE_URL = '/api/v1'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 120_000, // 2 min — LLM calls can be slow
})

// ── Module 1 MVP: single combined call ──────────────────────────────────────

/**
 * POST /ats-score
 * Upload PDF (+ optional job description) → 5-agent pipeline → full analysis
 * @param {File}   file           — PDF file object
 * @param {string} jobDescription — optional job description text for keyword matching
 */
export async function atsScore(file, jobDescription = '') {
  const form = new FormData()
  form.append('file', file)
  if (jobDescription && jobDescription.trim()) {
    form.append('job_description', jobDescription.trim())
  }
  const { data } = await axios.post('/ats-score', form, {
    timeout: 150_000, // extra time for 5-agent pipeline
    // Do NOT set Content-Type manually — axios sets multipart/form-data
    // with the correct boundary automatically when the body is FormData.
  })
  return data
}

// ── Two-step flow (advanced / Module 2) ────────────────────────────────────

export async function uploadResume(file) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/resume/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function getResume(resumeId) {
  const { data } = await api.get(`/resume/${resumeId}`)
  return data
}

export async function scoreResume(resumeId, jobDescription = null) {
  const { data } = await api.post('/ats/score', {
    resume_id: resumeId,
    job_description: jobDescription || null,
  })
  return data
}

export async function getLatestATSResult(resumeId) {
  const { data } = await api.get(`/ats/${resumeId}/latest`)
  return data
}

export async function getSuggestions(resumeId, jobDescription) {
  const { data } = await api.post('/improve/suggest', {
    resume_id: resumeId,
    job_description: jobDescription,
  })
  return data
}

export async function rewriteResume(resumeId, jobDescription) {
  const { data } = await api.post('/improve/rewrite', {
    resume_id: resumeId,
    job_description: jobDescription,
  })
  return data
}

export async function fullImprovement(resumeId, jobDescription) {
  const { data } = await api.post('/improve/full', {
    resume_id: resumeId,
    job_description: jobDescription,
  })
  return data
}

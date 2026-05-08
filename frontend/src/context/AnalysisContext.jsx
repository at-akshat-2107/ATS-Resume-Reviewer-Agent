/**
 * AnalysisContext — global state for the ATS analysis pipeline.
 *
 * Why a Context instead of prop-drilling?
 * ─────────────────────────────────────────
 * The result object (score, breakdown, suggestions, keywords) is consumed
 * by three separate page components that are not in a direct parent–child
 * relationship.  Lifting state to App.jsx and threading it through the
 * router would produce a prop-drilling chain 3+ levels deep.
 *
 * What it stores
 * ───────────────
 * • result      — last pipeline response from the backend
 * • userInfo    — name / jobTitle / yearsExp (persisted to sessionStorage)
 * • loading     — true while a pipeline call is in flight
 * • error       — last error message (string | null)
 *
 * What it exposes
 * ───────────────
 * • runAnalysis(file, jobDescription?)   — triggers POST /api/v1/analysis/score
 * • clearResult()                        — resets result + error
 * • setUserInfo(info)                    — persists user info
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from 'react'
import { atsScore } from '../services/api'

const AnalysisContext = createContext(null)

const SESSION_KEY = 'ats_userInfo'

const _loadUserInfo = () => {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (parsed?.fullName?.trim().length >= 2) return parsed
    }
  } catch { /* ignore corrupt storage */ }
  return { fullName: '', jobTitle: '', yearsExp: '' }
}

export function AnalysisProvider({ children }) {
  const [result,   setResult]   = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)
  const [userInfo, _setUserInfo] = useState(_loadUserInfo)

  const setUserInfo = useCallback((info) => {
    _setUserInfo(info)
    try { sessionStorage.setItem(SESSION_KEY, JSON.stringify(info)) } catch { /* ignore */ }
  }, [])

  const runAnalysis = useCallback(async (file, jobDescription = '') => {
    setLoading(true)
    setError(null)
    try {
      const data = await atsScore(file, jobDescription)
      setResult(data)
      return data
    } catch (err) {
      const detail = err.response?.data?.detail ?? err.message ?? 'Analysis failed'
      const msg    = typeof detail === 'string' ? detail : 'Analysis failed. Please try again.'
      setError(msg)
      throw new Error(msg)
    } finally {
      setLoading(false)
    }
  }, [])

  const clearResult = useCallback(() => {
    setResult(null)
    setError(null)
  }, [])

  const value = {
    result,
    loading,
    error,
    userInfo,
    setUserInfo,
    runAnalysis,
    clearResult,
    setError,
  }

  return (
    <AnalysisContext.Provider value={value}>
      {children}
    </AnalysisContext.Provider>
  )
}

/**
 * useAnalysisContext — typed accessor.
 * Throws if used outside AnalysisProvider (fast failure > silent null).
 */
export function useAnalysisContext() {
  const ctx = useContext(AnalysisContext)
  if (!ctx) {
    throw new Error('useAnalysisContext must be used within <AnalysisProvider>')
  }
  return ctx
}

export default AnalysisContext

/**
 * useAnalysis — encapsulates all ATS analysis business logic.
 *
 * Separates "what the UI looks like" (components) from "what happens
 * when you submit" (this hook).  Components stay dumb; this hook owns
 * the state machine.
 *
 * State machine
 * ─────────────
 *   idle  ──[runAnalysis]──►  loading  ──[success]──►  success
 *                                       ──[failure]──►  error
 *   success / error  ──[reset]──►  idle
 *
 * Usage
 * ─────
 *   const { status, result, error, run, reset } = useAnalysis()
 *
 *   // Trigger analysis
 *   const handleSubmit = async () => {
 *     try {
 *       await run(file, jobDescription)
 *       navigate('/ats-check')
 *     } catch { /* error already in state *\/ }
 *   }
 */
import { useCallback, useReducer } from 'react'
import { atsScore } from '../services/api'

// ── State machine ──────────────────────────────────────────────────────────

const INITIAL_STATE = {
  status: 'idle',   // 'idle' | 'loading' | 'success' | 'error'
  result: null,
  error:  null,
}

function reducer(state, action) {
  switch (action.type) {
    case 'START':
      return { ...INITIAL_STATE, status: 'loading' }
    case 'SUCCESS':
      return { status: 'success', result: action.payload, error: null }
    case 'ERROR':
      return { status: 'error', result: null, error: action.payload }
    case 'RESET':
      return INITIAL_STATE
    default:
      return state
  }
}

// ── Hook ───────────────────────────────────────────────────────────────────

/**
 * @returns {{
 *   status:   'idle' | 'loading' | 'success' | 'error',
 *   result:   object | null,
 *   error:    string | null,
 *   loading:  boolean,
 *   run:      (file: File, jobDescription?: string) => Promise<object>,
 *   reset:    () => void,
 * }}
 */
export function useAnalysis() {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)

  const run = useCallback(async (file, jobDescription = '') => {
    dispatch({ type: 'START' })
    try {
      const data = await atsScore(file, jobDescription)
      dispatch({ type: 'SUCCESS', payload: data })
      return data
    } catch (err) {
      const detail = err.response?.data?.detail ?? err.message ?? 'Analysis failed'
      const msg    = typeof detail === 'string' ? detail : 'Analysis failed. Please try again.'
      dispatch({ type: 'ERROR', payload: msg })
      throw new Error(msg)  // caller can navigate on success; rethrow so they know it failed
    }
  }, [])

  const reset = useCallback(() => dispatch({ type: 'RESET' }), [])

  return {
    ...state,
    loading: state.status === 'loading',
    run,
    reset,
  }
}

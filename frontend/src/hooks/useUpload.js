import { useState, useCallback } from 'react'
import { uploadResume } from '../services/api'

export function useUpload() {
  const [file, setFile] = useState(null)
  const [resumeId, setResumeId] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [uploadedFileName, setUploadedFileName] = useState('')

  const selectFile = useCallback((selectedFile) => {
    setError(null)
    if (!selectedFile) return
    if (selectedFile.type !== 'application/pdf') {
      setError('Only PDF files are supported')
      return
    }
    if (selectedFile.size > 10 * 1024 * 1024) {
      setError('File size must be under 10MB')
      return
    }
    setFile(selectedFile)
    setResumeId(null)
  }, [])

  const upload = useCallback(async () => {
    if (!file) {
      setError('Please select a PDF file first')
      return null
    }
    setUploading(true)
    setError(null)
    try {
      const result = await uploadResume(file)
      setResumeId(result.resume_id)
      setUploadedFileName(result.file_name)
      return result.resume_id
    } catch (err) {
      const msg = err.response?.data?.detail || 'Upload failed. Please try again.'
      setError(msg)
      return null
    } finally {
      setUploading(false)
    }
  }, [file])

  const reset = useCallback(() => {
    setFile(null)
    setResumeId(null)
    setError(null)
    setUploadedFileName('')
  }, [])

  return { file, resumeId, uploading, error, uploadedFileName, selectFile, upload, reset }
}

import { useState, useEffect, useCallback } from 'react'
import type { CertificateSummary, CertificateFilters } from '../types'
import { fetchCertificates } from '../api/certificates'

interface UseCertificatesPaginationReturn {
  items: CertificateSummary[]
  currentChain: string
  currentChainId: number
  loading: boolean
  error: string | null
  hasNext: boolean
  hasPrev: boolean
  goNext: () => void
  goPrev: () => void
  reload: () => void
}

export function useCertificatesPagination(
  pageSize: number = 20,
  filters: CertificateFilters = {},
): UseCertificatesPaginationReturn {
  const [cursorStack, setCursorStack] = useState<Array<number | null>>([null])
  const [pageIndex, setPageIndex] = useState(0)
  const [nextCursor, setNextCursor] = useState<number | null>(null)
  const [items, setItems] = useState<CertificateSummary[]>([])
  const [currentChain, setCurrentChain] = useState('')
  const [currentChainId, setCurrentChainId] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Reset cursor stack when filters change
  useEffect(() => {
    setCursorStack([null])
    setPageIndex(0)
    setNextCursor(null)
  }, [filters])  // Note: filters object must be stable (use useMemo in parent)

  const loadPage = useCallback(async () => {
    const cursor = cursorStack[pageIndex]
    setLoading(true)
    try {
      const data = await fetchCertificates(pageSize, cursor, filters)
      setItems(data.items)
      setCurrentChain(data.current_chain)
      setCurrentChainId(data.current_chain_id)
      setNextCursor(data.next_cursor)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cargar certificados')
    } finally {
      setLoading(false)
    }
  }, [pageIndex, cursorStack, pageSize, filters])

  useEffect(() => {
    loadPage()
  }, [loadPage])

  const goNext = useCallback(() => {
    if (nextCursor === null) return
    setCursorStack((prev) => [...prev, nextCursor])
    setPageIndex((prev) => prev + 1)
  }, [nextCursor])

  const goPrev = useCallback(() => {
    if (pageIndex <= 0) return
    setPageIndex((prev) => prev - 1)
  }, [pageIndex])

  const reload = useCallback(() => {
    setCursorStack([null])
    setPageIndex(0)
  }, [])

  return {
    items,
    currentChain,
    currentChainId,
    loading,
    error,
    hasNext: nextCursor !== null && !loading,
    hasPrev: pageIndex > 0,
    goNext,
    goPrev,
    reload,
  }
}

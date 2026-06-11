import { useState, useMemo } from 'react'
import type { CertificateFilters } from '../types'
import { EMPTY_FILTERS } from '../types'
import FilterBar from '../components/FilterBar'
import { useCertificatesPagination } from '../hooks/useCertificatesPagination'
import CertificatesTable from '../components/CertificatesTable'
import PaginationControls from '../components/PaginationControls'

export default function CertificatesPage() {
  const [activeFilters, setActiveFilters] = useState<CertificateFilters>(EMPTY_FILTERS)

  // Memoize filters so the hook's useEffect doesn't re-trigger on every render
  const stableFilters = useMemo(() => activeFilters, [
    activeFilters.name,
    activeFilters.dateFrom,
    activeFilters.dateTo,
    activeFilters.merkleRoot,
  ])

  const { items, currentChainId, loading, error, hasNext, hasPrev, goNext, goPrev, reload } =
    useCertificatesPagination(20, stableFilters)

  const handleSearch = (filters: CertificateFilters) => setActiveFilters(filters)
  const handleClear = () => setActiveFilters(EMPTY_FILTERS)

  return (
    <main style={{ maxWidth: 1100, margin: '32px auto', padding: '0 16px' }}>
      <FilterBar onSearch={handleSearch} onClear={handleClear} />
      {error && (
        <div style={{ color: '#c0392b', background: '#fdf0ee', border: '1px solid #e8b4b8',
                      borderRadius: 4, padding: '12px 16px', marginBottom: 16 }}>
          {error}
        </div>
      )}
      <div style={{ background: '#fff', border: '1px solid #ddd', borderRadius: 6, padding: 24 }}>
        <CertificatesTable items={items} currentChainId={currentChainId} loading={loading} onRevoked={reload} />
      </div>
      <div style={{ marginTop: 16 }}>
        <PaginationControls hasNext={hasNext} hasPrev={hasPrev} loading={loading} onNext={goNext} onPrev={goPrev} />
      </div>
    </main>
  )
}

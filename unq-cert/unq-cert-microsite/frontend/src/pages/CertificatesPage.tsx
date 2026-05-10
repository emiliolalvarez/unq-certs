import { useCertificatesPagination } from '../hooks/useCertificatesPagination'
import CertificatesTable from '../components/CertificatesTable'
import PaginationControls from '../components/PaginationControls'

export default function CertificatesPage() {
  const { items, loading, error, hasNext, hasPrev, goNext, goPrev } =
    useCertificatesPagination(20)

  return (
    <main style={{ maxWidth: 1100, margin: '32px auto', padding: '0 16px' }}>
      {error && (
        <div style={{
          color: '#c0392b', background: '#fdf0ee', border: '1px solid #e8b4b8',
          borderRadius: 4, padding: '12px 16px', marginBottom: 16,
        }}>
          {error}
        </div>
      )}
      <div style={{ background: '#fff', border: '1px solid #ddd', borderRadius: 6, padding: 24 }}>
        <CertificatesTable items={items} loading={loading} />
      </div>
      <div style={{ marginTop: 16 }}>
        <PaginationControls hasNext={hasNext} hasPrev={hasPrev} loading={loading} onNext={goNext} onPrev={goPrev} />
      </div>
    </main>
  )
}

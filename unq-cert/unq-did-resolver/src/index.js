import express from 'express';
import fs from 'fs';
import https from 'https';

const app = express();

// === HTTPS: leer cert y key ===
const CERT_PATH = process.env.CERT_PATH || '/certs/cert.pem';
const KEY_PATH = process.env.KEY_PATH || '/certs/key.pem';

const key = fs.readFileSync(KEY_PATH);
const cert = fs.readFileSync(CERT_PATH);

const PORT = process.env.PORT || 8080;

// Optional domain allowlist: comma-separated list of permitted did:web domains.
// If unset or empty, all did:web DIDs are accepted (open resolver).
const ALLOWED_DOMAINS = process.env.DID_WEB_ALLOWED_DOMAINS
  ? new Set(process.env.DID_WEB_ALLOWED_DOMAINS.split(',').map(d => d.trim()).filter(Boolean))
  : null;

if (ALLOWED_DOMAINS && ALLOWED_DOMAINS.size > 0) {
  console.log(`[resolver] Domain allowlist active: ${[...ALLOWED_DOMAINS].join(', ')}`);
} else {
  console.log('[resolver] No domain allowlist configured — all did:web DIDs accepted');
}

// CORS helper
app.use((req, res, next) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  next();
});

// helper did:web → URL
function didWebToUrl (did) {
  if (!did.startsWith('did:web:')) {
    throw new Error('Sólo se soportan DIDs did:web en este resolver');
  }

  const withoutPrefix = did.substring('did:web:'.length);
  const parts = withoutPrefix.split(':');

  const host = parts[0];
  const pathSegments = parts.slice(1);

  if (pathSegments.length === 0) {
    // did:web:example.com → https://example.com/.well-known/did.json
    return `https://${host}/.well-known/did.json`;
  }

  const path = pathSegments.join('/');
  return `https://${host}/${path}/did.json`;
}

// Endpoint tipo Universal Resolver
app.get('/1.0/identifiers/:did', async (req, res) => {
  const did = req.params.did;

  try {
    const domain = did.substring('did:web:'.length).split(':')[0];
    if (ALLOWED_DOMAINS && !ALLOWED_DOMAINS.has(domain)) {
      console.warn(`[resolver] Rejected DID ${did} — domain '${domain}' not in allowlist`);
      return res.status(403).json({
        didResolutionMetadata: {
          error: 'forbidden',
          message: `Domain '${domain}' is not in the list of allowed DID:web domains`
        },
        didDocument: null,
        didDocumentMetadata: {}
      });
    }

    const url = didWebToUrl(did);
    console.log(`[resolver] DID ${did} → ${url}`);

    const response = await fetch(url);
    if (!response.ok) {
      return res.status(502).json({
        didResolutionMetadata: {
          error: 'notFound',
          message: `No se pudo obtener did.json desde ${url} (status ${response.status})`
        },
        didDocument: null,
        didDocumentMetadata: {}
      });
    }

    const didDocument = await response.json();

    const resolution = {
      '@context': 'https://w3id.org/did-resolution/v1',
      didResolutionMetadata: {
        contentType: 'application/did+ld+json'
      },
      didDocument,
      didDocumentMetadata: {}
    };

    return res.json(resolution);
  } catch (err) {
    console.error('[resolver] Error resolviendo DID:', err);
    return res.status(500).json({
      didResolutionMetadata: {
        error: 'internalError',
        message: err.message
      },
      didDocument: null,
      didDocumentMetadata: {}
    });
  }
});

// Healthcheck simple
app.get('/', (req, res) => {
  res.send('DID Web Resolver OK (HTTPS)');
});

// === Crear servidor HTTPS en 8080 ===
https.createServer({ key, cert }, app).listen(PORT, () => {
  console.log(`[resolver] DID resolver HTTPS escuchando en puerto ${PORT}`);
});

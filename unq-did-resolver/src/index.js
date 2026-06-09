import express from 'express';
import fs from 'fs';
import https from 'https';
import yaml from 'js-yaml';

const app = express();

function readStackConfig () {
  const configPath = process.env.UNQ_CONFIG_PATH || '/config/config.yml';
  try {
    if (!fs.existsSync(configPath)) return {};
    const raw = fs.readFileSync(configPath, 'utf8');
    return yaml.load(raw) || {};
  } catch (err) {
    console.warn(`[resolver] Could not read config from ${configPath}: ${err.message}`);
    return {};
  }
}

function stringList (value) {
  if (!Array.isArray(value)) return [];
  return value.map(v => String(v).trim()).filter(Boolean);
}

function parseLegacyHostRemap (value) {
  const result = {};
  if (!value) return result;
  for (const entry of value.split(',')) {
    const [from, to] = entry.split('=');
    if (from && to) result[from.trim()] = to.trim();
  }
  return result;
}

function parseYamlHostRemap (entries) {
  const result = {};
  if (!Array.isArray(entries)) return result;
  for (const entry of entries) {
    if (!entry || typeof entry !== 'object') continue;
    const from = String(entry.from || '').trim();
    const to = String(entry.to || '').trim();
    if (from && to) result[from] = to;
  }
  return result;
}

const stackConfig = readStackConfig();
const resolverConfig = stackConfig.did_resolver || {};

// === HTTPS: leer cert y key ===
const CERT_PATH = resolverConfig.cert_path || process.env.CERT_PATH || '/certs/cert.pem';
const KEY_PATH = resolverConfig.key_path || process.env.KEY_PATH || '/certs/key.pem';

const key = fs.readFileSync(KEY_PATH);
const cert = fs.readFileSync(CERT_PATH);

const PORT = resolverConfig.port || process.env.PORT || 8080;

if (resolverConfig.fetch_tls_reject_unauthorized === false && process.env.NODE_TLS_REJECT_UNAUTHORIZED === undefined) {
  process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
}

// Optional host remap: "external:port=internal:port,..." (comma-separated).
// Needed in Docker where localhost:8007 inside the container is the container
// itself, not the microsite. Example: "localhost:8007=unq-cert-microsite:8007"
let HOST_REMAP = parseYamlHostRemap(resolverConfig.host_remap);
if (Object.keys(HOST_REMAP).length === 0 && process.env.DID_WEB_HOST_REMAP) {
  HOST_REMAP = parseLegacyHostRemap(process.env.DID_WEB_HOST_REMAP);
}
if (Object.keys(HOST_REMAP).length > 0) {
  console.log(`[resolver] Host remap: ${JSON.stringify(HOST_REMAP)}`);
}

// Optional domain allowlist: comma-separated list of permitted did:web domains.
// If unset or empty, all did:web DIDs are accepted (open resolver).
const yamlAllowedDomains = stringList(resolverConfig.allowed_domains);
const envAllowedDomains = process.env.DID_WEB_ALLOWED_DOMAINS
  ? process.env.DID_WEB_ALLOWED_DOMAINS.split(',').map(d => d.trim()).filter(Boolean)
  : [];
const allowedDomainList = yamlAllowedDomains.length > 0 ? yamlAllowedDomains : envAllowedDomains;
const ALLOWED_DOMAINS = allowedDomainList.length > 0 ? new Set(allowedDomainList) : null;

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
// Express decodes %3A → ':' before the handler runs, so a DID like
// did:web:localhost%3A8007 arrives as did:web:localhost:8007.
// We detect a port by checking if the first segment after the host is all digits.
function didWebToUrl (did) {
  if (!did.startsWith('did:web:')) {
    throw new Error('Sólo se soportan DIDs did:web en este resolver');
  }

  const withoutPrefix = did.substring('did:web:'.length);
  const parts = withoutPrefix.split(':');

  let host = parts[0];
  let pathSegments = parts.slice(1);

  if (pathSegments.length > 0 && /^\d+$/.test(pathSegments[0])) {
    host = `${host}:${pathSegments[0]}`;
    pathSegments = pathSegments.slice(1);
  }

  if (pathSegments.length === 0) {
    return `https://${host}/.well-known/did.json`;
  }

  const path = pathSegments.join('/');
  return `https://${host}/${path}/did.json`;
}

// Extract host (including port if present) from a did:web DID.
function didWebHost (did) {
  const url = didWebToUrl(did);
  return new URL(url).host;
}

// Endpoint tipo Universal Resolver
app.get('/1.0/identifiers/:did', async (req, res) => {
  const did = req.params.did;

  try {
    const domain = didWebHost(did);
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

    const resolvedUrl = didWebToUrl(did);
    const parsed = new URL(resolvedUrl);
    if (HOST_REMAP[parsed.host]) parsed.host = HOST_REMAP[parsed.host];
    const url = parsed.toString();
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

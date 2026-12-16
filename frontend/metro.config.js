const { getDefaultConfig } = require('expo/metro-config');
const http = require('http');

const config = getDefaultConfig(__dirname);
const backendTarget = process.env.BACKEND_PROXY_TARGET;

if (backendTarget) {
  const targetUrl = new URL(backendTarget);
  const prevEnhance = config.server?.enhanceMiddleware;

  config.server = {
    ...config.server,
    enhanceMiddleware: (metroMiddleware, metroServer) => {
      const base = prevEnhance ? prevEnhance(metroMiddleware, metroServer) : metroMiddleware;
      return (req, res, next) => {
        if (req.url && req.url.startsWith('/api/')) {
          const proxyReq = http.request(
            {
              hostname: targetUrl.hostname,
              port: targetUrl.port || 80,
              path: req.url,
              method: req.method,
              headers: { ...req.headers, host: targetUrl.host },
            },
            (proxyRes) => {
              res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
              proxyRes.pipe(res);
            },
          );
          proxyReq.on('error', (err) => {
            console.error('[metro-proxy]', req.method, req.url, err.message);
            if (!res.headersSent) {
              res.writeHead(502, { 'Content-Type': 'application/json' });
              res.end(JSON.stringify({ detail: `Backend proxy error: ${err.message}` }));
            }
          });
          res.on('close', () => {
            if (!res.writableEnded && !proxyReq.destroyed) {
              proxyReq.destroy();
            }
          });
          req.pipe(proxyReq);
          return;
        }
        return base(req, res, next);
      };
    },
  };
}

module.exports = config;

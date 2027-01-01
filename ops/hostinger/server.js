// Hostinger Node.js entry point. Static import order ensures configuration
// is installed before dependencies that validate it at module evaluation.
import './hostinger-bootstrap.mjs';
import './traffic/server.mjs';

#!/usr/bin/env node
// Launch both the FastAPI + MCP v2 backend (:8080) and Vite Cesium Explorer (:3001)
// together in a single terminal with clean Ctrl+C shutdown.
//
// Usage:
//   npm start

import { spawn } from 'node:child_process';

const procs = [];

function launch(label, cmd, args) {
  const child = spawn(cmd, args, {
    stdio: 'inherit',
    shell: process.platform === 'win32',
  });
  child.on('exit', (code) => {
    if (code && code !== 0) {
      console.error(`[${label}] exited with code ${code}`);
    }
  });
  procs.push(child);
  return child;
}

function shutdown() {
  for (const p of procs) {
    try {
      p.kill('SIGTERM');
    } catch {
      // ignore
    }
  }
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

console.log('Starting AlbertaLidar Universal Explorer (API :8080 + 3D Globe :3001)...');
launch('api', 'python', ['-m', 'uvicorn', 'server.app:app', '--host', '127.0.0.1', '--port', '8080']);
launch('web', 'npx', ['vite', '--port', '3001']);

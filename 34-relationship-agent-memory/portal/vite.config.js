import { defineConfig } from 'vite';
import { relmemApi } from './server/api.js';

const PORT = 5734;

// Loopback only: the /api routes call the deployed demo with the local AWS
// profile and Cognito passwords, so nothing outside this machine may reach them.
export default defineConfig({
  server: {
    host: '127.0.0.1',
    port: PORT,
    strictPort: true,
    // results/ (one level up) is read by the replay view.
    fs: { allow: ['..'] },
  },
  preview: { host: '127.0.0.1', port: PORT + 1, strictPort: true },
  plugins: [relmemApi({ port: PORT })],
});

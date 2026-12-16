const { app, BrowserWindow, dialog } = require('electron');
const { spawn, execSync } = require('node:child_process');
const { createServer } = require('node:http');
const net = require('node:net');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const BACKEND_PORT = 8101;
const FRONTEND_PORT = 4181;
let backendProcess;
let frontendServer;
let backendLog;
let startupComplete = false;

function assertPortAvailable(port) {
  return new Promise((resolve, reject) => {
    const probe = net.createServer();
    probe.once('error', reject);
    probe.listen(port, '127.0.0.1', () => probe.close(resolve));
  });
}

function killStaleBackend() {
  if (process.platform !== 'win32') return;
  try {
    execSync('taskkill /IM wps-backend.exe /F', { stdio: 'ignore', windowsHide: true });
  } catch {
    // No wps-backend.exe process — that's fine
  }
}

async function startBackend() {
    try {
    await assertPortAvailable(BACKEND_PORT);
  } catch {
    killStaleBackend();
    await new Promise((resolve) => setTimeout(resolve, 1000));
    await assertPortAvailable(BACKEND_PORT);
  }
  const executable = app.isPackaged
    ? path.join(process.resourcesPath, 'backend', 'wps-backend.exe')
    : path.join(app.getAppPath(), 'backend', 'dist', 'wps-backend.exe');
  if (!fs.existsSync(executable)) {
    throw new Error(`The WPS backend executable was not found at ${executable}. Run build_final.ps1 first.`);
  }

  const dataDirectory = app.getPath('userData');
  fs.mkdirSync(dataDirectory, { recursive: true });
  backendLog = fs.createWriteStream(path.join(dataDirectory, 'backend.log'), { flags: 'a' });
  backendProcess = spawn(executable, [], {
    cwd: dataDirectory,
    windowsHide: true,
    env: { ...process.env, PORT: String(BACKEND_PORT), WPS_DATA_DIR: dataDirectory },
  });
  backendProcess.stdout.pipe(backendLog);
  backendProcess.stderr.pipe(backendLog);

  let startupError;
  backendProcess.once('error', (error) => {
    startupError = error;
  });
  backendProcess.once('exit', (code) => {
    startupError = new Error(`WPS backend exited during startup (${code ?? 'unknown status'}).`);
  });

  const deadline = Date.now() + 30000;
  while (Date.now() < deadline) {
    if (startupError) throw startupError;
    try {
      const response = await fetch(`http://127.0.0.1:${BACKEND_PORT}/`);
      if (response.ok) return;
    } catch {
      // The local API may take a few seconds to initialize its SQLite database.
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error(`WPS backend did not become ready. See ${path.join(dataDirectory, 'backend.log')}.`);
}

function contentType(filePath) {
  const extension = path.extname(filePath).toLowerCase();
  return {
    '.css': 'text/css; charset=utf-8',
    '.html': 'text/html; charset=utf-8',
    '.ico': 'image/vnd.microsoft.icon',
    '.js': 'text/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.mjs': 'text/javascript; charset=utf-8',
    '.png': 'image/png',
    '.svg': 'image/svg+xml',
    '.txt': 'text/plain; charset=utf-8',
    '.woff': 'font/woff',
    '.woff2': 'font/woff2',
  }[extension] || 'application/octet-stream';
}

async function startFrontendServer() {
  await assertPortAvailable(FRONTEND_PORT);
  const publicDirectory = path.join(app.getAppPath(), '.output', 'public');
  const serverEntryPath = path.join(app.getAppPath(), '.output', 'server', 'index.mjs');
  const serverEntry = await import(pathToFileURL(serverEntryPath).href);
  const assets = {
    async fetch(request) {
      const requestPath = decodeURIComponent(new URL(request.url).pathname);
      const filePath = path.resolve(publicDirectory, `.${requestPath}`);
      if (filePath !== publicDirectory && !filePath.startsWith(`${publicDirectory}${path.sep}`)) {
        return new Response('Not found', { status: 404 });
      }
      try {
        const body = await fs.promises.readFile(filePath);
        return new Response(body, {
          headers: { 'content-type': contentType(filePath), 'cache-control': 'public, max-age=31536000, immutable' },
        });
      } catch (error) {
        if (error.code === 'ENOENT' || error.code === 'EISDIR') {
          return new Response('Not found', { status: 404 });
        }
        throw error;
      }
    },
  };

  frontendServer = createServer(async (incoming, outgoing) => {
    try {
      const requestHeaders = new Headers();
      for (const [name, value] of Object.entries(incoming.headers)) {
        if (value) requestHeaders.set(name, Array.isArray(value) ? value.join(', ') : value);
      }
      const request = new Request(`http://127.0.0.1:${FRONTEND_PORT}${incoming.url}`, {
        method: incoming.method,
        headers: requestHeaders,
      });
      const response = await serverEntry.default.fetch(
        request,
        { ASSETS: assets },
        { waitUntil() {} },
      );
      outgoing.writeHead(response.status, Object.fromEntries(response.headers.entries()));
      outgoing.end(Buffer.from(await response.arrayBuffer()));
    } catch (error) {
      console.error('Unable to serve the local WPS frontend.', error);
      outgoing.writeHead(500, { 'content-type': 'text/plain; charset=utf-8' });
      outgoing.end('The WPS application could not render this page.');
    }
  });

  await new Promise((resolve, reject) => {
    frontendServer.once('error', reject);
    frontendServer.listen(FRONTEND_PORT, '127.0.0.1', resolve);
  });
}

function createWindow() {
  const win = new BrowserWindow({
    icon: path.join(__dirname, '..', 'build', 'icon.ico'),
    width: 1360,
    height: 900,
    minWidth: 960,
    minHeight: 640,
    autoHideMenuBar: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  const localOrigin = `http://127.0.0.1:${FRONTEND_PORT}`;
  const isLocalOrigin = (url) => {
    try {
      return new URL(url).origin === localOrigin;
    } catch {
      return false;
    }
  };
  win.webContents.setWindowOpenHandler(({ url }) => ({
    action: isLocalOrigin(url) ? 'allow' : 'deny',
  }));
  win.webContents.on('will-navigate', (event, url) => {
    if (!isLocalOrigin(url)) event.preventDefault();
  });
  win.loadURL(`${localOrigin}/`);
}

app.whenReady().then(async () => {
  try {
    await startBackend();
    await startFrontendServer();
    startupComplete = true;
    createWindow();
  } catch (error) {
    console.error('WPS desktop startup failed.', error);
    await dialog.showMessageBox({
      type: 'error',
      title: 'WPS Employee Performance Tracker',
      message: 'The application could not start.',
      detail: error instanceof Error ? error.message : String(error),
    });
    app.quit();
  }

  app.on('activate', () => {
    if (startupComplete && BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  frontendServer?.close();
  backendProcess?.kill();
  backendLog?.end();
});
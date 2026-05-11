const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

function createWindow(){
  const win = new BrowserWindow({
    width: 900, height: 700,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });
  win.loadFile(path.join(__dirname, 'index.html'));
}

ipcMain.handle('transcribe', (ev, {input, output, model, language}) => {
  return new Promise((resolve, reject) => {
    const scriptPath = path.join(__dirname, '..', 'python', 'transcribe_cli.py');
    const args = ['--input', input, '--output', output, '--model', model];
    if (language) args.push('--language', language);
    
    global.transcribeProcess = spawn('python', [scriptPath, ...args], { cwd: path.join(__dirname, '..', 'python') });

    global.transcribeProcess.stdout.on('data', (data) => {
      try {
        const msg = JSON.parse(data.toString());
        ev.sender.send('transcribe-progress', msg);
      } catch (e) {
        ev.sender.send('transcribe-log', data.toString());
      }
    });

    global.transcribeProcess.stderr.on('data', (d) => ev.sender.send('transcribe-error', d.toString()));

    global.transcribeProcess.on('close', (code) => {
      global.transcribeProcess = null;
      if (code === 0) resolve({ok:true});
      else if (code === null || code === 1) reject(new Error('Transcription cancelled or failed'));
      else reject(new Error('process exited ' + code));
    });
  });
});

ipcMain.handle('cancel-transcribe', () => {
  if (global.transcribeProcess) {
    global.transcribeProcess.kill();
    global.transcribeProcess = null;
    return true;
  }
  return false;
});

ipcMain.handle('open-folder', async () => {
  try {
    const res = await dialog.showOpenDialog({ properties: ['openDirectory'] });
    if (res.canceled || !res.filePaths || res.filePaths.length === 0) return null;
    return res.filePaths[0];
  } catch (e) {
    return null;
  }
});

app.whenReady().then(createWindow);

// Quit app when all windows are closed (except on macOS)
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

// Re-create window when app is activated (macOS)
app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow();
  }
});

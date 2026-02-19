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
  win.loadFile(path.join(__dirname, '..', 'ui', 'index.html'));
}

ipcMain.handle('transcribe', (ev, {input, output, model}) => {
  return new Promise((resolve, reject) => {
    const scriptPath = path.join(__dirname, '..', 'python', 'transcribe_cli.py');
    const py = spawn('python', [scriptPath, '--input', input, '--output', output, '--model', model], { cwd: path.join(__dirname, '..', 'python') });

    py.stdout.on('data', (data) => {
      try {
        const msg = JSON.parse(data.toString());
        ev.sender.send('transcribe-progress', msg);
      } catch (e) {
        ev.sender.send('transcribe-log', data.toString());
      }
    });

    py.stderr.on('data', (d) => ev.sender.send('transcribe-error', d.toString()));

    py.on('close', (code) => {
      if (code === 0) resolve({ok:true});
      else reject(new Error('process exited ' + code));
    });
  });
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

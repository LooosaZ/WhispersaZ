const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');

// Helper function to get Python script path - works in dev and production
function getPythonScriptPath(scriptName) {
  // In production, the asar is unpacked and Python files are extracted
  // In development, they're in main/python relative to app root
  // Janky workaround this needs to be fixed eventually
  const possiblePaths = [
    // Production (asar unpacked)
    path.join(process.resourcesPath, 'app.asar.unpacked', 'main', 'python', `${scriptName}.py`),
    // Production (alternative path)
    path.join(app.getAppPath(), 'main', 'python', `${scriptName}.py`),
    // Development
    path.join(__dirname, '..', 'python', `${scriptName}.py`),
  ];
  
  for (const p of possiblePaths) {
    if (fs.existsSync(p)) {
      console.log(`Found Python script at: ${p}`);
      return p;
    }
  }
  
  console.warn(`Python script ${scriptName}.py not found in:`);
  possiblePaths.forEach(p => console.warn(`  - ${p}`));
  return possiblePaths[1]; // Return the most likely production path
}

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
    const scriptPath = getPythonScriptPath('transcribe_cli');
    const args = [scriptPath, '--input', input, '--output', output, '--model', model];
    if (language) args.push('--language', language);
    
    global.transcribeProcess = spawn('python', args, { 
      stdio: ['ignore', 'pipe', 'pipe']
    });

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

// Image processing IPC handlers
ipcMain.handle('process-images', (ev, {operation, input, output, watermark, text, position, opacity, fontSize, color, width, height, maintainAspect, cropType, batch}) => {
  return new Promise((resolve, reject) => {
    const scriptPath = getPythonScriptPath('image_cli');
    const args = [scriptPath, '--operation', operation, '--input', input, '--output', output];
    
    if (watermark) args.push('--watermark', watermark);
    if (text) args.push('--text', text);
    if (position) args.push('--position', position);
    if (opacity !== undefined) args.push('--opacity', opacity.toString());
    if (fontSize) args.push('--font-size', fontSize.toString());
    if (color) args.push('--color', color);
    if (width) args.push('--width', width.toString());
    if (height) args.push('--height', height.toString());
    if (maintainAspect !== undefined) args.push('--maintain-aspect', maintainAspect.toString());
    if (cropType) args.push('--crop-type', cropType);
    if (batch) args.push('--batch', 'True');
    
    global.imageProcess = spawn('python', args, {
      stdio: ['ignore', 'pipe', 'pipe']
    });

    global.imageProcess.stdout.on('data', (data) => {
      try {
        const msg = JSON.parse(data.toString());
        ev.sender.send('image-progress', msg);
      } catch (e) {
        ev.sender.send('image-log', data.toString());
      }
    });

    global.imageProcess.stderr.on('data', (d) => ev.sender.send('image-error', d.toString()));

    global.imageProcess.on('close', (code) => {
      global.imageProcess = null;
      if (code === 0) resolve({ok:true});
      else if (code === null || code === 1) reject(new Error('Image processing cancelled or failed'));
      else reject(new Error('process exited ' + code));
    });
  });
});

ipcMain.handle('browse-file', async (options) => {
  try {
    const dialogOptions = {
      properties: ['openFile']
    };
    if (options && options.accept) {
      const filters = {
        'image': {name: 'Images', extensions: ['jpg', 'jpeg', 'png', 'gif', 'webp']},
        'png': {name: 'PNG Images', extensions: ['png']}
      };
      if (filters[options.accept]) {
        dialogOptions.filters = [filters[options.accept]];
      }
    }
    const res = await dialog.showOpenDialog(dialogOptions);
    if (res.canceled || !res.filePaths || res.filePaths.length === 0) return null;
    return res.filePaths[0];
  } catch (e) {
    return null;
  }
});

ipcMain.handle('browse-folder', async () => {
  try {
    const res = await dialog.showOpenDialog({ properties: ['openDirectory'] });
    if (res.canceled || !res.filePaths || res.filePaths.length === 0) return null;
    return res.filePaths[0];
  } catch (e) {
    return null;
  }
});

ipcMain.handle('cancel-image-process', () => {
  if (global.imageProcess) {
    global.imageProcess.kill();
    global.imageProcess = null;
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

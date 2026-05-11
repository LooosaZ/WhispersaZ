const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  transcribe: (opts) => ipcRenderer.invoke('transcribe', opts),
  openFolder: () => ipcRenderer.invoke('open-folder'),
  cancelTranscribe: () => ipcRenderer.invoke('cancel-transcribe'),
  onProgress: (cb) => ipcRenderer.on('transcribe-progress', (_, msg) => cb(msg)),
  onLog: (cb) => ipcRenderer.on('transcribe-log', (_, msg) => cb(msg)),
  onError: (cb) => ipcRenderer.on('transcribe-error', (_, msg) => cb(msg))
});

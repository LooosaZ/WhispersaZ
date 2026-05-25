const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  // Transcribe API
  transcribe: (opts) => ipcRenderer.invoke('transcribe', opts),
  openFolder: () => ipcRenderer.invoke('open-folder'),
  cancelTranscribe: () => ipcRenderer.invoke('cancel-transcribe'),
  
  // Image API
  processImages: (opts) => ipcRenderer.invoke('process-images', opts),
  browseFile: (options) => ipcRenderer.invoke('browse-file', options),
  browseFolder: () => ipcRenderer.invoke('browse-folder'),
  cancelImageProcess: () => ipcRenderer.invoke('cancel-image-process'),
  
  // Event listeners
  onProgress: (cb) => ipcRenderer.on('transcribe-progress', (_, msg) => cb(msg)),
  onLog: (cb) => ipcRenderer.on('transcribe-log', (_, msg) => cb(msg)),
  onError: (cb) => ipcRenderer.on('transcribe-error', (_, msg) => cb(msg)),
  
  onImageProgress: (cb) => ipcRenderer.on('image-progress', (_, msg) => cb(msg)),
  onImageLog: (cb) => ipcRenderer.on('image-log', (_, msg) => cb(msg)),
  onImageError: (cb) => ipcRenderer.on('image-error', (_, msg) => cb(msg))
});

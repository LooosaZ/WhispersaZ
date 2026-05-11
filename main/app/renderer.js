// Renderer script: handles UI, calls the exposed API from preload.js
const inputFile = document.getElementById('inputFile');
const browseInput = document.getElementById('browseInput');
const inputPathField = document.getElementById('inputPath');
const outputFolder = document.getElementById('outputFolder');
const browseOutput = document.getElementById('browseOutput');
const outputPicker = document.getElementById('outputPicker');
const languageSelect = document.getElementById('languageSelect');
const modelSelect = document.getElementById('modelSelect');
const startBtn = document.getElementById('startBtn');
const cancelBtn = document.getElementById('cancelBtn');
const log = document.getElementById('log');
const progressBar = document.getElementById('progressBar');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');

let transcriptionStartTime = null;
let totalChunks = 0;

function appendLog(msg) {
  log.textContent += msg + '\n';
  log.scrollTop = log.scrollHeight;
}

// Browse output folder (native or fallback)
browseOutput.addEventListener('click', async () => {
  if (window.api && window.api.openFolder) {
    try {
      const folder = await window.api.openFolder();
      if (folder) outputFolder.value = folder;
      return;
    } catch (e) {
    }
  }
  outputPicker.click();
});
outputPicker.addEventListener('change', (ev) => {
  if (ev.target.files && ev.target.files.length) {
    const p = ev.target.files[0].path;
    const normalized = p.replace(/\\/g, '/');
    const idx = normalized.lastIndexOf('/');
    const dir = idx !== -1 ? normalized.substring(0, idx) : p;
    outputFolder.value = dir;
  }
});

if (browseInput) {
  browseInput.addEventListener('click', () => inputFile.click());
}

if (inputFile) {
  inputFile.addEventListener('change', (ev) => {
    if (ev.target.files && ev.target.files.length) {
      const p = ev.target.files[0].path;
      inputPathField.value = p;
    }
  });
}

if (window.api && window.api.onProgress) {
  window.api.onProgress((msg) => {
    if (msg.type === 'progress') {
      totalChunks = msg.total;
      const percent = Math.round((msg.done / Math.max(1, msg.total)) * 100);
      if (progressBar) progressBar.style.display = 'flex';
      if (progressFill) progressFill.style.width = percent + '%';
      
      // Calculate ETA
      const now = Date.now();
      if (transcriptionStartTime) {
        const elapsed = (now - transcriptionStartTime) / 1000;
        const timePerChunk = elapsed / msg.done;
        const remainingChunks = msg.total - msg.done;
        const estimatedSeconds = Math.ceil(remainingChunks * timePerChunk);
        const minutes = Math.floor(estimatedSeconds / 60);
        const seconds = estimatedSeconds % 60;
        const etaText = minutes > 0 ? `${minutes}m ${seconds}s` : `${seconds}s`;
        if (progressText) progressText.textContent = `${percent}% (ETA: ${etaText})`;
        appendLog(`Progress: ${msg.done}/${msg.total} - ${timePerChunk.toFixed(1)}s per chunk - ETA: ${etaText}`);
      } else {
        if (progressText) progressText.textContent = percent + '%';
        appendLog(`Progress: ${msg.done}/${msg.total}`);
      }
    } else if (msg.type === 'warning') {
      appendLog(`WARNING: ${msg.message}`);
    } else {
      appendLog(JSON.stringify(msg));
    }
  });
}

// Cancel button handler
cancelBtn.addEventListener('click', async () => {
  if (window.api && window.api.cancelTranscribe) {
    appendLog('Cancelling transcription...');
    await window.api.cancelTranscribe();
    cancelBtn.style.display = 'none';
  }
});

startBtn.addEventListener('click', async () => {
  // Input validation
  if (!inputFile.files || !inputFile.files.length) { 
    appendLog('ERROR: Please select an input audio file');
    return; 
  }
  
  if (!outputFolder.value || !outputFolder.value.trim()) { 
    appendLog('ERROR: Please select an output folder');
    return; 
  }
  
  const inputPath = inputFile.files[0].path;
  const out = outputFolder.value.trim();
  const model = modelSelect.value || 'medium';
  const language = languageSelect.value || 'pt';
  
  // Check file size (warn if > 500MB)
  const fileSizeMB = inputFile.files[0].size / (1024 * 1024);
  if (fileSizeMB > 500) {
    appendLog(`WARNING: Large file (${fileSizeMB.toFixed(0)}MB). Processing may take a long time.`);
  }

  startBtn.disabled = true;
  cancelBtn.style.display = 'inline-block';
  transcriptionStartTime = Date.now();
  totalChunks = 0;
  appendLog(`Starting transcription: ${inputPath} -> ${out} (model=${model}, language=${language})`);

  if (progressBar) progressBar.style.display = 'flex';
  if (progressFill) progressFill.style.width = '0%';
  if (progressText) progressText.textContent = '0%';

  if (window.api && window.api.onLog) window.api.onLog((m) => appendLog(m));
  if (window.api && window.api.onError) window.api.onError((m) => appendLog('ERROR: ' + m));

  try {
    await window.api.transcribe({ input: inputPath, output: out, model, language });
    const totalSeconds = Math.round((Date.now() - transcriptionStartTime) / 1000);
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    appendLog(`Transcription process finished successfully! Total time: ${minutes}m ${seconds}s`);
    if (progressBar) setTimeout(() => { progressBar.style.display = 'none'; }, 800);
  } catch (e) {
    appendLog('ERROR - Transcription failed: ' + e.message);
  } finally {
    startBtn.disabled = false;
    cancelBtn.style.display = 'none';
    transcriptionStartTime = null;
  }
});

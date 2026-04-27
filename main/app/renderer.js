// Renderer script: handles UI, calls the exposed API from preload.js
const inputFile = document.getElementById('inputFile');
const browseInput = document.getElementById('browseInput');
const inputPathField = document.getElementById('inputPath');
const outputFolder = document.getElementById('outputFolder');
const browseOutput = document.getElementById('browseOutput');
const outputPicker = document.getElementById('outputPicker');
const modelSelect = document.getElementById('modelSelect');
const startBtn = document.getElementById('startBtn');
const log = document.getElementById('log');
const progressBar = document.getElementById('progressBar');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');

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
      const percent = Math.round((msg.done / Math.max(1, msg.total)) * 100);
      if (progressBar) progressBar.style.display = 'flex';
      if (progressFill) progressFill.style.width = percent + '%';
      if (progressText) progressText.textContent = percent + '%';
      appendLog(`Progress: ${msg.done}/${msg.total}`);
    } else {
      appendLog(JSON.stringify(msg));
    }
  });
}

startBtn.addEventListener('click', async () => {
  if (!inputFile.files.length) { appendLog('Please choose an input audio file'); return; }
  const inputPath = inputFile.files[0].path;
  const out = outputFolder.value || '.';
  const model = modelSelect.value || 'medium';

  startBtn.disabled = true;
  appendLog(`Starting transcription: ${inputPath} -> ${out} (model=${model})`);

  if (progressBar) progressBar.style.display = 'flex';
  if (progressFill) progressFill.style.width = '0%';
  if (progressText) progressText.textContent = '0%';

  if (window.api && window.api.onLog) window.api.onLog((m) => appendLog(m));
  if (window.api && window.api.onError) window.api.onError((m) => appendLog('ERROR: ' + m));

  try {
    await window.api.transcribe({ input: inputPath, output: out, model });
    appendLog('Transcription process finished');
    if (progressBar) setTimeout(() => { progressBar.style.display = 'none'; }, 800);
  } catch (e) {
    appendLog('Transcription failed: ' + e.message);
  } finally {
    startBtn.disabled = false;
  }
});

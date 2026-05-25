// ==================== TAB SWITCHING ====================
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const tabName = btn.getAttribute('data-tab');
    
    document.querySelectorAll('.tab-content').forEach(content => {
      content.classList.remove('active');
    });
    
    document.querySelectorAll('.tab-btn').forEach(b => {
      b.classList.remove('active');
    });
    
    document.getElementById(tabName).classList.add('active');
    btn.classList.add('active');
  });
});

// ==================== TRANSCRIBE SECTION ====================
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

// ==================== IMAGE TOOLS SECTION ====================

// Image Log Function
const imgLog = document.getElementById('imgLog');
function appendImageLog(msg) {
  if (imgLog) {
    imgLog.textContent += msg + '\n';
    imgLog.scrollTop = imgLog.scrollHeight;
  }
}

// Image Progress Bar
const imgProgressBar = document.getElementById('imgProgressBar');
const imgProgressFill = document.getElementById('imgProgressFill');
const imgProgressText = document.getElementById('imgProgressText');

function updateImageProgress(current, total) {
  if (imgProgressBar && imgProgressFill && imgProgressText) {
    const percent = total > 0 ? Math.round((current / total) * 100) : 0;
    imgProgressFill.style.width = percent + '%';
    imgProgressText.textContent = percent + '%';
  }
}

// Image Event Listeners
if (window.api && window.api.onImageProgress) {
  window.api.onImageProgress((msg) => {
    if (msg.type === 'progress') {
      updateImageProgress(msg.current, msg.total);
      appendImageLog(`Progress: ${msg.current}/${msg.total}${msg.skipped ? ` (skipped: ${msg.skipped})` : ''}`);
    } else if (msg.type === 'done') {
      updateImageProgress(msg.count || 1, msg.count || 1);
      appendImageLog(`✓ Done! Processed ${msg.count || 1} image(s)${msg.skipped ? ` (skipped: ${msg.skipped})` : ''}`);
      if (imgProgressBar) {
        setTimeout(() => { imgProgressBar.style.display = 'none'; }, 1000);
      }
    } else if (msg.type === 'error') {
      appendImageLog(`ERROR: ${msg.message}`);
    }
  });
}

if (window.api && window.api.onImageLog) {
  window.api.onImageLog((msg) => appendImageLog(msg));
}

if (window.api && window.api.onImageError) {
  window.api.onImageError((msg) => appendImageLog('ERROR: ' + msg));
}

function setupDragDrop(inputElement, fileInput, isBatch = false) {
  if (!inputElement || !fileInput) return;
  
  inputElement.addEventListener('dragover', (e) => {
    e.preventDefault();
    inputElement.style.borderColor = 'var(--accent)';
    inputElement.style.backgroundColor = 'rgba(255, 121, 69, 0.1)';
  });
  
  inputElement.addEventListener('dragleave', () => {
    inputElement.style.borderColor = 'var(--input-border)';
    inputElement.style.backgroundColor = 'transparent';
  });
  
  inputElement.addEventListener('drop', async (e) => {
    e.preventDefault();
    inputElement.style.borderColor = 'var(--input-border)';
    inputElement.style.backgroundColor = 'transparent';
    
    if (isBatch && window.api && window.api.browseFolder) {
      appendImageLog('Batch mode: Please use the Browse button to select a folder');
    } else if (e.dataTransfer.files && e.dataTransfer.files.length) {
      inputElement.value = e.dataTransfer.files[0].name;
      fileInput.files = e.dataTransfer.files;
    }
  });
}

const imgWatermarkInput = document.getElementById('imgWatermarkInput');
const imgWatermarkBrowse = document.getElementById('imgWatermarkBrowse');
const imgWatermarkFile = document.getElementById('imgWatermarkFile');
const imgWatermarkPng = document.getElementById('imgWatermarkPng');
const imgWatermarkPngBrowse = document.getElementById('imgWatermarkPngBrowse');
const imgWatermarkPngFile = document.getElementById('imgWatermarkPngFile');
const imgWatermarkPos = document.getElementById('imgWatermarkPos');
const imgWatermarkOpacity = document.getElementById('imgWatermarkOpacity');
const imgWatermarkOpacityVal = document.getElementById('imgWatermarkOpacityVal');
const imgWatermarkBatch = document.getElementById('imgWatermarkBatch');
const imgWatermarkApply = document.getElementById('imgWatermarkApply');
const imgWatermarkCancel = document.getElementById('imgWatermarkCancel');

let imgWatermarkBatchMode = false;
let imgWatermarkFolderPath = null;

if (imgWatermarkBrowse) {
  imgWatermarkBrowse.addEventListener('click', async () => {
    if (imgWatermarkBatchMode) {
      const folder = await window.api.browseFolder();
      if (folder) {
        imgWatermarkFolderPath = folder;
        imgWatermarkInput.value = folder;
      }
    } else {
      imgWatermarkFile.click();
    }
  });
}

if (imgWatermarkBatch) {
  imgWatermarkBatch.addEventListener('change', () => {
    imgWatermarkBatchMode = imgWatermarkBatch.checked;
    imgWatermarkFile.webkitdirectory = imgWatermarkBatchMode;
    imgWatermarkInput.placeholder = imgWatermarkBatchMode ? 'No folder selected' : 'No image selected';
    imgWatermarkInput.value = '';
    imgWatermarkFolderPath = null;
  });
}

if (imgWatermarkFile) {
  imgWatermarkFile.addEventListener('change', (ev) => {
    if (ev.target.files && ev.target.files.length) {
      imgWatermarkInput.value = imgWatermarkBatchMode ? 'Folder selected' : ev.target.files[0].name;
      if (imgWatermarkBatchMode && ev.target.files[0].webkitRelativePath) {
        const path = ev.target.files[0].webkitRelativePath.split('/')[0];
        imgWatermarkFolderPath = path;
      }
    }
  });
}

setupDragDrop(imgWatermarkInput, imgWatermarkFile);

if (imgWatermarkPngBrowse) {
  imgWatermarkPngBrowse.addEventListener('click', () => imgWatermarkPngFile.click());
}
if (imgWatermarkPngFile) {
  imgWatermarkPngFile.addEventListener('change', (ev) => {
    if (ev.target.files && ev.target.files.length) {
      imgWatermarkPng.value = ev.target.files[0].name;
    }
  });
}

setupDragDrop(imgWatermarkPng, imgWatermarkPngFile);

if (imgWatermarkOpacity) {
  imgWatermarkOpacity.addEventListener('change', (ev) => {
    if (imgWatermarkOpacityVal) {
      imgWatermarkOpacityVal.textContent = ev.target.value + '%';
    }
  });
}

if (imgWatermarkApply) {
  imgWatermarkApply.addEventListener('click', async () => {
    if (!imgWatermarkPngFile.files || !imgWatermarkPngFile.files.length) {
      appendImageLog('ERROR: Please select a watermark PNG');
      return;
    }
    
    let inputPath;
    if (imgWatermarkBatchMode) {
      if (!imgWatermarkFolderPath) {
        appendImageLog('ERROR: Please select an input folder');
        return;
      }
      inputPath = imgWatermarkFolderPath;
    } else {
      if (!imgWatermarkFile.files || !imgWatermarkFile.files.length) {
        appendImageLog('ERROR: Please select an input image');
        return;
      }
      inputPath = imgWatermarkFile.files[0].path;
    }
    
    const watermarkPath = imgWatermarkPngFile.files[0].path;
    const outputFolder = await window.api.browseFolder();
    if (!outputFolder) {
      appendImageLog('ERROR: Please select an output folder');
      return;
    }
    
    imgWatermarkApply.disabled = true;
    imgWatermarkCancel.style.display = 'inline-block';
    if (imgProgressBar) imgProgressBar.style.display = 'flex';
    imgLog.textContent = '';
    appendImageLog(`${imgWatermarkBatchMode ? 'Batch w' : 'W'}atermarking images...`);
    
    try {
      await window.api.processImages({
        operation: 'watermark_image',
        input: inputPath,
        output: outputFolder,
        watermark: watermarkPath,
        position: imgWatermarkPos.value,
        opacity: parseInt(imgWatermarkOpacity.value),
        batch: imgWatermarkBatchMode
      });
    } catch (e) {
      appendImageLog('ERROR: ' + e.message);
    } finally {
      imgWatermarkApply.disabled = false;
      imgWatermarkCancel.style.display = 'none';
    }
  });
}

if (imgWatermarkCancel) {
  imgWatermarkCancel.addEventListener('click', async () => {
    appendImageLog('Cancelling operation...');
    await window.api.cancelImageProcess();
    imgWatermarkCancel.style.display = 'none';
    imgWatermarkApply.disabled = false;
  });
}

const textWatermarkInput = document.getElementById('textWatermarkInput');
const textWatermarkBrowse = document.getElementById('textWatermarkBrowse');
const textWatermarkFile = document.getElementById('textWatermarkFile');
const textWatermarkText = document.getElementById('textWatermarkText');
const textWatermarkSize = document.getElementById('textWatermarkSize');
const textWatermarkSizeVal = document.getElementById('textWatermarkSizeVal');
const textWatermarkOpacity = document.getElementById('textWatermarkOpacity');
const textWatermarkOpacityVal = document.getElementById('textWatermarkOpacityVal');
const textWatermarkPos = document.getElementById('textWatermarkPos');
const textWatermarkColor = document.getElementById('textWatermarkColor');
const textWatermarkBatch = document.getElementById('textWatermarkBatch');
const textWatermarkApply = document.getElementById('textWatermarkApply');
const textWatermarkCancel = document.getElementById('textWatermarkCancel');

let textWatermarkBatchMode = false;
let textWatermarkFolderPath = null;

if (textWatermarkBrowse) {
  textWatermarkBrowse.addEventListener('click', async () => {
    if (textWatermarkBatchMode) {
      const folder = await window.api.browseFolder();
      if (folder) {
        textWatermarkFolderPath = folder;
        textWatermarkInput.value = folder;
      }
    } else {
      textWatermarkFile.click();
    }
  });
}

if (textWatermarkBatch) {
  textWatermarkBatch.addEventListener('change', () => {
    textWatermarkBatchMode = textWatermarkBatch.checked;
    textWatermarkFile.webkitdirectory = textWatermarkBatchMode;
    textWatermarkInput.placeholder = textWatermarkBatchMode ? 'No folder selected' : 'No image selected';
    textWatermarkInput.value = '';
    textWatermarkFolderPath = null;
  });
}

if (textWatermarkFile) {
  textWatermarkFile.addEventListener('change', (ev) => {
    if (ev.target.files && ev.target.files.length) {
      textWatermarkInput.value = textWatermarkBatchMode ? 'Folder selected' : ev.target.files[0].name;
      if (textWatermarkBatchMode && ev.target.files[0].webkitRelativePath) {
        const path = ev.target.files[0].webkitRelativePath.split('/')[0];
        textWatermarkFolderPath = path;
      }
    }
  });
}

setupDragDrop(textWatermarkInput, textWatermarkFile);

if (textWatermarkSize) {
  textWatermarkSize.addEventListener('change', (ev) => {
    if (textWatermarkSizeVal) {
      textWatermarkSizeVal.textContent = ev.target.value + 'px';
    }
  });
}

if (textWatermarkOpacity) {
  textWatermarkOpacity.addEventListener('change', (ev) => {
    if (textWatermarkOpacityVal) {
      textWatermarkOpacityVal.textContent = ev.target.value + '%';
    }
  });
}

if (textWatermarkApply) {
  textWatermarkApply.addEventListener('click', async () => {
    if (!textWatermarkText.value || !textWatermarkText.value.trim()) {
      appendImageLog('ERROR: Please enter watermark text');
      return;
    }
    
    let inputPath;
    if (textWatermarkBatchMode) {
      if (!textWatermarkFolderPath) {
        appendImageLog('ERROR: Please select an input folder');
        return;
      }
      inputPath = textWatermarkFolderPath;
    } else {
      if (!textWatermarkFile.files || !textWatermarkFile.files.length) {
        appendImageLog('ERROR: Please select an input image');
        return;
      }
      inputPath = textWatermarkFile.files[0].path;
    }
    
    const outputFolder = await window.api.browseFolder();
    if (!outputFolder) {
      appendImageLog('ERROR: Please select an output folder');
      return;
    }
    
    textWatermarkApply.disabled = true;
    textWatermarkCancel.style.display = 'inline-block';
    if (imgProgressBar) imgProgressBar.style.display = 'flex';
    imgLog.textContent = '';
    appendImageLog(`${textWatermarkBatchMode ? 'Batch a' : 'A'}pplying text watermark...`);
    
    try {
      await window.api.processImages({
        operation: 'watermark_text',
        input: inputPath,
        output: outputFolder,
        text: textWatermarkText.value,
        position: textWatermarkPos.value,
        fontSize: parseInt(textWatermarkSize.value),
        opacity: parseInt(textWatermarkOpacity.value),
        color: textWatermarkColor.value,
        batch: textWatermarkBatchMode
      });
    } catch (e) {
      appendImageLog('ERROR: ' + e.message);
    } finally {
      textWatermarkApply.disabled = false;
      textWatermarkCancel.style.display = 'none';
    }
  });
}

if (textWatermarkCancel) {
  textWatermarkCancel.addEventListener('click', async () => {
    appendImageLog('Cancelling operation...');
    await window.api.cancelImageProcess();
    textWatermarkCancel.style.display = 'none';
    textWatermarkApply.disabled = false;
  });
}

const resizeInput = document.getElementById('resizeInput');
const resizeBrowse = document.getElementById('resizeBrowse');
const resizeFile = document.getElementById('resizeFile');
const resizeOutput = document.getElementById('resizeOutput');
const resizeOutputBrowse = document.getElementById('resizeOutputBrowse');
const resizeWidth = document.getElementById('resizeWidth');
const resizeHeight = document.getElementById('resizeHeight');
const resizeMaintainAspect = document.getElementById('resizeMaintainAspect');
const resizeBatch = document.getElementById('resizeBatch');
const resizeApply = document.getElementById('resizeApply');
const resizeCancel = document.getElementById('resizeCancel');

let resizeBatchMode = false;
let resizeFolderPath = null;

if (resizeBrowse) {
  resizeBrowse.addEventListener('click', async () => {
    if (resizeBatchMode) {
      const folder = await window.api.browseFolder();
      if (folder) {
        resizeFolderPath = folder;
        resizeInput.value = folder;
      }
    } else {
      resizeFile.click();
    }
  });
}

if (resizeBatch) {
  resizeBatch.addEventListener('change', () => {
    resizeBatchMode = resizeBatch.checked;
    resizeFile.webkitdirectory = resizeBatchMode;
    resizeInput.placeholder = resizeBatchMode ? 'No folder selected' : 'No file selected';
    resizeInput.value = '';
    resizeFolderPath = null;
  });
}

if (resizeFile) {
  resizeFile.addEventListener('change', (ev) => {
    if (ev.target.files && ev.target.files.length) {
      resizeInput.value = resizeBatchMode ? 'Folder selected' : ev.target.files[0].name;
      if (resizeBatchMode && ev.target.files[0].webkitRelativePath) {
        const path = ev.target.files[0].webkitRelativePath.split('/')[0];
        resizeFolderPath = path;
      }
    }
  });
}

setupDragDrop(resizeInput, resizeFile);

if (resizeOutputBrowse) {
  resizeOutputBrowse.addEventListener('click', async () => {
    const folder = await window.api.browseFolder();
    if (folder) resizeOutput.value = folder;
  });
}

if (resizeApply) {
  resizeApply.addEventListener('click', async () => {
    if (!resizeOutput.value || !resizeOutput.value.trim()) {
      appendImageLog('ERROR: Please select output folder');
      return;
    }
    if (!resizeWidth.value || !resizeHeight.value) {
      appendImageLog('ERROR: Please enter width and height');
      return;
    }
    
    let inputPath;
    if (resizeBatchMode) {
      if (!resizeFolderPath) {
        appendImageLog('ERROR: Please select an input folder');
        return;
      }
      inputPath = resizeFolderPath;
    } else {
      if (!resizeFile.files || !resizeFile.files.length) {
        appendImageLog('ERROR: Please select an input image');
        return;
      }
      inputPath = resizeFile.files[0].path;
    }
    
    resizeApply.disabled = true;
    resizeCancel.style.display = 'inline-block';
    if (imgProgressBar) imgProgressBar.style.display = 'flex';
    imgLog.textContent = '';
    appendImageLog(`${resizeBatchMode ? 'Batch r' : 'R'}esizing images...`);
    
    try {
      await window.api.processImages({
        operation: 'resize',
        input: inputPath,
        output: resizeOutput.value,
        width: parseInt(resizeWidth.value),
        height: parseInt(resizeHeight.value),
        maintainAspect: resizeMaintainAspect.checked,
        batch: resizeBatchMode
      });
    } catch (e) {
      appendImageLog('ERROR: ' + e.message);
    } finally {
      resizeApply.disabled = false;
      resizeCancel.style.display = 'none';
    }
  });
}

if (resizeCancel) {
  resizeCancel.addEventListener('click', async () => {
    appendImageLog('Cancelling operation...');
    await window.api.cancelImageProcess();
    resizeCancel.style.display = 'none';
    resizeApply.disabled = false;
  });
}

const cropInput = document.getElementById('cropInput');
const cropBrowse = document.getElementById('cropBrowse');
const cropOutput = document.getElementById('cropOutput');
const cropOutputBrowse = document.getElementById('cropOutputBrowse');
const cropType = document.getElementById('cropType');
const cropWidth = document.getElementById('cropWidth');
const cropHeight = document.getElementById('cropHeight');
const cropApply = document.getElementById('cropApply');
const cropCancel = document.getElementById('cropCancel');

if (cropBrowse) {
  cropBrowse.addEventListener('click', async () => {
    const folder = await window.api.browseFolder();
    if (folder) cropInput.value = folder;
  });
}

if (cropOutputBrowse) {
  cropOutputBrowse.addEventListener('click', async () => {
    const folder = await window.api.browseFolder();
    if (folder) cropOutput.value = folder;
  });
}

if (cropApply) {
  cropApply.addEventListener('click', async () => {
    if (!cropInput.value || !cropInput.value.trim()) {
      appendImageLog('ERROR: Please select input folder');
      return;
    }
    if (!cropOutput.value || !cropOutput.value.trim()) {
      appendImageLog('ERROR: Please select output folder');
      return;
    }
    if (!cropWidth.value || !cropHeight.value) {
      appendImageLog('ERROR: Please enter crop width and height');
      return;
    }
    
    cropApply.disabled = true;
    cropCancel.style.display = 'inline-block';
    if (imgProgressBar) imgProgressBar.style.display = 'flex';
    imgLog.textContent = '';
    appendImageLog(`Starting bulk crop...`);
    
    try {
      await window.api.processImages({
        operation: 'crop',
        input: cropInput.value,
        output: cropOutput.value,
        width: parseInt(cropWidth.value),
        height: parseInt(cropHeight.value),
        cropType: cropType.value
      });
    } catch (e) {
      appendImageLog('ERROR: ' + e.message);
    } finally {
      cropApply.disabled = false;
      cropCancel.style.display = 'none';
    }
  });
}

if (cropCancel) {
  cropCancel.addEventListener('click', async () => {
    appendImageLog('Cancelling operation...');
    await window.api.cancelImageProcess();
    cropCancel.style.display = 'none';
    cropApply.disabled = false;
  });
}

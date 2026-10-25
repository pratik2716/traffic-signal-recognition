/**
 * Frontend JavaScript for Traffic Signal Recognition Dashboard.
 * Handles file uploads, webcam streaming, gallery selection,
 * real-time ML inference rendering, and explainable feature visualizations.
 */

document.addEventListener('DOMContentLoaded', () => {
  // Elements
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('fileInput');
  const previewImg = document.getElementById('previewImg');
  const uploadPlaceholder = document.getElementById('uploadPlaceholder');
  const modelSelect = document.getElementById('modelSelect');

  // Result Elements
  const emptyState = document.getElementById('emptyState');
  const resultState = document.getElementById('resultState');
  const predictedClassElem = document.getElementById('predictedClass');
  const predictedHindiName = document.getElementById('predictedHindiName');
  const confidenceBadge = document.getElementById('confidenceBadge');
  const badgeIrc = document.getElementById('badgeIrc');
  const badgeMva = document.getElementById('badgeMva');
  const badgePenalty = document.getElementById('badgePenalty');
  const btnOpenSignModal = document.getElementById('btnOpenSignModal');
  const actionHud = document.getElementById('actionHud');
  const actionText = document.getElementById('actionText');
  const actionDesc = document.getElementById('actionDesc');
  const latencyBadge = document.getElementById('latencyBadge');
  const topProbContainer = document.getElementById('topProbContainer');

  // Modal Elements (Indian Road Sign Law & Driver Guidelines)
  const signDetailModalElem = document.getElementById('signDetailModal');
  const modalSignTitle = document.getElementById('modalSignTitle');
  const modalHindiTitle = document.getElementById('modalHindiTitle');
  const modalSignImage = document.getElementById('modalSignImage');
  const modalCategoryBadge = document.getElementById('modalCategoryBadge');
  const modalMeaning = document.getElementById('modalMeaning');
  const modalAction = document.getElementById('modalAction');
  const modalMva = document.getElementById('modalMva');
  const modalPenalty = document.getElementById('modalPenalty');
  const modalIrc = document.getElementById('modalIrc');
  const modalShape = document.getElementById('modalShape');

  let currentPredictionData = null;
  let signModalInstance = null;
  if (signDetailModalElem && typeof bootstrap !== 'undefined') {
    signModalInstance = bootstrap.Modal.getOrCreateInstance(signDetailModalElem);
  }

  // Visualization Elements
  const visPreprocessed = document.getElementById('visPreprocessed');
  const visHog = document.getElementById('visHog');
  const visEdges = document.getElementById('visEdges');
  const featureDimBadge = document.getElementById('featureDimBadge');

  // Webcam & Video Elements
  const videoElem = document.getElementById('webcamVideo');
  const captureBtn = document.getElementById('captureBtn');
  const switchCamBtn = document.getElementById('switchCamBtn');
  const autoScanToggle = document.getElementById('autoScanToggle');
  const canvasElem = document.getElementById('webcamCanvas');
  let webcamStream = null;
  let autoScanInterval = null;
  let currentFacingMode = 'environment'; // Default to rear camera on mobile

  // Dashcam Video Elements
  const dashcamVideo = document.getElementById('dashcamVideo');
  const scanVideoFrameBtn = document.getElementById('scanVideoFrameBtn');
  const autoVideoScanToggle = document.getElementById('autoVideoScanToggle');
  const dashcamCanvas = document.getElementById('dashcamCanvas');
  let autoVideoScanInterval = null;

  // ADAS Voice Alert Elements
  const voiceAlertToggle = document.getElementById('voiceAlertToggle');
  let lastSpokenClass = '';
  let lastSpokenTime = 0;

  // Junction Signal Widget Elements
  const widgetNsRed = document.getElementById('widgetNsRed');
  const widgetNsYellow = document.getElementById('widgetNsYellow');
  const widgetNsGreen = document.getElementById('widgetNsGreen');
  const widgetTimer = document.getElementById('widgetTimer');
  const widgetModeBadge = document.getElementById('widgetModeBadge');

  // -----------------------------------------------------------------
  // 1. FILE UPLOAD & DRAG-AND-DROP
  // -----------------------------------------------------------------

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());

    ['dragenter', 'dragover'].forEach(evt => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
      });
    });

    ['dragleave', 'drop'].forEach(evt => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        handleFileSelect(e.dataTransfer.files[0]);
      }
    });

    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) {
        handleFileSelect(e.target.files[0]);
      }
    });
  }

  function handleFileSelect(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      previewImg.classList.remove('d-none');
      uploadPlaceholder.classList.add('d-none');

      // Execute ML Prediction
      uploadAndPredict(file);
    };
    reader.readAsDataURL(file);
  }

  function uploadAndPredict(file) {
    showLoading();
    const formData = new FormData();
    formData.append('file', file);
    formData.append('model', modelSelect.value);
    formData.append('source', 'upload');

    fetch('/api/predict', {
      method: 'POST',
      body: formData
    })
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success') {
          renderPrediction(data.data);
        } else {
          showError(data.error || 'Prediction failed');
        }
      })
      .catch(err => {
        showError('Network error connecting to ML backend: ' + err.message);
      });
  }

  // -----------------------------------------------------------------
  // 2. ONE-CLICK GALLERY SAMPLES & SEARCH/FILTER
  // -----------------------------------------------------------------

  const sampleItems = document.querySelectorAll('.sample-item');
  const gallerySearchInput = document.getElementById('gallerySearchInput');
  const galleryFilterBtns = document.querySelectorAll('#galleryFilterPills .gallery-filter-btn');
  let activeGalleryCategory = 'all';

  function applyGalleryFilter() {
    const query = (gallerySearchInput ? gallerySearchInput.value : '').toLowerCase().trim();
    sampleItems.forEach(item => {
      const cat = (item.getAttribute('data-category') || '').toLowerCase();
      const disp = (item.getAttribute('data-display') || '').toLowerCase();
      const hindi = (item.getAttribute('data-hindi') || '').toLowerCase();
      const meaning = (item.getAttribute('data-meaning') || '').toLowerCase();
      const irc = (item.getAttribute('data-irc') || '').toLowerCase();
      const fullText = `${disp} ${hindi} ${cat} ${meaning} ${irc}`;

      const matchesCat = (activeGalleryCategory === 'all' || cat === activeGalleryCategory);
      const matchesSearch = (!query || fullText.includes(query));

      if (matchesCat && matchesSearch) {
        item.style.display = '';
      } else {
        item.style.display = 'none';
      }
    });
  }

  if (gallerySearchInput) {
    gallerySearchInput.addEventListener('input', applyGalleryFilter);
  }

  galleryFilterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      galleryFilterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeGalleryCategory = btn.getAttribute('data-filter') || 'all';
      applyGalleryFilter();
    });
  });

  // Modal display function
  function openSignModalWithData(data, imgSrc) {
    if (!data) return;
    if (modalSignTitle) modalSignTitle.textContent = data.display_name || 'Traffic Sign Guidelines';
    if (modalHindiTitle) modalHindiTitle.textContent = data.hindi_name ? `🇮🇳 ${data.hindi_name}` : '';
    if (modalSignImage) {
      if (imgSrc) {
        modalSignImage.src = imgSrc;
      } else if (data.filename) {
        modalSignImage.src = `/api/samples/${data.filename}`;
      } else if (previewImg && previewImg.src && !previewImg.classList.contains('d-none')) {
        modalSignImage.src = previewImg.src;
      }
    }
    if (modalCategoryBadge) {
      const cat = (data.category || 'regulatory').toLowerCase();
      modalCategoryBadge.textContent = cat.toUpperCase();
      modalCategoryBadge.className = 'badge text-uppercase';
      if (cat === 'mandatory') {
        modalCategoryBadge.classList.add('bg-danger');
      } else if (cat === 'cautionary') {
        modalCategoryBadge.classList.add('bg-warning', 'text-dark');
      } else if (cat === 'signal') {
        modalCategoryBadge.classList.add('bg-success');
      } else if (cat === 'road') {
        modalCategoryBadge.classList.add('bg-secondary');
      } else {
        modalCategoryBadge.classList.add('bg-primary');
      }
    }
    if (modalMeaning) modalMeaning.textContent = data.meaning || data.description || 'Essential traffic regulatory information.';
    if (modalAction) modalAction.textContent = data.action || 'PROCEED WITH CAUTION';
    if (modalMva) modalMva.textContent = data.mva_section || 'Sec 119 MVA 1988';
    if (modalPenalty) modalPenalty.textContent = data.penalty || 'Standard MVA Notification';
    if (modalIrc) modalIrc.textContent = data.irc_code || 'IRC:67-2012';
    if (modalShape) modalShape.textContent = data.shape || 'Standard Geometric Profile';

    if (signModalInstance) {
      signModalInstance.show();
    } else if (signDetailModalElem && typeof bootstrap !== 'undefined') {
      bootstrap.Modal.getOrCreateInstance(signDetailModalElem).show();
    }
  }

  if (btnOpenSignModal) {
    btnOpenSignModal.addEventListener('click', () => {
      if (currentPredictionData) {
        openSignModalWithData(currentPredictionData, previewImg ? previewImg.src : null);
      }
    });
  }

  sampleItems.forEach(item => {
    item.addEventListener('click', () => {
      const filename = item.getAttribute('data-filename');
      if (!filename) return;

      // Update preview
      previewImg.src = `/api/samples/${filename}`;
      previewImg.classList.remove('d-none');
      uploadPlaceholder.classList.add('d-none');

      // Pre-populate modal dataset
      currentPredictionData = {
        filename: filename,
        display_name: item.getAttribute('data-display'),
        hindi_name: item.getAttribute('data-hindi'),
        category: item.getAttribute('data-category'),
        action: item.getAttribute('data-action'),
        meaning: item.getAttribute('data-meaning'),
        penalty: item.getAttribute('data-penalty'),
        irc_code: item.getAttribute('data-irc'),
        mva_section: item.getAttribute('data-mva'),
        shape: item.getAttribute('data-shape')
      };

      showLoading();
      const formData = new FormData();
      formData.append('sample_name', filename);
      formData.append('model', modelSelect.value);
      formData.append('source', 'gallery');

      fetch('/api/predict', {
        method: 'POST',
        body: formData
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            renderPrediction(data.data);
          } else {
            showError(data.error || 'Sample prediction error');
          }
        })
        .catch(err => showError('Failed to evaluate sample: ' + err.message));
    });

    // Double click to view full guidelines immediately
    item.addEventListener('dblclick', (e) => {
      e.preventDefault();
      const filename = item.getAttribute('data-filename');
      const sampleData = {
        filename: filename,
        display_name: item.getAttribute('data-display'),
        hindi_name: item.getAttribute('data-hindi'),
        category: item.getAttribute('data-category'),
        action: item.getAttribute('data-action'),
        meaning: item.getAttribute('data-meaning'),
        penalty: item.getAttribute('data-penalty'),
        irc_code: item.getAttribute('data-irc'),
        mva_section: item.getAttribute('data-mva'),
        shape: item.getAttribute('data-shape')
      };
      openSignModalWithData(sampleData, `/api/samples/${filename}`);
    });
  });

  // Re-run prediction if model is switched
  if (modelSelect) {
    modelSelect.addEventListener('change', () => {
      if (previewImg.src && !previewImg.classList.contains('d-none')) {
        // Re-predict current image
        showLoading();
        const formData = new FormData();
        formData.append('image_url', previewImg.src);
        formData.append('model', modelSelect.value);
        // If file input has file, use it
        if (fileInput.files && fileInput.files[0]) {
          formData.append('file', fileInput.files[0]);
        } else {
          // Use base64 or source
          fetch(previewImg.src)
            .then(res => res.blob())
            .then(blob => {
              formData.append('file', blob, 'sample.jpg');
              return fetch('/api/predict', { method: 'POST', body: formData });
            })
            .then(res => res.json())
            .then(data => {
              if (data.status === 'success') renderPrediction(data.data);
            });
        }
      }
    });
  }

  // -----------------------------------------------------------------
  // 3. LIVE WEBCAM & CONTINUOUS SCANNING
  // -----------------------------------------------------------------

  const webcamTab = document.getElementById('pills-webcam-tab');
  if (webcamTab) {
    webcamTab.addEventListener('shown.bs.tab', () => {
      startWebcam();
    });
  }

  const uploadTab = document.getElementById('pills-upload-tab');
  if (uploadTab) {
    uploadTab.addEventListener('shown.bs.tab', () => {
      stopWebcam();
    });
  }

  function startWebcam() {
    stopWebcam();
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      const constraints = {
        video: {
          facingMode: currentFacingMode,
          width: { ideal: 480 },
          height: { ideal: 480 }
        }
      };

      navigator.mediaDevices.getUserMedia(constraints)
        .then(stream => {
          webcamStream = stream;
          videoElem.srcObject = stream;
          const notice = document.getElementById('webcamNotice');
          if (notice) notice.textContent = 'Camera active. Point at traffic signal or sign.';
        })
        .catch(err => {
          // Fallback to basic video without facingMode constraint if camera fails
          navigator.mediaDevices.getUserMedia({ video: true })
            .then(stream => {
              webcamStream = stream;
              videoElem.srcObject = stream;
            })
            .catch(subErr => {
              console.warn('Webcam access unavailable:', subErr);
              const notice = document.getElementById('webcamNotice');
              if (notice) notice.textContent = 'Camera unavailable. Upload a photo or select from gallery.';
            });
        });
    }
  }

  function stopWebcam() {
    if (webcamStream) {
      webcamStream.getTracks().forEach(track => track.stop());
      webcamStream = null;
    }
    if (autoScanInterval) {
      clearInterval(autoScanInterval);
      autoScanInterval = null;
      if (autoScanToggle) autoScanToggle.checked = false;
    }
  }

  if (switchCamBtn) {
    switchCamBtn.addEventListener('click', () => {
      currentFacingMode = (currentFacingMode === 'environment') ? 'user' : 'environment';
      startWebcam();
    });
  }

  if (captureBtn) {
    captureBtn.addEventListener('click', () => {
      captureAndPredict();
    });
  }

  if (autoScanToggle) {
    autoScanToggle.addEventListener('change', (e) => {
      if (e.target.checked) {
        autoScanInterval = setInterval(() => {
          captureAndPredict();
        }, 1400);
      } else {
        if (autoScanInterval) {
          clearInterval(autoScanInterval);
          autoScanInterval = null;
        }
      }
    });
  }

  function captureAndPredict() {
    if (!videoElem || videoElem.readyState < 2) return;

    const vw = videoElem.videoWidth || 320;
    const vh = videoElem.videoHeight || 240;

    // Scale to max 320 maintaining native camera aspect ratio
    const maxDimension = 320;
    const scale = Math.min(1.0, maxDimension / Math.max(vw, vh));
    canvasElem.width = Math.round(vw * scale);
    canvasElem.height = Math.round(vh * scale);

    const ctx = canvasElem.getContext('2d');
    ctx.drawImage(videoElem, 0, 0, canvasElem.width, canvasElem.height);
    const dataUrl = canvasElem.toDataURL('image/jpeg', 0.85);

    // Update main preview
    previewImg.src = dataUrl;
    previewImg.classList.remove('d-none');
    uploadPlaceholder.classList.add('d-none');

    fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image: dataUrl,
        model: modelSelect.value,
        source: 'webcam'
      })
    })
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success') {
          renderPrediction(data.data);
        }
      })
      .catch(err => console.error('Webcam scan error:', err));
  }

  // -----------------------------------------------------------------
  // 3B. DASHCAM VIDEO STREAM FRAME ANALYSIS
  // -----------------------------------------------------------------

  const videoTab = document.getElementById('pills-video-tab');
  if (videoTab) {
    videoTab.addEventListener('shown.bs.tab', () => {
      stopWebcam();
      if (dashcamVideo) dashcamVideo.play().catch(() => {});
    });
  }

  if (scanVideoFrameBtn) {
    scanVideoFrameBtn.addEventListener('click', () => {
      captureVideoFrameAndPredict();
    });
  }

  if (autoVideoScanToggle) {
    autoVideoScanToggle.addEventListener('change', (e) => {
      if (e.target.checked) {
        if (dashcamVideo) dashcamVideo.play().catch(() => {});
        autoVideoScanInterval = setInterval(() => {
          captureVideoFrameAndPredict();
        }, 1200);
      } else {
        if (autoVideoScanInterval) {
          clearInterval(autoVideoScanInterval);
          autoVideoScanInterval = null;
        }
      }
    });
  }

  function captureVideoFrameAndPredict() {
    if (!dashcamVideo || dashcamVideo.readyState < 2) return;

    const vw = dashcamVideo.videoWidth || 320;
    const vh = dashcamVideo.videoHeight || 240;
    const maxDim = 320;
    const scale = Math.min(1.0, maxDim / Math.max(vw, vh));
    dashcamCanvas.width = Math.round(vw * scale);
    dashcamCanvas.height = Math.round(vh * scale);

    const ctx = dashcamCanvas.getContext('2d');
    ctx.drawImage(dashcamVideo, 0, 0, dashcamCanvas.width, dashcamCanvas.height);
    const dataUrl = dashcamCanvas.toDataURL('image/jpeg', 0.85);

    // Update preview
    previewImg.src = dataUrl;
    previewImg.classList.remove('d-none');
    uploadPlaceholder.classList.add('d-none');

    fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image: dataUrl,
        model: modelSelect.value,
        source: 'dashcam_video'
      })
    })
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success') {
          renderPrediction(data.data);
        }
      })
      .catch(err => console.error('Video scan error:', err));
  }

  // -----------------------------------------------------------------
  // 4. RENDER PREDICTION & EXPLAINABILITY
  // -----------------------------------------------------------------

  function triggerVoiceAlert(action, className) {
    if (!voiceAlertToggle || !voiceAlertToggle.checked) return;
    const now = Date.now();
    if (className === lastSpokenClass && (now - lastSpokenTime < 4500)) return;
    lastSpokenClass = className;
    lastSpokenTime = now;

    // Chime
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) {
        const actx = new AudioCtx();
        const osc = actx.createOscillator();
        const gain = actx.createGain();
        osc.type = action.includes('STOP') ? 'sawtooth' : 'sine';
        osc.frequency.setValueAtTime(action.includes('STOP') ? 587.33 : 523.25, actx.currentTime);
        gain.gain.setValueAtTime(0.1, actx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, actx.currentTime + 0.3);
        osc.connect(gain);
        gain.connect(actx.destination);
        osc.start();
        osc.stop(actx.currentTime + 0.3);
      }
    } catch (e) {}

    // Speech Alert
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const spokenText = `${className.replace(/_/g, ' ')}. ${action.toLowerCase()}`;
      const utterance = new SpeechSynthesisUtterance(spokenText);
      utterance.rate = 1.05;
      utterance.volume = 0.85;
      window.speechSynthesis.speak(utterance);
    }
  }

  function showLoading() {
    emptyState.classList.add('d-none');
    resultState.classList.remove('d-none');
    predictedClassElem.textContent = 'Processing ML Pipeline...';
    confidenceBadge.textContent = 'Analyzing...';
    latencyBadge.textContent = '-- ms';
  }

  function showError(msg) {
    emptyState.classList.add('d-none');
    resultState.classList.remove('d-none');
    predictedClassElem.textContent = 'Recognition Error';
    actionText.textContent = msg;
    actionHud.className = 'action-hud stop';
  }

  function renderPrediction(data) {
    emptyState.classList.add('d-none');
    resultState.classList.remove('d-none');
    currentPredictionData = data;

    // Predicted Class & Confidence
    predictedClassElem.textContent = data.display_name;
    confidenceBadge.textContent = `${data.confidence_pct} Conf`;
    confidenceBadge.style.backgroundColor = data.theme_color;
    latencyBadge.textContent = `${data.latency_ms} ms (Classical ML)`;

    // Hindi Name
    if (predictedHindiName) {
      predictedHindiName.textContent = data.hindi_name ? `🇮🇳 ${data.hindi_name}` : '';
    }

    // Law & Standards Badges
    if (badgeIrc) badgeIrc.textContent = data.irc_code || 'IRC:67-2012';
    if (badgeMva) badgeMva.textContent = data.mva_section || 'Sec 119 MVA';
    if (badgePenalty) badgePenalty.textContent = `Penalty: ${data.penalty || 'Standard'}`;

    // Action HUD styling
    actionText.textContent = data.action;
    actionDesc.textContent = data.description || data.meaning || '';
    actionHud.className = 'action-hud';
    if (data.predicted_class === 'Normal_Road_No_Sign') {
      actionHud.classList.add('road');
    } else if (data.action.includes('STOP') || data.action.includes('HALT') || data.action.includes('NO ENTRY')) {
      actionHud.classList.add('stop');
    } else if (data.action.includes('CAUTION') || data.action.includes('PREPARE') || data.action.includes('PEDESTRIAN') || data.action.includes('REDUCE') || data.action.includes('WATCH')) {
      actionHud.classList.add('caution');
    } else {
      actionHud.classList.add('go');
    }

    // Trigger ADAS Voice & Chime Alert
    triggerVoiceAlert(data.action, data.predicted_class);

    // Top-3 Probabilities
    topProbContainer.innerHTML = '';
    if (data.top_predictions && data.top_predictions.length > 0) {
      data.top_predictions.forEach(item => {
        const row = document.createElement('div');
        row.className = 'mb-2';
        const pct = Math.round(item.probability * 100);
        row.innerHTML = `
          <div class="d-flex justify-content-between text-sm mb-1" style="font-size: 0.8rem;">
            <span>${item.display_name}</span>
            <span class="text-muted">${item.confidence_pct}</span>
          </div>
          <div class="progress" style="height: 6px; background: rgba(55, 65, 81, 0.6);">
            <div class="progress-bar" style="width: ${pct}%; background-color: ${data.theme_color};"></div>
          </div>
        `;
        topProbContainer.appendChild(row);
      });
    }

    // Feature Visualizations (Explainability)
    if (data.visualizations) {
      if (data.visualizations.preprocessed_b64) {
        visPreprocessed.src = data.visualizations.preprocessed_b64;
      }
      if (data.visualizations.hog_map_b64) {
        visHog.src = data.visualizations.hog_map_b64;
      }
      if (data.visualizations.edges_b64) {
        visEdges.src = data.visualizations.edges_b64;
      }
      if (data.visualizations.feature_dimension) {
        featureDimBadge.textContent = `${data.visualizations.feature_dimension} ML Features`;
      }
    }
  }

  // -----------------------------------------------------------------
  // 5. LIVE JUNCTION SIGNAL POLLING (City Traffic Light Status)
  // -----------------------------------------------------------------

  function pollJunctionSignal() {
    fetch('/api/signals/state')
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success' && data.signal) {
          updateSignalWidget(data.signal);
        }
      })
      .catch(() => {});
  }

  function updateSignalWidget(sig) {
    if (!widgetNsRed || !widgetNsYellow || !widgetNsGreen) return;

    // Reset all
    widgetNsRed.classList.remove('active');
    widgetNsYellow.classList.remove('active');
    widgetNsGreen.classList.remove('active');

    if (sig.north_south_state === 'RED') {
      widgetNsRed.classList.add('active');
    } else if (sig.north_south_state === 'YELLOW') {
      widgetNsYellow.classList.add('active');
    } else if (sig.north_south_state === 'GREEN') {
      widgetNsGreen.classList.add('active');
    }

    if (widgetTimer) {
      widgetTimer.textContent = `${sig.timer_remaining}s`;
    }
    if (widgetModeBadge) {
      widgetModeBadge.textContent = sig.mode === 'MANUAL' ? 'MANUAL OVERRIDE' : 'AUTO CYCLE';
      widgetModeBadge.className = sig.mode === 'MANUAL' ? 'badge bg-warning text-dark' : 'badge bg-success';
    }
  }

  // Initial poll and recurring poll every 2.5 seconds
  pollJunctionSignal();
  setInterval(pollJunctionSignal, 2500);
});

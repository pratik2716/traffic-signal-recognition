/**
 * Admin Traffic Control & Signal Handling Script.
 * Provides multi-junction real-time control, citywide overrides,
 * and complete Indian Road Signs gallery CRUD (Add/Remove) management.
 */

document.addEventListener('DOMContentLoaded', () => {

  // -----------------------------------------------------------------
  // 1. MULTI-JUNCTION & CITYWIDE SIGNAL OVERRIDES
  // -----------------------------------------------------------------

  function sendSignalOverride(action, extraPayload = {}) {
    const payload = Object.assign({ action: action }, extraPayload);
    fetch('/admin/api/signals/override', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success') {
          if (data.junctions) {
            updateAllJunctionsUI(data.junctions);
          } else if (data.signal) {
            updateSingleJunctionUI(data.signal);
          }
          showToast(`Action executed: ${action.replace(/_/g, ' ').toUpperCase()}`, 'success');
        } else {
          showToast(`Error: ${data.error}`, 'danger');
        }
      })
      .catch(err => showToast(`Network error: ${err.message}`, 'danger'));
  }

  // Individual junction action buttons
  document.querySelectorAll('.junc-action-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const juncId = btn.getAttribute('data-junction');
      const action = btn.getAttribute('data-action');
      sendSignalOverride(action, { junction_id: juncId });
    });
  });

  // Individual junction duration selects
  document.querySelectorAll('.junc-duration-select').forEach(sel => {
    sel.addEventListener('change', (e) => {
      const juncId = sel.getAttribute('data-junction');
      const duration = parseInt(e.target.value);
      sendSignalOverride('set_duration', { junction_id: juncId, duration: duration });
    });
  });

  // Citywide master override buttons
  const btnCityEmergency = document.getElementById('btnCityEmergency');
  if (btnCityEmergency) {
    btnCityEmergency.addEventListener('click', () => {
      if (confirm('🚨 EMERGENCY WARNING: Halt all urban traffic junctions to ALL-RED immediately?')) {
        sendSignalOverride('emergency_all_city');
      }
    });
  }

  const btnCityAuto = document.getElementById('btnCityAuto');
  if (btnCityAuto) {
    btnCityAuto.addEventListener('click', () => {
      sendSignalOverride('auto_all_city');
    });
  }

  const btnCityCaution = document.getElementById('btnCityCaution');
  if (btnCityCaution) {
    btnCityCaution.addEventListener('click', () => {
      sendSignalOverride('caution_flash');
    });
  }

  // -----------------------------------------------------------------
  // 2. LIVE MULTI-JUNCTION TELEMETRY POLLING
  // -----------------------------------------------------------------

  function updateSingleJunctionUI(sig) {
    if (!sig || !sig.junction_id) return;
    const jId = sig.junction_id;

    // NS Lights
    const nsRed = document.getElementById(`nsRed-${jId}`);
    const nsYellow = document.getElementById(`nsYellow-${jId}`);
    const nsGreen = document.getElementById(`nsGreen-${jId}`);
    const nsText = document.getElementById(`nsText-${jId}`);

    if (nsRed && nsYellow && nsGreen) {
      nsRed.classList.remove('active');
      nsYellow.classList.remove('active');
      nsGreen.classList.remove('active');
      if (sig.north_south_state === 'RED') nsRed.classList.add('active');
      else if (sig.north_south_state === 'YELLOW') nsYellow.classList.add('active');
      else if (sig.north_south_state === 'GREEN') nsGreen.classList.add('active');
    }
    if (nsText) nsText.textContent = sig.north_south_state;

    // EW Lights
    const ewRed = document.getElementById(`ewRed-${jId}`);
    const ewYellow = document.getElementById(`ewYellow-${jId}`);
    const ewGreen = document.getElementById(`ewGreen-${jId}`);
    const ewText = document.getElementById(`ewText-${jId}`);

    if (ewRed && ewYellow && ewGreen) {
      ewRed.classList.remove('active');
      ewYellow.classList.remove('active');
      ewGreen.classList.remove('active');
      if (sig.east_west_state === 'RED') ewRed.classList.add('active');
      else if (sig.east_west_state === 'YELLOW') ewYellow.classList.add('active');
      else if (sig.east_west_state === 'GREEN') ewGreen.classList.add('active');
    }
    if (ewText) ewText.textContent = sig.east_west_state;

    // Pedestrian Lights
    const pedStop = document.getElementById(`pedStop-${jId}`);
    const pedWalk = document.getElementById(`pedWalk-${jId}`);
    if (pedStop && pedWalk) {
      if (sig.pedestrian_state === 'WALK') {
        pedWalk.classList.add('active');
        pedStop.classList.remove('active');
      } else {
        pedWalk.classList.remove('active');
        pedStop.classList.add('active');
      }
    }

    // Timer & Mode
    const jTimer = document.getElementById(`jtimer-${jId}`);
    if (jTimer) jTimer.textContent = `${sig.timer_remaining}s`;

    const jMode = document.getElementById(`jmode-${jId}`);
    if (jMode) {
      if (sig.emergency_mode === 1) {
        jMode.textContent = 'EMERGENCY HALT';
        jMode.className = 'badge bg-danger';
      } else if (sig.mode === 'MANUAL') {
        jMode.textContent = 'MANUAL OVERRIDE';
        jMode.className = 'badge bg-warning text-dark';
      } else {
        jMode.textContent = 'AUTO CYCLE';
        jMode.className = 'badge bg-success';
      }
    }
  }

  function updateAllJunctionsUI(junctions) {
    if (!junctions || !Array.isArray(junctions)) return;
    junctions.forEach(sig => updateSingleJunctionUI(sig));

    // Global Status
    const anyEmerg = junctions.some(j => j.emergency_mode === 1);
    const anyManual = junctions.some(j => j.mode === 'MANUAL');
    const globalStatusText = document.getElementById('globalStatusText');
    if (globalStatusText) {
      if (anyEmerg) {
        globalStatusText.textContent = 'EMERGENCY';
        globalStatusText.className = 'fw-bold text-danger fs-4 text-truncate';
      } else if (anyManual) {
        globalStatusText.textContent = 'MANUAL CONTROL';
        globalStatusText.className = 'fw-bold text-warning fs-4 text-truncate';
      } else {
        globalStatusText.textContent = 'AUTO-SYNC';
        globalStatusText.className = 'fw-bold text-success fs-4 text-truncate';
      }
    }
  }

  function fetchLiveJunctions() {
    fetch('/api/signals/state')
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success' && data.junctions) {
          updateAllJunctionsUI(data.junctions);
        }
      })
      .catch(() => {});
  }

  // Poll junction states every 2 seconds
  fetchLiveJunctions();
  setInterval(fetchLiveJunctions, 2000);

  // -----------------------------------------------------------------
  // 3. GALLERY SIGN MANAGEMENT (ADD & REMOVE)
  // -----------------------------------------------------------------

  const addSignForm = document.getElementById('addSignForm');
  const addSignModalElem = document.getElementById('addSignModal');
  const adminGalleryBody = document.getElementById('adminGalleryBody');
  const adminGalleryCount = document.getElementById('adminGalleryCount');
  const adminGallerySearch = document.getElementById('adminGallerySearch');
  const adminGalleryFilterBtns = document.querySelectorAll('#adminGalleryFilters .gallery-filter-btn');
  let activeFilter = 'all';

  // Add Sign Form Submission
  if (addSignForm) {
    addSignForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const formData = new FormData(addSignForm);

      const submitBtn = document.getElementById('btnSubmitAddSign');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Saving...';
      }

      fetch('/admin/api/gallery/add', {
        method: 'POST',
        body: formData
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            showToast(data.message || 'New sign added successfully!', 'success');
            // Hide modal
            if (addSignModalElem && typeof bootstrap !== 'undefined') {
              const modalInst = bootstrap.Modal.getInstance(addSignModalElem);
              if (modalInst) modalInst.hide();
            }
            addSignForm.reset();
            // Reload page to reflect updated gallery table
            setTimeout(() => window.location.reload(), 900);
          } else {
            showToast(data.error || 'Failed to add sign', 'danger');
          }
        })
        .catch(err => showToast(`Upload error: ${err.message}`, 'danger'))
        .finally(() => {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-save me-1"></i> Save to Gallery';
          }
        });
    });
  }

  // Delete Sign Click Handling
  function attachDeleteListeners() {
    document.querySelectorAll('.btn-delete-sign').forEach(btn => {
      btn.onclick = () => {
        const itemId = btn.getAttribute('data-id');
        const signName = btn.getAttribute('data-name');
        if (confirm(`⚠️ Are you sure you want to remove '${signName}' from the public gallery?`)) {
          fetch(`/admin/api/gallery/delete/${itemId}`, {
            method: 'POST'
          })
            .then(res => res.json())
            .then(data => {
              if (data.status === 'success') {
                showToast(`'${signName}' removed from gallery.`, 'info');
                const row = document.getElementById(`sign-row-${itemId}`);
                if (row) {
                  row.style.transition = 'all 0.3s ease';
                  row.style.opacity = '0';
                  setTimeout(() => row.remove(), 300);
                }
                if (adminGalleryCount) {
                  const curr = parseInt(adminGalleryCount.textContent) || 0;
                  adminGalleryCount.textContent = Math.max(0, curr - 1);
                }
              } else {
                showToast(data.error || 'Failed to remove sign', 'danger');
              }
            })
            .catch(err => showToast(`Delete error: ${err.message}`, 'danger'));
        }
      };
    });
  }

  attachDeleteListeners();

  // Search & Filter Gallery Signs
  function filterAdminGallery() {
    const query = (adminGallerySearch ? adminGallerySearch.value : '').toLowerCase().trim();
    const rows = adminGalleryBody ? adminGalleryBody.querySelectorAll('tr') : [];

    rows.forEach(row => {
      const cat = (row.getAttribute('data-category') || '').toLowerCase();
      const name = (row.getAttribute('data-name') || '').toLowerCase();

      const matchesCat = (activeFilter === 'all' || cat === activeFilter);
      const matchesSearch = (!query || name.includes(query) || cat.includes(query));

      if (matchesCat && matchesSearch) {
        row.style.display = '';
      } else {
        row.style.display = 'none';
      }
    });
  }

  if (adminGallerySearch) {
    adminGallerySearch.addEventListener('input', filterAdminGallery);
  }

  adminGalleryFilterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      adminGalleryFilterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeFilter = btn.getAttribute('data-filter') || 'all';
      filterAdminGallery();
    });
  });

  // -----------------------------------------------------------------
  // 4. TOAST NOTIFICATION UTILITY
  // -----------------------------------------------------------------

  function showToast(message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toastContainer';
      container.style.position = 'fixed';
      container.style.bottom = '20px';
      container.style.right = '20px';
      container.style.zIndex = '9999';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `alert alert-${type} py-2 px-3 shadow mb-2 small d-flex align-items-center gap-2 text-white border-0`;
    toast.style.background = type === 'success' ? '#059669' : type === 'danger' ? '#dc2626' : '#2563eb';
    toast.style.minWidth = '260px';
    toast.innerHTML = `<i class="fa-solid fa-bell"></i> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.transition = 'opacity 0.4s ease';
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 400);
    }, 2800);
  }

});

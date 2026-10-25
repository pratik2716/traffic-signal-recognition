/**
 * Admin Traffic Control & Signal Handling Script.
 * Provides real-time junction signal manipulation, automated countdown simulation,
 * log search/filtering, and telemetry updates.
 */

document.addEventListener('DOMContentLoaded', () => {
  // Signal Control Buttons
  const btnNsGreen = document.getElementById('btnNsGreen');
  const btnEwGreen = document.getElementById('btnEwGreen');
  const btnEmergency = document.getElementById('btnEmergency');
  const btnPedWalk = document.getElementById('btnPedWalk');
  const btnAutoMode = document.getElementById('btnAutoMode');
  const durationSelect = document.getElementById('durationSelect');

  // Signal Visual Elements
  const nsRed = document.getElementById('adminNsRed');
  const nsYellow = document.getElementById('adminNsYellow');
  const nsGreen = document.getElementById('adminNsGreen');

  const ewRed = document.getElementById('adminEwRed');
  const ewYellow = document.getElementById('adminEwYellow');
  const ewGreen = document.getElementById('adminEwGreen');

  const pedWalkLight = document.getElementById('adminPedWalk');
  const pedStopLight = document.getElementById('adminPedStop');

  const adminTimer = document.getElementById('adminTimer');
  const adminModeText = document.getElementById('adminModeText');
  const junctionAlert = document.getElementById('junctionAlert');

  // Log Search Elements
  const logSearchInput = document.getElementById('logSearchInput');
  const logsTableBody = document.getElementById('logsTableBody');
  const refreshLogsBtn = document.getElementById('refreshLogsBtn');

  // -----------------------------------------------------------------
  // 1. SIGNAL OVERRIDE ACTIONS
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
          updateJunctionUI(data.signal);
          showToast(`Signal override executed: ${action.replace(/_/g, ' ').toUpperCase()}`, 'success');
        } else {
          showToast(`Error: ${data.error}`, 'danger');
        }
      })
      .catch(err => showToast(`Network error: ${err.message}`, 'danger'));
  }

  if (btnNsGreen) {
    btnNsGreen.addEventListener('click', () => sendSignalOverride('force_ns_green'));
  }
  if (btnEwGreen) {
    btnEwGreen.addEventListener('click', () => sendSignalOverride('force_ew_green'));
  }
  if (btnEmergency) {
    btnEmergency.addEventListener('click', () => sendSignalOverride('emergency_all_red'));
  }
  if (btnPedWalk) {
    btnPedWalk.addEventListener('click', () => sendSignalOverride('pedestrian_walk'));
  }
  if (btnAutoMode) {
    btnAutoMode.addEventListener('click', () => sendSignalOverride('set_auto_mode'));
  }
  if (durationSelect) {
    durationSelect.addEventListener('change', (e) => {
      sendSignalOverride('set_duration', { duration: parseInt(e.target.value) });
    });
  }

  // -----------------------------------------------------------------
  // 2. LIVE JUNCTION RENDERING & TIMER COUNTDOWN
  // -----------------------------------------------------------------

  function updateJunctionUI(sig) {
    if (!sig) return;

    // Reset NS Lights
    nsRed.classList.remove('active');
    nsYellow.classList.remove('active');
    nsGreen.classList.remove('active');

    if (sig.north_south_state === 'RED') nsRed.classList.add('active');
    else if (sig.north_south_state === 'YELLOW') nsYellow.classList.add('active');
    else if (sig.north_south_state === 'GREEN') nsGreen.classList.add('active');

    // Reset EW Lights
    ewRed.classList.remove('active');
    ewYellow.classList.remove('active');
    ewGreen.classList.remove('active');

    if (sig.east_west_state === 'RED') ewRed.classList.add('active');
    else if (sig.east_west_state === 'YELLOW') ewYellow.classList.add('active');
    else if (sig.east_west_state === 'GREEN') ewGreen.classList.add('active');

    // Pedestrian Lights
    if (pedWalkLight && pedStopLight) {
      if (sig.pedestrian_state === 'WALK') {
        pedWalkLight.classList.add('active');
        pedStopLight.classList.remove('active');
      } else {
        pedWalkLight.classList.remove('active');
        pedStopLight.classList.add('active');
      }
    }

    // Timer & Mode
    if (adminTimer) adminTimer.textContent = `${sig.timer_remaining}s`;
    if (adminModeText) {
      if (sig.emergency_mode === 1) {
        adminModeText.innerHTML = '<span class="badge bg-danger"><i class="fa-solid fa-triangle-exclamation me-1"></i> EMERGENCY ALL-RED</span>';
      } else if (sig.mode === 'MANUAL') {
        adminModeText.innerHTML = '<span class="badge bg-warning text-dark"><i class="fa-solid fa-hand me-1"></i> MANUAL OVERRIDE</span>';
      } else {
        adminModeText.innerHTML = '<span class="badge bg-success"><i class="fa-solid fa-arrows-rotate me-1"></i> AUTO CYCLE</span>';
      }
    }
  }

  function fetchLiveSignal() {
    fetch('/api/signals/state')
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success') {
          updateJunctionUI(data.signal);
        }
      })
      .catch(() => {});
  }

  // Poll junction state every 2 seconds
  fetchLiveSignal();
  setInterval(fetchLiveSignal, 2000);

  // -----------------------------------------------------------------
  // 3. PREDICTION LOG SEARCH & REFRESH
  // -----------------------------------------------------------------

  if (logSearchInput && logsTableBody) {
    logSearchInput.addEventListener('input', (e) => {
      const query = e.target.value.toLowerCase();
      const rows = logsTableBody.querySelectorAll('tr');
      rows.forEach(row => {
        const text = row.innerText.toLowerCase();
        row.style.display = text.includes(query) ? '' : 'none';
      });
    });
  }

  if (refreshLogsBtn) {
    refreshLogsBtn.addEventListener('click', () => {
      fetch('/admin/api/logs?limit=50')
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            renderLogsTable(data.logs);
            showToast('Logs refreshed successfully', 'info');
          }
        });
    });
  }

  function renderLogsTable(logs) {
    if (!logsTableBody) return;
    logsTableBody.innerHTML = '';
    logs.forEach(log => {
      const tr = document.createElement('tr');
      const confPct = Math.round(log.confidence * 100);
      tr.innerHTML = `
        <td class="text-muted small">#${log.id}</td>
        <td class="small">${log.timestamp}</td>
        <td><span class="badge bg-dark border border-secondary text-info">${log.source}</span></td>
        <td class="small text-truncate" style="max-width: 140px;">${log.image_name}</td>
        <td><span class="fw-bold text-white">${log.predicted_class.replace(/_/g, ' ')}</span></td>
        <td>
          <div class="d-flex align-items-center gap-2">
            <div class="progress flex-grow-1" style="height: 6px; width: 60px; background: rgba(55,65,81,0.5);">
              <div class="progress-bar bg-primary" style="width: ${confPct}%"></div>
            </div>
            <span class="small">${confPct}%</span>
          </div>
        </td>
        <td class="small text-secondary">${log.model_used}</td>
        <td class="small text-muted">${log.latency_ms} ms</td>
        <td class="small"><span class="badge bg-secondary">${log.action_recommended}</span></td>
      `;
      logsTableBody.appendChild(tr);
    });
  }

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
    toast.className = `alert alert-${type} py-2 px-3 shadow mb-2 small d-flex align-items-center gap-2`;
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

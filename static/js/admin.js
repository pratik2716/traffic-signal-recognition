/**
 * Admin Traffic Control & Signal Handling Script.
 * Provides multi-junction real-time control, citywide overrides,
 * and complete Indian Road Signs gallery CRUD (Add/Remove) management.
 */

document.addEventListener('DOMContentLoaded', () => {

  // -----------------------------------------------------------------
  // 0. AUTO-LOGOUT ON RELOAD, LEAVE SITE, OR REOPEN SITE
  // -----------------------------------------------------------------

  const isIntentionalReload = sessionStorage.getItem('admin_intentional_reload');
  if (isIntentionalReload) {
    sessionStorage.removeItem('admin_intentional_reload');
  } else {
    // 1. Detect page reload (F5, browser refresh button, Ctrl+R)
    let isPageReload = false;
    try {
      const navEntries = performance.getEntriesByType('navigation');
      if (navEntries.length > 0 && navEntries[0].type === 'reload') {
        isPageReload = true;
      } else if (window.performance && window.performance.navigation && window.performance.navigation.type === 1) {
        isPageReload = true;
      }
    } catch (e) {}

    if (isPageReload) {
      sessionStorage.removeItem('admin_live_token');
      window.location.replace('/admin/logout');
      return;
    }

    // 2. Detect site reopen (closed tab/window reopened or direct URL entry without login)
    if (!sessionStorage.getItem('admin_live_token')) {
      window.location.replace('/admin/logout');
      return;
    }
  }

  // 3. Auto logout when user leaves the site or closes tab/browser
  function handleAdminLeaveSite() {
    if (sessionStorage.getItem('admin_intentional_reload')) {
      return;
    }
    sessionStorage.removeItem('admin_live_token');
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/admin/api/logout');
    } else {
      fetch('/admin/api/logout', { method: 'POST', keepalive: true }).catch(() => {});
    }
  }

  window.addEventListener('beforeunload', handleAdminLeaveSite);
  window.addEventListener('pagehide', handleAdminLeaveSite);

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
    if (nsText) {
      nsText.textContent = sig.north_south_state;
      if (sig.north_south_state === 'GREEN') {
        nsText.className = 'badge junc-state-badge bg-success';
      } else if (sig.north_south_state === 'YELLOW') {
        nsText.className = 'badge junc-state-badge bg-warning text-dark';
      } else {
        nsText.className = 'badge junc-state-badge bg-danger';
      }
    }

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
    if (ewText) {
      ewText.textContent = sig.east_west_state;
      if (sig.east_west_state === 'GREEN') {
        ewText.className = 'badge junc-state-badge bg-success';
      } else if (sig.east_west_state === 'YELLOW') {
        ewText.className = 'badge junc-state-badge bg-warning text-dark';
      } else {
        ewText.className = 'badge junc-state-badge bg-danger';
      }
    }

    // Pedestrian Lights
    const pedStop = document.getElementById(`pedStop-${jId}`);
    const pedWalk = document.getElementById(`pedWalk-${jId}`);
    const pedText = document.getElementById(`pedText-${jId}`);
    if (pedStop && pedWalk) {
      if (sig.pedestrian_state === 'WALK') {
        pedWalk.classList.add('active');
        pedStop.classList.remove('active');
      } else {
        pedWalk.classList.remove('active');
        pedStop.classList.add('active');
      }
    }
    if (pedText) {
      if (sig.pedestrian_state === 'WALK') {
        pedText.textContent = 'WALK (20s)';
        pedText.className = 'badge junc-state-badge bg-success';
      } else {
        pedText.textContent = "DON'T WALK";
        pedText.className = 'badge junc-state-badge bg-danger';
      }
    }

    // Timer & Mode
    const jTimer = document.getElementById(`jtimer-${jId}`);
    if (jTimer) {
      const curTimerVal = (adminJunctionTimers[jId] !== undefined) ? adminJunctionTimers[jId] : sig.timer_remaining;
      jTimer.textContent = `${curTimerVal}s`;
      let col = 'text-info';
      if (sig.north_south_state === 'GREEN') col = 'text-success';
      else if (sig.north_south_state === 'YELLOW') col = 'text-warning';
      else if (sig.north_south_state === 'RED') col = 'text-danger';
      jTimer.className = `signal-digital-num ${col} fs-5`;
    }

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

  // Smooth local 1s countdown decrement between server syncs
  const adminJunctionTimers = {};

  function tickAdminJunctionTimers() {
    Object.keys(adminJunctionTimers).forEach(jId => {
      if (adminJunctionTimers[jId] > 0) {
        adminJunctionTimers[jId]--;
        const timerElem = document.getElementById(`jtimer-${jId}`);
        if (timerElem) timerElem.textContent = `${adminJunctionTimers[jId]}s`;
      }
    });
  }
  setInterval(tickAdminJunctionTimers, 1000);

  function fetchLiveJunctions() {
    fetch('/api/signals/state')
      .then(res => res.json())
      .then(data => {
        if (data.status === 'success' && data.junctions) {
          data.junctions.forEach(j => {
            const sTimer = parseInt(j.timer_remaining, 10);
            if (!isNaN(sTimer)) {
              if (adminJunctionTimers[j.junction_id] === undefined || 
                  adminJunctionTimers[j.junction_id] === 0 || 
                  Math.abs(adminJunctionTimers[j.junction_id] - sTimer) > 1) {
                adminJunctionTimers[j.junction_id] = sTimer;
              }
            }
          });
          updateAllJunctionsUI(data.junctions);
        }
      })
      .catch(() => {});
  }

  // Poll junction states every 2 seconds
  fetchLiveJunctions();
  setInterval(fetchLiveJunctions, 2000);

  // -----------------------------------------------------------------
  // 2B. URBAN JUNCTION MANAGEMENT (ADD / EDIT / DELETE JUNCTION)
  // -----------------------------------------------------------------

  const addJunctionForm = document.getElementById('addJunctionForm');
  const addJunctionModalElem = document.getElementById('addJunctionModal');
  if (addJunctionForm) {
    addJunctionForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const formData = new FormData(addJunctionForm);
      const payload = {
        junction_id: formData.get('junction_id'),
        junction_name: formData.get('junction_name'),
        green_duration: formData.get('green_duration'),
        mode: formData.get('mode')
      };
      const submitBtn = document.getElementById('btnSubmitAddJunction');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Creating...';
      }

      fetch('/admin/api/junction/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            showToast(data.message, 'success');
            if (addJunctionModalElem && typeof bootstrap !== 'undefined') {
              const modalInst = bootstrap.Modal.getInstance(addJunctionModalElem);
              if (modalInst) modalInst.hide();
            }
            addJunctionForm.reset();
            sessionStorage.setItem('admin_intentional_reload', '1');
            setTimeout(() => window.location.reload(), 700);
          } else {
            showToast(data.error || 'Failed to add junction', 'danger');
          }
        })
        .catch(err => showToast(`Network error: ${err.message}`, 'danger'))
        .finally(() => {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-plus me-1"></i> Create Junction';
          }
        });
    });
  }

  // Edit Junction Handlers
  const editJunctionModalElem = document.getElementById('editJunctionModal');
  const editJunctionForm = document.getElementById('editJunctionForm');
  const editJunctionIdHidden = document.getElementById('editJunctionIdHidden');
  const editJunctionIdDisplay = document.getElementById('editJunctionIdDisplay');
  const editJunctionName = document.getElementById('editJunctionName');
  const editJunctionDuration = document.getElementById('editJunctionDuration');
  const editJunctionMode = document.getElementById('editJunctionMode');
  const btnDeleteJunction = document.getElementById('btnDeleteJunction');

  function attachJunctionEditListeners() {
    document.querySelectorAll('.btn-edit-junc').forEach(btn => {
      btn.onclick = () => {
        const jId = btn.getAttribute('data-junction-id');
        const jName = btn.getAttribute('data-junction-name');
        const jDur = btn.getAttribute('data-duration');
        const jMode = btn.getAttribute('data-mode');

        if (editJunctionIdHidden) editJunctionIdHidden.value = jId;
        if (editJunctionIdDisplay) editJunctionIdDisplay.value = jId;
        if (editJunctionName) editJunctionName.value = jName;
        if (editJunctionDuration) editJunctionDuration.value = jDur;
        if (editJunctionMode) editJunctionMode.value = jMode;

        if (editJunctionModalElem && typeof bootstrap !== 'undefined') {
          const modalInst = bootstrap.Modal.getOrCreateInstance(editJunctionModalElem);
          modalInst.show();
        }
      };
    });
  }
  attachJunctionEditListeners();

  if (editJunctionForm) {
    editJunctionForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const jId = editJunctionIdHidden ? editJunctionIdHidden.value : '';
      if (!jId) return;

      const payload = {
        junction_name: editJunctionName ? editJunctionName.value : '',
        green_duration: editJunctionDuration ? editJunctionDuration.value : 30,
        mode: editJunctionMode ? editJunctionMode.value : 'AUTO'
      };
      const submitBtn = document.getElementById('btnSubmitEditJunction');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Saving...';
      }

      fetch(`/admin/api/junction/edit/${jId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            showToast(data.message, 'success');
            if (editJunctionModalElem && typeof bootstrap !== 'undefined') {
              const modalInst = bootstrap.Modal.getInstance(editJunctionModalElem);
              if (modalInst) modalInst.hide();
            }
            sessionStorage.setItem('admin_intentional_reload', '1');
            setTimeout(() => window.location.reload(), 700);
          } else {
            showToast(data.error || 'Failed to update junction', 'danger');
          }
        })
        .catch(err => showToast(`Network error: ${err.message}`, 'danger'))
        .finally(() => {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-save me-1"></i> Save Changes';
          }
        });
    });
  }

  if (btnDeleteJunction) {
    btnDeleteJunction.addEventListener('click', () => {
      const jId = editJunctionIdHidden ? editJunctionIdHidden.value : '';
      if (!jId) return;

      if (confirm(`🚨 Are you sure you want to permanently delete junction '${jId}' from the city network?`)) {
        btnDeleteJunction.disabled = true;
        btnDeleteJunction.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Deleting...';

        fetch(`/admin/api/junction/delete/${jId}`, {
          method: 'POST'
        })
          .then(res => res.json())
          .then(data => {
            if (data.status === 'success') {
              showToast(data.message, 'info');
              if (editJunctionModalElem && typeof bootstrap !== 'undefined') {
                const modalInst = bootstrap.Modal.getInstance(editJunctionModalElem);
                if (modalInst) modalInst.hide();
              }
              sessionStorage.setItem('admin_intentional_reload', '1');
              setTimeout(() => window.location.reload(), 700);
            } else {
              showToast(data.error || 'Failed to delete junction', 'danger');
            }
          })
          .catch(err => showToast(`Delete error: ${err.message}`, 'danger'))
          .finally(() => {
            btnDeleteJunction.disabled = false;
            btnDeleteJunction.innerHTML = '<i class="fa-solid fa-trash-can me-1"></i> Delete Junction';
          });
      }
    });
  }

  // -----------------------------------------------------------------
  // 2C. ADMIN CHANGE USERNAME & PASSWORD HANDLER
  // -----------------------------------------------------------------

  const changePasswordForm = document.getElementById('changePasswordForm');
  const changePasswordModalElem = document.getElementById('changePasswordModal');
  if (changePasswordForm) {
    changePasswordForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const currentPwd = (document.getElementById('currentAdminPassword').value || '').trim();
      const newUsername = (document.getElementById('newAdminUsername').value || '').trim();
      const newPwd = (document.getElementById('newAdminPassword').value || '').trim();
      const confirmPwd = (document.getElementById('confirmAdminPassword').value || '').trim();

      if (!currentPwd) {
        showToast('Current password is required to authorize changes!', 'warning');
        return;
      }

      if (newPwd) {
        if (newPwd.length < 4) {
          showToast('New password must be at least 4 characters long!', 'warning');
          return;
        }
        if (newPwd !== confirmPwd) {
          showToast('New password and confirmation do not match!', 'danger');
          return;
        }
      }

      const currentUsername = (document.getElementById('currentAdminUsernameDisplay').value || '').trim();
      if (!newPwd && (!newUsername || newUsername === currentUsername)) {
        showToast('Please enter a new username or new password to update!', 'warning');
        return;
      }

      const submitBtn = document.getElementById('btnSubmitChangePassword');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Saving Changes...';
      }

      fetch('/admin/api/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          current_password: currentPwd,
          new_username: newUsername,
          new_password: newPwd,
          confirm_password: confirmPwd
        })
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'success') {
            showToast(data.message || 'Credentials updated successfully!', 'success');
            if (data.new_username) {
              const navUser = document.getElementById('navAdminUserText');
              if (navUser) navUser.textContent = data.new_username;
              const displayInput = document.getElementById('currentAdminUsernameDisplay');
              if (displayInput) displayInput.value = data.new_username;
              const newUserInput = document.getElementById('newAdminUsername');
              if (newUserInput) newUserInput.value = '';
            }
            if (changePasswordModalElem && typeof bootstrap !== 'undefined') {
              const modalInst = bootstrap.Modal.getInstance(changePasswordModalElem);
              if (modalInst) modalInst.hide();
            }
            document.getElementById('currentAdminPassword').value = '';
            document.getElementById('newAdminPassword').value = '';
            document.getElementById('confirmAdminPassword').value = '';
          } else {
            showToast(data.error || 'Failed to update credentials', 'danger');
          }
        })
        .catch(err => showToast(`Network error: ${err.message}`, 'danger'))
        .finally(() => {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-check me-1"></i> Save Changes';
          }
        });
    });
  }

  // Modal Password Visibility Toggles
  document.querySelectorAll('.btn-toggle-modal-pass').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-target');
      const input = document.getElementById(targetId);
      const icon = btn.querySelector('i');
      if (input && icon) {
        const isPassword = input.getAttribute('type') === 'password';
        input.setAttribute('type', isPassword ? 'text' : 'password');
        icon.classList.toggle('fa-eye', !isPassword);
        icon.classList.toggle('fa-eye-slash', isPassword);
        btn.classList.toggle('text-warning', isPassword);
        btn.classList.toggle('text-secondary', !isPassword);
      }
    });
  });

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
            sessionStorage.setItem('admin_intentional_reload', '1');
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

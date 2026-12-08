document.addEventListener('DOMContentLoaded', () => {
  // Mobile navbar toggle
  const navToggle = document.getElementById('navToggle');
  const navMenu = document.getElementById('navMenu');
  if (navToggle && navMenu) {
    navToggle.addEventListener('click', () => {
      const isOpen = navMenu.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', String(isOpen));
    });
  }

  // Dismissible flash alerts
  document.querySelectorAll('.alert-close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const alert = btn.closest('.alert');
      if (alert) {
        alert.remove();
      }
    });
  });

  // Dashboard tab switching with URL hash persistence
  const tabButtons = document.querySelectorAll('[data-tab-target]');
  const tabPanes = document.querySelectorAll('[data-tab-pane]');
  if (tabButtons.length && tabPanes.length) {
    const activateTab = (targetId) => {
      let matched = false;
      tabButtons.forEach((btn) => {
        const isMatch = btn.dataset.tabTarget === targetId;
        btn.classList.toggle('active', isMatch);
        if (isMatch) matched = true;
      });
      tabPanes.forEach((pane) => {
        pane.classList.toggle('active', pane.dataset.tabPane === targetId);
      });
      if (matched && window.history && window.history.replaceState) {
        window.history.replaceState(null, '', '#' + targetId);
      }
    };

    tabButtons.forEach((btn) => {
      btn.addEventListener('click', () => activateTab(btn.dataset.tabTarget));
    });

    const hashTarget = window.location.hash ? window.location.hash.slice(1) : '';
    if (hashTarget && document.querySelector(`[data-tab-target="${hashTarget}"]`)) {
      activateTab(hashTarget);
    }
  }

  // Image upload preview for cover_image and avatar inputs
  document.querySelectorAll('input[type="file"]').forEach((input) => {
    input.addEventListener('change', () => {
      const previewId = input.dataset.previewTarget;
      const previewImg = previewId ? document.getElementById(previewId) : null;
      if (!previewImg || !input.files || !input.files[0]) return;
      const reader = new FileReader();
      reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewImg.style.display = 'block';
      };
      reader.readAsDataURL(input.files[0]);
    });
  });
});

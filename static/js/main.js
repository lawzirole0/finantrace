document.addEventListener('DOMContentLoaded', function () {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  const toggleBtn = document.getElementById('sidebar-toggle');
  const closeBtn = document.getElementById('sidebar-close');

  function openSidebar() {
    sidebar.classList.remove('-translate-x-full');
    sidebar.classList.add('translate-x-0');
    overlay.classList.remove('hidden');
    overlay.classList.add('block');
    document.body.classList.add('overflow-hidden');
  }

  function closeSidebar() {
    sidebar.classList.remove('translate-x-0');
    sidebar.classList.add('-translate-x-full');
    overlay.classList.remove('block');
    overlay.classList.add('hidden');
    document.body.classList.remove('overflow-hidden');
  }

  if (toggleBtn) toggleBtn.addEventListener('click', openSidebar);
  if (closeBtn) closeBtn.addEventListener('click', closeSidebar);
  if (overlay) overlay.addEventListener('click', closeSidebar);

  var userMenuToggle = document.getElementById('user-menu-toggle');
  var userMenuDropdown = document.getElementById('user-menu-dropdown');
  if (userMenuToggle && userMenuDropdown) {
    userMenuToggle.addEventListener('click', function(e) {
      e.stopPropagation();
      userMenuDropdown.classList.toggle('hidden');
    });
    document.addEventListener('click', function(e) {
      if (!userMenuDropdown.contains(e.target) && e.target !== userMenuToggle) {
        userMenuDropdown.classList.add('hidden');
      }
    });
  }
});

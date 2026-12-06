// FoodBridge Core Client Scripts

document.addEventListener('DOMContentLoaded', function () {
  // Initialize Bootstrap tooltips & popovers
  const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });

  // Auto-dismiss alerts after 6s
  const alerts = document.querySelectorAll('.alert-dismissible');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = new bootstrap.Alert(alert);
      bsAlert.close();
    }, 6000);
  });

  // Quick-fill credentials for demo accounts
  window.fillCredentials = function (role) {
    const emailInput = document.getElementById('login-email');
    const passInput = document.getElementById('login-password');
    if (!emailInput || !passInput) return;

    if (role === 'restaurant') {
      emailInput.value = 'restaurant@foodbridge.org';
      passInput.value = 'password123';
    } else if (role === 'ngo') {
      emailInput.value = 'ngo@foodbridge.org';
      passInput.value = 'password123';
    } else if (role === 'admin') {
      emailInput.value = 'admin@foodbridge.org';
      passInput.value = 'admin123';
    }
  };

  // Role selector toggle in registration form
  const roleSelect = document.getElementById('role-select');
  if (roleSelect) {
    const restaurantFields = document.getElementById('restaurant-specific-fields');
    const ngoFields = document.getElementById('ngo-specific-fields');

    function updateRoleFields() {
      const val = roleSelect.value;
      if (val === 'restaurant') {
        if (restaurantFields) restaurantFields.classList.remove('d-none');
        if (ngoFields) ngoFields.classList.add('d-none');
      } else if (val === 'ngo') {
        if (restaurantFields) restaurantFields.classList.add('d-none');
        if (ngoFields) ngoFields.classList.remove('d-none');
      }
    }

    roleSelect.addEventListener('change', updateRoleFields);
    updateRoleFields();
  }
});

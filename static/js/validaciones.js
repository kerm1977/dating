/* ================================================
   MATCHAPP — VALIDACIONES DE FORMULARIOS
   ================================================ */

/* Toggle visibilidad de contraseña */
function togglePass(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const isText = input.type === 'text';
  input.type = isText ? 'password' : 'text';
  const icon = btn.querySelector('i');
  if (icon) {
    icon.className = isText ? 'bi bi-eye' : 'bi bi-eye-slash';
  }
}

/* Forzar minúsculas en campos de email */
function forceLower(el) {
  const pos = el.selectionStart;
  el.value = el.value.toLowerCase();
  el.setSelectionRange(pos, pos);
}

/* Forzar primera letra mayúscula, sin números/símbolos/espacios */
function forceNombre(el) {
  let val = el.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚüÜñÑ]/g, '');
  if (val.length > 0) val = val.charAt(0).toUpperCase() + val.slice(1);
  el.value = val;
}

/* Solo números en teléfono */
function forceNumeros(el) {
  el.value = el.value.replace(/\D/g, '');
}

/* Solo dígitos en PIN */
function forcePin(el) {
  el.value = el.value.replace(/\D/g, '').slice(0, 6);
}

/* ---- Inicialización de validaciones según página ---- */
document.addEventListener('DOMContentLoaded', () => {

  /* EMAIL → minúsculas */
  document.querySelectorAll('input[type="email"]').forEach(el => {
    el.addEventListener('input', () => forceLower(el));
    el.addEventListener('paste', () => setTimeout(() => forceLower(el), 0));
  });

  /* NOMBRES Y APELLIDOS → primera mayúscula, sin símbolos/números/espacios */
  ['rNombre', 'rApellido1', 'rApellido2'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('input', () => forceNombre(el));
    el.addEventListener('keydown', e => {
      if (e.key === ' ') e.preventDefault();
    });
  });

  /* TELÉFONO → solo números */
  const telEl = document.getElementById('rTel');
  if (telEl) {
    telEl.addEventListener('input', () => forceNumeros(telEl));
    telEl.addEventListener('keydown', e => {
      const allowed = ['Backspace','Delete','ArrowLeft','ArrowRight','Tab'];
      if (!/^\d$/.test(e.key) && !allowed.includes(e.key)) e.preventDefault();
    });
  }

  /* PIN → solo 6 dígitos */
  const pinEl = document.getElementById('rPin');
  if (pinEl) {
    pinEl.addEventListener('input', () => forcePin(pinEl));
    pinEl.addEventListener('keydown', e => {
      const allowed = ['Backspace','Delete','ArrowLeft','ArrowRight','Tab'];
      if (!/^\d$/.test(e.key) && !allowed.includes(e.key)) e.preventDefault();
    });
  }

  /* PIN en forgotPass */
  const pinForgot = document.getElementById('pinField');
  if (pinForgot) {
    pinForgot.addEventListener('input', () => forcePin(pinForgot));
  }

  /* VALIDACIÓN REGISTRO: contraseñas iguales */
  const registroForm = document.getElementById('registroForm');
  if (registroForm) {
    registroForm.addEventListener('submit', e => {
      const p1 = document.getElementById('rPass').value;
      const p2 = document.getElementById('rPass2').value;
      if (p1 !== p2) {
        e.preventDefault();
        showInlineError('rPass2', 'Las contraseñas no coinciden.');
        return;
      }
      const pin = document.getElementById('rPin').value;
      if (!/^\d{6}$/.test(pin)) {
        e.preventDefault();
        showInlineError('rPin', 'El PIN debe ser de exactamente 6 dígitos.');
      }
    });
  }

  /* VALIDACIÓN LOGIN */
  const loginForm = document.getElementById('loginForm');
  if (loginForm) {
    loginForm.addEventListener('submit', e => {
      const email = document.getElementById('loginEmail').value.trim();
      if (!email) {
        e.preventDefault();
        showInlineError('loginEmail', 'Ingresa tu email.');
      }
    });
  }
});

/* Muestra error inline debajo del input */
function showInlineError(inputId, msg) {
  const el = document.getElementById(inputId);
  if (!el) return;
  let err = el.parentElement.parentElement.querySelector('.inline-error');
  if (!err) {
    err = document.createElement('div');
    err.className = 'inline-error text-danger small ps-3 mt-1';
    el.closest('.field-group').insertAdjacentElement('afterend', err);
  }
  err.textContent = msg;
  setTimeout(() => err && err.remove(), 4000);
}

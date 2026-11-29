// Vanilla JavaScript will be added in later stages as features require it.
// Stage 8 adds exactly two small helpers below. Everything else in the app
// works with plain HTML forms and links, with or without JavaScript.

// Mobile navigation toggle
document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.getElementById('mobile-menu-toggle');
  var nav = document.getElementById('main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var isOpen = nav.classList.toggle('mobile-menu-open');
      toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });
  }
});

// Prevent double-submit on all forms; add a visual loading state
document.addEventListener('DOMContentLoaded', function () {
  var forms = document.querySelectorAll('form');
  forms.forEach(function (form) {
    form.addEventListener('submit', function (event) {
      // Already sending this form? Ignore the repeat (e.g. a fast double-click
      // on "Place Order").
      if (form.dataset.submitting === 'true') {
        event.preventDefault();
        return;
      }
      // The button that was actually clicked (the cart's − / + buttons share
      // one form), falling back to the form's first submit button.
      var btn = event.submitter ||
                form.querySelector('button[type="submit"], input[type="submit"]');
      if (btn && !btn.disabled) {
        form.dataset.submitting = 'true';
        btn.classList.add('loading');
        // Disable on the next tick, AFTER the browser has collected the form
        // data: a button disabled during this event would drop its own
        // name/value from the request (the cart buttons send the new quantity
        // that way).
        setTimeout(function () {
          btn.disabled = true;
        }, 0);
        // Re-enable after 8s in case the page is still showing (e.g. server error),
        // so the user can retry without reloading.
        setTimeout(function () {
          btn.classList.remove('loading');
          btn.disabled = false;
          form.dataset.submitting = 'false';
        }, 8000);
      }
    });
  });
});

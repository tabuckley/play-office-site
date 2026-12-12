/* Newsletter sign-up in the footer. Posts straight to MailerLite and shows
   the answer in place, so visitors never leave the page. */
(function () {
  var forms = document.querySelectorAll('form.hf-news-form');
  Array.prototype.forEach.call(forms, function (form) {
    var input = form.querySelector('input[type="email"]');
    var button = form.querySelector('button');
    var msg = form.parentNode.querySelector('.hf-news-msg');
    function say(text, ok) {
      msg.textContent = text;
      msg.classList.toggle('is-error', !ok);
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!input.value.trim() || !input.checkValidity()) {
        say('Please enter a valid email address.', false);
        input.focus();
        return;
      }
      button.disabled = true;
      say('Signing you up...', true);
      fetch(form.action, { method: 'POST', body: new FormData(form) })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d && d.success) {
            form.reset();
            form.classList.add('is-done');
            say('Thanks, you’re signed up. Check your inbox for a confirmation email.', true);
          } else {
            var errs = d && d.errors && d.errors.fields && d.errors.fields.email;
            say(errs && errs[0] ? errs[0] : 'That didn’t work. Please try again.', false);
          }
        })
        .catch(function () {
          say('That didn’t work. Please try again, or email hello@play-office.com.', false);
        })
        .then(function () { button.disabled = false; });
    });
  });
})();

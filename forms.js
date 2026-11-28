'use strict';

// Sends a form to Formspree in the background and shows the result in the
// form's status line. Select fields are sent as their visible labels so the
// sales team reads "Private viewing" rather than "viewing".
// Without JavaScript the form still posts to Formspree directly.
window.sendForm = function (form, copy, subject) {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const status = form.querySelector('.form-status');
    const button = form.querySelector('button[type="submit"]');
    const data = new FormData(form);
    form.querySelectorAll('select').forEach(select => {
      data.set(select.name, select.selectedOptions[0].textContent);
    });
    data.set('_subject', subject(data));
    button.disabled = true;
    status.textContent = copy.form_sending;
    try {
      const response = await fetch(form.action, {
        method: 'POST',
        body: data,
        headers: { Accept: 'application/json' }
      });
      if (!response.ok) throw new Error(String(response.status));
      form.reset();
      status.textContent = copy.form_success;
    } catch (error) {
      status.textContent = copy.form_error + ' ';
      const mail = document.createElement('a');
      mail.href = 'mailto:sales@kayasisvillas.com';
      mail.textContent = 'sales@kayasisvillas.com';
      status.append(mail);
    } finally {
      button.disabled = false;
    }
  });
};

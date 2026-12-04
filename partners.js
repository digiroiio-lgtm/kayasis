'use strict';

// Partner application: sent to the sales team through Formspree (see forms.js).
const partnerCopy = JSON.parse(document.getElementById('partner-copy').textContent);
const partnerForm = document.getElementById('partner-form');

document.querySelectorAll('a[data-interest]').forEach(link => {
  link.addEventListener('click', () => {
    partnerForm.elements.interest.value = link.dataset.interest;
  });
});

const languageMenu = document.querySelector('.language-picker');
if (languageMenu) {
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && languageMenu.open) {
      languageMenu.open = false;
      languageMenu.querySelector('summary').focus();
    }
  });
}

window.sendForm(partnerForm, partnerCopy, data =>
  'Kayasis Villas | ' + partnerCopy.mail_subject + ' | ' + data.get('company') + ' | ' + data.get('interest'));

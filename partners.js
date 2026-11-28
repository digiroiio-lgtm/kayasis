'use strict';

// Partner application: prepares an email to the sales team, like the
// enquiry form on the home page. Nothing is sent to or stored on a server.
const partnerCopy = JSON.parse(document.getElementById('partner-copy').textContent);
const partnerForm = document.getElementById('partner-form');
partnerForm.hidden = false;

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

partnerForm.addEventListener('submit', event => {
  event.preventDefault();
  const values = new FormData(partnerForm);
  const chosen = name => partnerForm.elements[name].selectedOptions[0].textContent;
  const body = [
    partnerCopy.f_company + ': ' + values.get('company'),
    partnerCopy.f_country + ': ' + values.get('country'),
    partnerCopy.f_website + ': ' + values.get('website'),
    partnerCopy.f_contact + ': ' + values.get('contact'),
    partnerCopy.f_email + ': ' + values.get('email'),
    partnerCopy.f_markets + ': ' + values.get('markets'),
    partnerCopy.f_focus + ': ' + chosen('focus'),
    partnerCopy.f_experience + ': ' + chosen('experience'),
    partnerCopy.f_interest + ': ' + chosen('interest'),
    values.get('message')
  ].filter(Boolean).join('\r\n');
  window.location.href = 'mailto:sales@kayasisvillas.com?subject='
    + encodeURIComponent('Kayasis Villas | ' + partnerCopy.mail_subject + ' | ' + values.get('company'))
    + '&body=' + encodeURIComponent(body);
});

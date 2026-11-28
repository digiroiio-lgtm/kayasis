'use strict';

const copy = JSON.parse(document.getElementById('page-copy').textContent);
const images = [
  { name: 'avlu', alt: copy.alt_courtyard },
  { name: 'yerlesim', alt: copy.alt_gardens },
  { name: 'balkon', alt: copy.alt_neighbours },
  { name: 'panorama', alt: copy.alt_region },
  { name: 'cephe', alt: copy.alt_facade }
];
let active = 0;

function changeImage(step) {
  active = (active + step + images.length) % images.length;
  const frame = document.getElementById('frame');
  const { name, alt } = images[active];
  frame.srcset = `/images/${name}-640.webp 640w, /images/${name}-1600.webp 1600w`;
  frame.src = `/images/${name}-1600.webp`;
  frame.alt = alt;
  document.getElementById('position').textContent = (active + 1) + ' / ' + images.length;
}

document.getElementById('prev').addEventListener('click', () => changeImage(-1));
document.getElementById('next').addEventListener('click', () => changeImage(1));

const menus = document.querySelectorAll('.menu, .language-picker');
menus.forEach(menu => {
  menu.querySelector('nav').addEventListener('click', () => { menu.open = false; });
  menu.addEventListener('toggle', () => {
    if (menu.open) menus.forEach(other => { if (other !== menu) other.open = false; });
  });
});
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  menus.forEach(menu => {
    if (menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
});

const enquiry = document.getElementById('enquiry');
enquiry.hidden = false;
// Links that open the enquiry form carry the choice the visitor just made.
document.querySelectorAll('.requests a, a[data-villa-no], a[data-topic]').forEach(link => {
  link.addEventListener('click', () => {
    const { villa, villaNo, topic } = link.dataset;
    if (villa) enquiry.elements.villa.value = villa;
    enquiry.elements.villa_no.value = villaNo || '';
    enquiry.elements.topic.value = topic || 'plans';
  });
});
enquiry.addEventListener('submit', event => {
  event.preventDefault();
  const values = new FormData(enquiry);
  const topic = enquiry.elements.topic.selectedOptions[0].textContent;
  const villa = enquiry.elements.villa.selectedOptions[0].textContent;
  const body = [
    copy.full_name + ': ' + values.get('name'),
    copy.email + ': ' + values.get('email'),
    copy.villa_preference + ': ' + villa,
    values.get('villa_no') && copy.villa_number + ': ' + values.get('villa_no'),
    copy.your_enquiry + ': ' + topic,
    values.get('phone') && copy.phone_optional + ': ' + values.get('phone'),
    values.get('note')
  ].filter(Boolean).join('\r\n');
  window.location.href = 'mailto:sales@kayasisvillas.com?subject='
    + encodeURIComponent('Kayasis Villas | ' + topic + (values.get('villa_no') ? ' | ' + copy.villa + ' ' + values.get('villa_no') : ''))
    + '&body=' + encodeURIComponent(body);
});

// Links from the location guide can preselect the enquiry topic (?topic=viewing).
const preset = new URLSearchParams(window.location.search).get('topic');
if (preset && [...enquiry.elements.topic.options].some(option => option.value === preset)) {
  enquiry.elements.topic.value = preset;
}

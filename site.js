'use strict';

const copy = JSON.parse(document.getElementById('page-copy').textContent);
const galleryData = JSON.parse(document.getElementById('gallery-data').textContent);
let images = galleryData.photos;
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

// Category buttons appear once photos exist in at least two categories.
const used = [...new Set(galleryData.photos.map(photo => photo.category))];
if (used.length > 1) {
  const tabs = document.getElementById('gallery-tabs');
  const show = category => {
    images = category ? galleryData.photos.filter(photo => photo.category === category) : galleryData.photos;
    active = -1;
    changeImage(1);
    tabs.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.category === (category || ''))));
  };
  const all = document.createElement('button');
  all.type = 'button'; all.dataset.category = ''; all.textContent = copy.gallery; all.setAttribute('aria-pressed', 'true');
  all.addEventListener('click', () => show(''));
  tabs.append(all);
  used.forEach(category => {
    const button = document.createElement('button');
    button.type = 'button'; button.dataset.category = category;
    button.textContent = galleryData.categories[category];
    button.setAttribute('aria-pressed', 'false');
    button.addEventListener('click', () => show(category));
    tabs.append(button);
  });
  tabs.hidden = false;
}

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
// Links that open the enquiry form carry the choice the visitor just made.
document.querySelectorAll('.requests a, a[data-villa-no], a[data-topic]').forEach(link => {
  link.addEventListener('click', () => {
    const { villa, villaNo, topic } = link.dataset;
    if (villa) enquiry.elements.villa.value = villa;
    enquiry.elements.villa_no.value = villaNo || '';
    enquiry.elements.topic.value = topic || 'plans';
  });
});
window.sendForm(enquiry, copy, data => {
  const villaNo = enquiry.elements.villa_no.value;
  return 'Kayasis Villas | ' + data.get('topic') + (villaNo ? ' | ' + copy.villa + ' ' + villaNo : '');
});

// Links from the location guide can preselect the enquiry topic (?topic=viewing).
const preset = new URLSearchParams(window.location.search).get('topic');
if (preset && [...enquiry.elements.topic.options].some(option => option.value === preset)) {
  enquiry.elements.topic.value = preset;
}

// Phone: the 'Inside the villas' cards scroll sideways; keep the counter in step.
const roomGrid = document.getElementById('room-grid');
const roomCount = document.getElementById('room-count');
if (roomGrid && roomCount) {
  const cards = roomGrid.children;
  roomGrid.addEventListener('scroll', () => {
    const step = cards[1] ? cards[1].offsetLeft - cards[0].offsetLeft : 1;
    const index = Math.min(cards.length - 1, Math.round(roomGrid.scrollLeft / step));
    roomCount.textContent = (index + 1) + ' / ' + cards.length;
  }, { passive: true });
}

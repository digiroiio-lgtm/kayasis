'use strict';

const copy = JSON.parse(document.getElementById('page-copy').textContent);
const galleryData = JSON.parse(document.getElementById('gallery-data').textContent);
// A photo can sit in two tabs; 'Gallery' shows it once.
const allPhotos = galleryData.photos.filter((p, i, a) => a.findIndex(q => q.src === p.src) === i);
let images = allPhotos;
let active = 0;
const frame = document.getElementById('frame');

function showImage(index) {
  active = (index + images.length) % images.length;
  const { src, srcset, full, alt } = images[active];
  frame.srcset = srcset;
  frame.src = src;
  frame.alt = alt;
  frame.dataset.zoom = full;
  document.getElementById('position').textContent = (active + 1) + ' / ' + images.length;
}
const changeImage = step => showImage(active + step);

document.getElementById('prev').addEventListener('click', () => changeImage(-1));
document.getElementById('next').addEventListener('click', () => changeImage(1));

// Swipe on the gallery photo (phones).
let swipeX = null;
frame.addEventListener('touchstart', event => { swipeX = event.touches[0].clientX; }, { passive: true });
frame.addEventListener('touchend', event => {
  if (swipeX === null) return;
  const dx = event.changedTouches[0].clientX - swipeX;
  swipeX = null;
  if (Math.abs(dx) > 40) { frame.dataset.swiped = '1'; changeImage(dx < 0 ? 1 : -1); }
});

// Category buttons appear once photos exist in at least two categories.
const used = [...new Set(galleryData.photos.map(photo => photo.category))];
if (used.length > 1) {
  const tabs = document.getElementById('gallery-tabs');
  const show = category => {
    images = category ? galleryData.photos.filter(photo => photo.category === category) : allPhotos;
    // A tab never opens on the same photo as 'Gallery': that photo moves to the end of the tab.
    if (category && images.length > 1 && images[0].src === allPhotos[0].src) images = [...images.slice(1), images[0]];
    showImage(0);
    tabs.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.category === (category || ''))));
    // Desktop: keep tabs, photo and controls on one screen.
    const controls = document.querySelector('.gallery .controls');
    if (innerWidth > 700 && (controls.getBoundingClientRect().bottom > innerHeight || tabs.getBoundingClientRect().top < 0)) {
      tabs.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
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

// Full-screen viewer: any photo with data-zoom opens at its native resolution.
// The gallery opens its current list; other photos page through their own section.
const viewer = document.getElementById('viewer');
const viewerImg = document.getElementById('viewer-img');
const viewerCaption = document.getElementById('viewer-caption');
let viewerList = [];
const roomSetsEl = document.getElementById('room-sets');
const roomSets = roomSetsEl ? JSON.parse(roomSetsEl.textContent) : {};
let viewerIndex = 0;
function viewerShow(index) {
  viewerIndex = (index + viewerList.length) % viewerList.length;
  const item = viewerList[viewerIndex];
  viewerImg.src = item.full;
  viewerImg.alt = item.alt;
  viewerCaption.textContent = item.alt;
  const many = viewerList.length > 1;
  document.getElementById('viewer-prev').hidden = !many;
  document.getElementById('viewer-next').hidden = !many;
  const next = viewerList[(viewerIndex + 1) % viewerList.length];
  if (many) new Image().src = next.full;
}
function viewerStep(step) {
  viewerShow(viewerIndex + step);
  if (viewerList === images) showImage(viewerIndex);
}
document.addEventListener('click', event => {
  const img = event.target.closest('img[data-zoom]');
  if (!img || viewer.contains(img)) return;
  if (img === frame) {
    if (frame.dataset.swiped) { delete frame.dataset.swiped; return; }
    viewerList = images;
    viewerShow(active);
  } else if (img.dataset.set) {
    viewerList = roomSets[img.dataset.set];
    viewerShow(0);
  } else {
    const group = [...(img.closest('section') || document).querySelectorAll('img[data-zoom]:not([data-set])')];
    viewerList = group.map(el => ({ full: el.dataset.zoom, alt: el.alt }));
    viewerShow(group.indexOf(img));
  }
  viewer.showModal();
});
document.getElementById('viewer-prev').addEventListener('click', () => viewerStep(-1));
document.getElementById('viewer-next').addEventListener('click', () => viewerStep(1));
document.getElementById('viewer-close').addEventListener('click', () => viewer.close());
viewer.addEventListener('click', event => { if (event.target === viewer) viewer.close(); });
viewer.addEventListener('keydown', event => {
  if (event.key === 'ArrowRight') viewerStep(1);
  if (event.key === 'ArrowLeft') viewerStep(-1);
});
let viewerX = null;
viewer.addEventListener('touchstart', event => { viewerX = event.touches[0].clientX; }, { passive: true });
viewer.addEventListener('touchend', event => {
  if (viewerX === null) return;
  const dx = event.changedTouches[0].clientX - viewerX;
  viewerX = null;
  if (Math.abs(dx) > 40 && viewerList.length > 1) viewerStep(dx < 0 ? 1 : -1);
});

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

// Light block: the gallery void through the day (slider + gentle autoplay while in view).
document.querySelectorAll('.light-block.tod').forEach(block => {
  const imgs = [...block.querySelectorAll('.tod-stage img')];
  const hours = imgs.map(img => +img.dataset.hour);
  const names = JSON.parse(block.dataset.names);
  const range = block.querySelector('.tod-range');
  const play = block.querySelector('.tod-play');
  const time = block.querySelector('.tod-time');
  const ticks = [...block.querySelectorAll('.tod-ticks span')];
  const last = imgs.length - 1;
  const render = value => {
    imgs.forEach((img, i) => { if (i) img.style.opacity = Math.min(1, Math.max(0, value - i + 1)); });
    const i = Math.min(last - 1, Math.floor(value));
    const h = hours[i] + (hours[i + 1] - hours[i]) * (value - i);
    const near = Math.round(value);
    time.innerHTML = String(Math.floor(h)).padStart(2, '0') + ':' + String(Math.floor((h % 1) * 4) * 15).padStart(2, '0') + '<small>' + names[near] + '</small>';
    ticks.forEach((tick, t) => tick.classList.toggle('on', t === near));
  };
  let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let visible = false, direction = 1, last_t = 0;
  const setPlaying = on => {
    playing = on;
    play.setAttribute('aria-pressed', String(on));
    play.setAttribute('aria-label', on ? play.dataset.pause : play.dataset.play);
  };
  setPlaying(playing);
  play.addEventListener('click', () => setPlaying(!playing));
  range.addEventListener('input', () => { setPlaying(false); render(+range.value); });
  new IntersectionObserver(entries => { visible = entries[0].isIntersecting; }, { threshold: 0.35 }).observe(block);
  const tick = t => {
    const dt = Math.min(64, t - (last_t || t)); last_t = t;
    if (playing && visible) {
      let v = +range.value + direction * dt / 2600; // about 2.6 s per step, with a pause at each end
      if (v >= last || v <= 0) { direction = -direction; v = Math.max(0, Math.min(last, v)); }
      range.value = v; render(v);
    }
    requestAnimationFrame(tick);
  };
  render(0);
  requestAnimationFrame(tick);
});

// Interactive lifestyle map (#harita). Mapbox GL JS is loaded only when the
// section nears the viewport, so the rest of the page stays fast.
(() => {
  const dataEl = document.getElementById('lmap-data');
  if (!dataEl) return;
  const D = JSON.parse(dataEl.textContent);
  const C = D.copy;
  const root = document.getElementById('harita');
  const canvas = document.getElementById('lmap-canvas');
  const card = document.getElementById('lmap-card');
  const GL = 'https://api.mapbox.com/mapbox-gl-js/v3.8.0/mapbox-gl';
  const PALETTE = { land: '#efe9dc', water: '#a8d5d0', waterLine: '#8cc3bd', green: '#cfd6b4', wood: '#c3cda6', road: '#ffffff', roadMajor: '#fbf7ee', label: '#62695e', halo: '#f2efe8', gold: '#a8844f', ink: '#30382f' };
  const ICONS = {
    airport: '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/>',
    beach: '<path d="M3 20h18M6 20c1.5-6 4-9 7-10M13 10l-7-3a7 7 0 0 1 12 1z"/>',
    city: '<path d="M4 21V9l4-3 4 3v12M12 21V5l4-2 4 2v16M3 21h18"/>',
    shopping: '<path d="M6 8h12l-1 13H7zM9 8a3 3 0 0 1 6 0"/>',
    education: '<path d="M2 9l10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5"/>',
    health: '<path d="M10 4h4v6h6v4h-6v6h-4v-6H4v-4h6z"/>',
    nature: '<path d="M12 3l6 9h-4l5 7H5l5-7H6z"/>',
    heritage: '<path d="M3 21h18M5 18h14M6 9h12M12 3l8 5H4zM7 9v9M12 9v9M17 9v9"/>',
    transport: '<path d="M5 17h14l-2-7H7zM7 17v2M17 17v2M8 13h8"/>',
    golf: '<path d="M8 21V3l9 4-9 4M5 21h10"/>',
    marina: '<path d="M12 3v15M8 7h8M4 13c0 5 4 8 8 8s8-3 8-8M4 13l2 2M20 13l-2 2"/>'
  };
  const fmt = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
  let map, markers = [], view = 'antalya', group = '';

  function boot() {
    const css = document.createElement('link');
    css.rel = 'stylesheet'; css.href = GL + '.css';
    document.head.append(css);
    const js = document.createElement('script');
    js.src = GL + '.js'; js.onload = init;
    document.head.append(js);
  }

  function init() {
    mapboxgl.accessToken = D.token;
    map = new mapboxgl.Map({
      container: canvas, style: 'mapbox://styles/mapbox/light-v11',
      bounds: D.views.antalya.bounds, fitBoundsOptions: { padding: 40 },
      cooperativeGestures: true, attributionControl: true, pitchWithRotate: false, dragRotate: false,
      locale: { 'ScrollZoomBlocker.CtrlMessage': C.gesture_scroll, 'ScrollZoomBlocker.CmdMessage': C.gesture_scroll_mac, 'TouchPanBlocker.Message': C.gesture_touch }
    });
    map.addControl(new mapboxgl.NavigationControl({ showCompass: false }), 'bottom-right');
    map.on('style.load', restyle);
    map.on('load', () => { canvas.querySelector('.lmap-loading')?.remove(); addArea(); addMarkers(); apply(); });
  }

  // Recolour Mapbox Light into the Kayasis palette and add soft Taurus relief.
  function restyle() {
    const lang = ['en', 'de', 'fr', 'ru'].includes(D.lang) ? 'name_' + D.lang : 'name';
    for (const l of map.getStyle().layers) {
      const id = l.id;
      try {
        if (l.type === 'background' || id === 'land') map.setPaintProperty(id, l.type === 'background' ? 'background-color' : 'fill-color', PALETTE.land);
        else if (l.type === 'fill' && /water/.test(id)) map.setPaintProperty(id, 'fill-color', PALETTE.water);
        else if (l.type === 'line' && /water/.test(id)) map.setPaintProperty(id, 'line-color', PALETTE.waterLine);
        else if (l.type === 'fill' && /landuse|national-park|landcover|park/.test(id)) { map.setPaintProperty(id, 'fill-color', /landcover/.test(id) ? PALETTE.wood : PALETTE.green); map.setPaintProperty(id, 'fill-opacity', 0.55); }
        else if (l.type === 'fill' && /building/.test(id)) map.setPaintProperty(id, 'fill-color', '#e4dccb');
        else if (l.type === 'line' && /^(road|bridge|tunnel)/.test(id) && !/case|shield/.test(id)) map.setPaintProperty(id, 'line-color', /motorway|trunk|primary/.test(id) ? PALETTE.roadMajor : PALETTE.road);
        else if (l.type === 'line' && /case/.test(id)) map.setPaintProperty(id, 'line-color', '#e2d8c3');
        if (l.type === 'symbol') {
          if (/poi|transit|airport|road-number|road-exit|shield|natural|waterway-label/.test(id)) map.setLayoutProperty(id, 'visibility', 'none');
          else {
            map.setLayoutProperty(id, 'text-field', ['coalesce', ['get', lang], ['get', 'name']]);
            map.setPaintProperty(id, 'text-color', PALETTE.label);
            map.setPaintProperty(id, 'text-halo-color', PALETTE.halo);
          }
        }
      } catch (e) { /* layer without that property */ }
    }
    if (!map.getSource('dem')) map.addSource('dem', { type: 'raster-dem', url: 'mapbox://mapbox.mapbox-terrain-dem-v1', tileSize: 512, maxzoom: 12 });
    const first = map.getStyle().layers.find(l => l.type === 'line' || l.type === 'symbol');
    if (!map.getLayer('relief')) map.addLayer({ id: 'relief', type: 'hillshade', source: 'dem', paint: { 'hillshade-shadow-color': '#9f9277', 'hillshade-highlight-color': '#fbf8f1', 'hillshade-accent-color': '#8c7f63', 'hillshade-exaggeration': 0.35 } }, first && first.id);
  }

  // The villas appear as an approximate area, never as an exact point.
  function addArea() {
    const [lng, lat] = D.area.center, r = D.area.radius_m / 1000, pts = [];
    for (let i = 0; i <= 64; i++) {
      const a = (i / 64) * 2 * Math.PI;
      pts.push([lng + (r / (111.32 * Math.cos(lat * Math.PI / 180))) * Math.cos(a), lat + (r / 110.57) * Math.sin(a)]);
    }
    map.addSource('area', { type: 'geojson', data: { type: 'Feature', geometry: { type: 'Polygon', coordinates: [pts] } } });
    map.addLayer({ id: 'area-fill', type: 'fill', source: 'area', paint: { 'fill-color': PALETTE.gold, 'fill-opacity': 0.16 } });
    map.addLayer({ id: 'area-line', type: 'line', source: 'area', paint: { 'line-color': PALETTE.gold, 'line-width': 1.4, 'line-dasharray': [2, 2] } });
    const el = document.createElement('button');
    el.type = 'button'; el.className = 'lmap-home';
    el.innerHTML = `<span class="pulse"></span><span class="dot"></span><span class="lbl">${C.kayasis}</span>`;
    el.setAttribute('aria-label', C.kayasis);
    el.addEventListener('click', e => { e.stopPropagation(); show(null); });
    new mapboxgl.Marker({ element: el, anchor: 'center' }).setLngLat(D.area.center).addTo(map);
  }

  function addMarkers() {
    for (const p of D.places) {
      const el = document.createElement('button');
      el.type = 'button'; el.className = 'lmap-pin'; el.dataset.id = p.id;
      el.setAttribute('aria-label', p.name);
      el.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[p.cat] || ICONS.city}</svg><span class="lbl">${p.name}</span>`;
      el.addEventListener('click', e => { e.stopPropagation(); show(p); });
      markers.push({ p, el, m: new mapboxgl.Marker({ element: el }).setLngLat(p.ll).addTo(map) });
    }
    map.on('click', () => hide());
  }

  function apply(fly) {
    let shown = [];
    for (const { p, el } of markers) {
      const inView = p.views.includes(view) || (group && p.group === group);
      const on = inView && (!group || p.group === group);
      el.hidden = !inView;
      el.classList.toggle('dim', inView && !on);
      if (on) shown.push(p.ll);
    }
    if (!fly) return;
    if (group && shown.length) {
      const b = new mapboxgl.LngLatBounds(D.area.center, D.area.center);
      shown.forEach(ll => b.extend(ll));
      map.fitBounds(b, { padding: { top: 70, bottom: 70, left: 60, right: 60 }, maxZoom: 13, duration: 900 });
    } else map.fitBounds(D.views[view].bounds, { padding: 40, duration: 900 });
  }

  function show(p) {
    markers.forEach(({ el }) => el.classList.toggle('on', p && el.dataset.id === p.id));
    const g = p ? `https://www.google.com/maps/search/?api=1&query=${p.ll[1]},${p.ll[0]}` : '';
    card.innerHTML = p
      ? `<button type="button" class="x" aria-label="${C.close}">×</button><h4>${p.name}</h4><p>${p.text}</p>` +
        `<ul><li>${fmt(C.straight_line, { n: p.km_txt })}</li><li>${fmt(C.by_road, { km: p.road_txt, min: p.min })}</li></ul>` +
        `<a href="${g}" target="_blank" rel="noopener">${C.google}</a>`
      : `<button type="button" class="x" aria-label="${C.close}">×</button><h4>${C.kayasis}</h4><p>${C.kayasis_text}</p><ul><li>${C.approx_area}</li></ul>`;
    card.hidden = false;
    // Phones: the card covers the lower half, so bring the chosen place above it.
    if (innerWidth <= 700) map.easeTo({ center: p ? p.ll : D.area.center, offset: [0, -canvas.clientHeight * 0.25], duration: 600 });
    card.querySelector('.x').addEventListener('click', hide);
  }
  function hide() { card.hidden = true; markers.forEach(({ el }) => el.classList.remove('on')); }

  root.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => {
    view = b.dataset.view;
    root.querySelectorAll('[data-view]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    hide(); if (map) apply(true);
  }));
  root.querySelectorAll('[data-group]').forEach(b => b.addEventListener('click', () => {
    group = b.dataset.group;
    root.querySelectorAll('[data-group]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    hide(); if (map) apply(true);
  }));

  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); boot(); } }, { rootMargin: '600px' });
    io.observe(root);
  } else boot();
})();

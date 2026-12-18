// Draft interaction for discussion. Reuse the calendar, hit areas and ambient effects.
import { entries, today, sample } from './demo.js';
export { entries, today };

function preparePage($) {
  document.title = 'Advent Calendar | Ukulele Tuesday · Mobile proposal';
  document.querySelector('header').innerHTML = `
    <div class="brand"><i class="mx-icon mx-icon--star"></i>Ukulele Tuesday <b></b> ${entries.year}<i class="mx-icon mx-icon--star"></i></div>
    <h1 class="mx-title">Advent Calendar</h1>`;
  document
    .querySelector('main')
    .insertAdjacentHTML('beforeend', '<p class="hintline">Tap a door to hear a song</p>');
  document.querySelector('footer').outerHTML = `
    <nav class="controls" aria-label="Advent shortcuts">
      <div id="mini" hidden>
        <button class="mx-play" id="miniPlay" aria-label="Play"><i class="mx-icon mx-icon--play"></i></button>
        <button id="resume"><span class="mx-label" id="miniStatus"></span><span id="miniName"></span></button>
        <button class="icon-btn" id="stop" aria-label="Stop playback and dismiss"><i class="mx-icon mx-icon--close"></i></button>
      </div>
      <div class="shortcuts">
        <button id="today"><span class="daynum">${today}</span><span>Today's door</span></button>
        <button id="songs" aria-label="Song list"><svg width="24" height="21" viewBox="0 0 24 21" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true"><path d="M0 0h12v3H0zm0 6h12v3H0zm0 6h6v3H0zm15-12h6v3h3v6h-3V6h-3v12h-3v3H9v-6h3v-3h3z"/></svg><span>Song list</span></button>
      </div>
    </nav>
    <footer><span>Proposal · Demo songs only</span><a href="../#privacy" target="_blank" rel="noopener">Your recording <i class="mx-icon mx-icon--out"></i></a></footer>`;
  $('sheet-body').innerHTML = `
    <div class="media media-card audio-card" id="player">
      <audio id="audio" preload="metadata"></audio>
      <button class="mx-play" id="play" aria-label="Play"><i class="mx-icon mx-icon--play"></i></button>
      <div class="label"><span class="eq"><i></i><i></i><i></i><i></i></span><span id="state">Listen</span><span class="mx-time" id="time">0:00</span></div>
      <input class="mx-seek" id="seek" type="range" min="0" max="0" step="0.1" value="0" aria-label="Song position">
    </div>
    <p class="message" id="message"></p><blockquote id="note"></blockquote>`;
  $('sheet-body').insertAdjacentHTML('afterend', '<div id="tracks" hidden></div>');
  $('next').insertAdjacentHTML('beforebegin', '<button class="nav-btn" id="browse">Song list</button>');
  $('prev').setAttribute('aria-label', 'Previous song');
  $('next').setAttribute('aria-label', 'Next song');
}

export function start({ $, render, opened, toast, esc, clock }) {
  preparePage($);
  const available = (day) => day >= 1 && day <= today;
  function drawDoors() {
    render(onDoor, (day) => `<span class="reveal"><i class="mx-icon mx-icon--note"></i>${day}</span>`);
    document.querySelector('.door[data-day="' + today + '"]').classList.add('today');
  }
  const audio = $('audio'),
    sheet = $('sheet'),
    seek = $('seek');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let current = 0,
    opening = false,
    active = false,
    returnTo;

  function onDoor(d, button) {
    if (opening) return;
    if (!available(d)) return toast('No peeking! Door ' + d + ' opens on ' + d + ' December.');
    $('toast').classList.remove('show');
    if (opened.has(d) || sheet.open || motion.matches) return show(d);
    opening = true;
    const r = button.getBoundingClientRect();
    if (r.top < 0 || r.bottom > innerHeight - document.querySelector('.controls').offsetHeight)
      button.scrollIntoView({ block: 'center', behavior: 'smooth' });
    button.classList.remove('today', 'ready');
    button.classList.add('opening');
    setTimeout(() => {
      opening = false;
      show(d);
    }, 580);
  }
  function pick(d) {
    onDoor(d, document.querySelector('.door[data-day="' + d + '"]'));
  }

  // One audio element serves both the sheet and the compact player.

  function syncPlayback() {
    const playing = !audio.paused;
    for (const id of ['play', 'miniPlay']) {
      $(id).setAttribute('aria-label', playing ? 'Pause' : 'Play');
      $(id).firstElementChild.className = 'mx-icon mx-icon--' + (playing ? 'pause' : 'play');
    }
    $('state').textContent = playing ? 'Playing' : audio.currentTime ? 'Paused' : 'Listen';
    $('player').classList.toggle('playing', playing);
    $('miniStatus').textContent = (playing ? 'Playing' : 'Paused') + ' · Door ' + current;
    $('miniStatus').dataset.door = 'Door ' + current;
    $('miniName').textContent = entries.days[current]?.title || '';
    $('mini').hidden = !active || sheet.open;
    if (sheet.classList.contains('listing')) $('tracks').innerHTML = listHTML();
  }

  function progress() {
    const t = audio.currentTime || 0,
      end = audio.duration || 0;
    seek.max = end;
    if (!seek.matches(':active')) seek.value = t;
    seek.setAttribute('aria-valuetext', clock(t) + ' of ' + clock(end));
    $('time').textContent = clock(t) + ' / ' + clock(end);
    const pos = (t / (end || 1)) * 100 + '%';
    seek.style.setProperty('--p', pos);
    $('mini').style.setProperty('--pos', pos);
  }
  seek.oninput = () => {
    audio.currentTime = +seek.value;
    progress();
  };
  function toggleAudio() {
    if (!audio.paused) return audio.pause();
    audio.play().catch(() => {
      $('state').textContent = 'Try again';
    });
  }
  audio.onplay = () => {
    active = true;
    syncPlayback();
  };
  audio.onpause = syncPlayback;
  audio.onended = () => {
    active = false;
    audio.currentTime = 0;
    syncPlayback();
    progress();
  };
  audio.ontimeupdate = audio.onloadedmetadata = progress;
  $('miniPlay').onclick = $('play').onclick = toggleAudio;
  $('stop').onclick = () => {
    active = false;
    audio.pause();
    audio.currentTime = 0;
    syncPlayback();
  };
  $('resume').onclick = () => show(current);

  // Only doors the reviewer opened reveal their song and performer.

  function listHTML() {
    return Array.from({ length: today }, (_, i) => {
      const d = today - i,
        s = entries.days[d],
        seen = opened.has(d);
      const name = seen ? s.title : 'Open door ' + d;
      const by = seen ? s.by : d === today ? 'Today’s song' : d + ' December';
      let icon = '<i class="mx-icon mx-icon--note"></i>';
      if (!seen) icon = `<span class="new">${d === today ? 'Today' : 'New'}</span>`;
      if (d === current && !audio.paused) icon = '<span class="playing"><span class="eq"><i></i><i></i><i></i><i></i></span></span>';
      return `<button class="track" data-song="${d}">
        <span class="daynum">${d}</span>
        <span class="info"><span>${esc(name)}</span><small>${esc(by)}</small></span>
        ${icon}
      </button>`;
    }).join('');
  }

  // The list and song share a single history entry so Back always returns to the street.

  function show(day = 0, historyNav = false) {
    if (opening || (day && !available(day))) return;
    const list = !day;
    $('toast').classList.remove('show');
    if (!sheet.open) {
      returnTo = document.activeElement;
      if (returnTo?.classList.contains('door')) returnTo = null;
    }
    $('tracks').hidden = !list;
    $('sheet-body').hidden = sheet.querySelector('.sheet-foot').hidden = list;
    sheet.classList.toggle('listing', list);
    if (list) {
      $('sheet-day').innerHTML = '<i class="mx-icon mx-icon--note"></i>';
      $('sheet-title').textContent = 'Song list';
      $('sheet-by').textContent = opened.size + ' of ' + today + ' doors opened';
      $('sheet-date').textContent = '';
      $('tracks').scrollTop = 0;
    } else {
      const s = entries.days[day];
      if (day !== current) {
        active = false;
        audio.pause();
        current = day;
        if (audio.src) URL.revokeObjectURL(audio.src);
        audio.src = sample(day);
        progress();
      }
      opened.add(day);
      drawDoors();
      $('sheet-day').textContent = day;
      $('sheet-title').textContent = s.title;
      $('sheet-by').textContent = 'by ' + s.by;
      $('sheet-date').textContent = day + ' December ' + entries.year;
      $('message').textContent = s.message;
      $('note').textContent = s.note;
      $('sheet-body').scrollTop = 0;
      $('prev').disabled = day === 1;
      $('next').disabled = day === today;
    }
    const hash = list ? '#songs' : '#day-' + day;
    if (!historyNav) history[sheet.open ? 'replaceState' : 'pushState'](null, '', hash);
    if (!sheet.open) sheet.showModal();
    sheet.focus({ preventScroll: true });
    syncPlayback();
  }
  $('tracks').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) show(+b.dataset.song);
  };
  $('browse').onclick = $('songs').onclick = () => show();
  $('today').onclick = () => pick(today);
  $('prev').onclick = () => show(current - 1);
  $('next').onclick = () => show(current + 1);
  function closeSheet() {
    if (sheet.open) sheet.close();
  }
  $('sheet-close').onclick = closeSheet;
  sheet.onclick = (e) => {
    if (e.target === sheet) closeSheet();
  };
  sheet.onclose = () => {
    syncPlayback();
    const back =
      returnTo?.isConnected && returnTo !== document.body && returnTo.getClientRects().length
        ? returnTo
        : document.querySelector('.door[data-day="' + current + '"]') || $('songs');
    back.focus({ preventScroll: true });
    if (location.hash) history.back();
  };

  function follow() {
    const m = location.hash.match(/^#day-(\d+)$/);
    if (location.hash === '#songs') show(0, true);
    else if (m && available(+m[1])) show(+m[1], true);
    else closeSheet();
  }
  addEventListener('popstate', follow);
  drawDoors();
  if (location.hash) {
    const hash = location.hash;
    history.replaceState(null, '', location.pathname + location.search);
    history.pushState(null, '', hash);
    follow();
  }
}

const order = Array.from({ length: 25 }, (_, i) => i + 1);
const params = new URLSearchParams(location.search);
const preview = params.has('preview');
const local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
const base = local ? new URL('./', location.href) : 'https://storage.googleapis.com/ut-mixtape/advent-2025/';
const asset = path => new URL(path, base).href;
const key = 'ut-advent-opened2025';
const $ = id => document.getElementById(id);
const dialog = document.querySelector('dialog');
const drawers = new Map();
const opened = new Set();
const days = {};
let drafts = {};
let current;
let returning = false;

if (!preview) {
  try {
    if (params.has('reset')) localStorage.removeItem(key);
    for (const n of JSON.parse(localStorage.getItem(key) || '[]')) opened.add(n);
  } catch { /* Storage is optional in private browsing. */ }
}

function updateStatus() {
  const available = order.filter(n => days[n]);
  const count = available.filter(n => opened.has(n)).length;
  if (preview) {
    $('status').textContent = `Preview · ${Object.keys(drafts).length} unpublished · ${available.length} available`;
  } else if (!available.length) {
    $('status').textContent = 'The recordings aren’t available yet.';
  } else {
    $('status').textContent = count ? `${count} of ${available.length} opened` : 'Pick a drawer to hear a song';
  }
}

function label(n) {
  const button = drawers.get(n);
  const name = n === 25 ? 'Christmas Day bonus' : `Day ${n}`;
  const song = days[n];
  button.disabled = !song;
  button.classList.toggle('opened', opened.has(n) && !!song);
  if (song && opened.has(n)) {
    const title = song.title || song.by;
    const cut = title.length > 28 ? title.lastIndexOf(' ', 16) : -1;
    button.querySelector('.caption').textContent = cut > 0 ? title.slice(0, cut) + '…' : title;
    button.title = [song.title, song.by].filter(Boolean).join(' - ');
  }
  const detail = !song ? 'unavailable' : opened.has(n) ? `${button.title || song.title || song.by}, opened` : 'unopened';
  button.setAttribute('aria-label', `${name}, ${drafts[n] ? 'preview, ' : ''}${detail}`);
}

function addDrawer(n) {
  const button = document.createElement('button');
  button.className = n === 25 ? 'drawer bonus' : 'drawer';
  button.dataset.day = n;
  button.innerHTML = n === 25
    ? '<span class="face"><i class="knob"></i><b>25</b><span class="caption">Christmas Day bonus</span><i class="knob"></i></span>'
    : `<span class="face"><b>${n}</b><span class="caption"></span><i class="knob"></i></span>`;
  button.onclick = () => open(n);
  button.onanimationend = () => button.classList.remove('reveal');
  $('drawers').append(button);
  drawers.set(n, button);
  label(n);
}

function audioControls(audio) {
  const panel = document.createElement('div');
  panel.className = 'recording';
  panel.innerHTML = `
    <button class="play" aria-label="Play">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3l15 9-15 9Z"/></svg>
    </button>
    <div class="timeline">
      <input type="range" min="0" max="0" step=".1" value="0" aria-label="Song position">
      <span class="elapsed">0:00</span><span class="duration"></span>
    </div>`;
  const play = panel.querySelector('button');
  const seek = panel.querySelector('input');
  const stamp = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
  play.onclick = () => {
    if (!audio.paused) return audio.pause();
    audio.play().catch(e => {
      if (e.name !== 'AbortError') $('feedback').textContent = 'Couldn’t play the song. Please try again.';
    });
  };
  audio.onplay = audio.onpause = () => {
    play.setAttribute('aria-label', audio.paused ? 'Play' : 'Pause');
    play.querySelector('path').setAttribute('d', audio.paused ? 'M6 3l15 9-15 9Z' : 'M5 4h5v16H5ZM14 4h5v16h-5Z');
  };
  audio.ondurationchange = audio.ontimeupdate = () => {
    const duration = Number.isFinite(audio.duration) ? audio.duration : 0;
    seek.max = duration;
    seek.value = audio.currentTime;
    seek.setAttribute('aria-valuetext', stamp(audio.currentTime) + ' of ' + stamp(duration));
    panel.querySelector('.elapsed').textContent = stamp(audio.currentTime);
    panel.querySelector('.duration').textContent = duration ? stamp(duration) : '';
  };
  seek.oninput = () => { audio.currentTime = Number(seek.value); };
  panel.append(audio);
  return panel;
}

function showMedia(track, title, cover) {
  let player;
  if (track.type === 'youtube') {
    const id = track.src.match(/(?:youtu\.be\/|v=|shorts\/|embed\/)([\w-]{11})/)?.[1];
    if (!id) return;
    player = document.createElement('iframe');
    player.src = 'https://www.youtube.com/embed/' + id;
    player.title = title + ' on YouTube';
    player.allow = 'encrypted-media; picture-in-picture; fullscreen';
    player.allowFullscreen = true;
    const link = document.createElement('a');
    link.href = 'https://www.youtube.com/watch?v=' + id;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = 'Watch on YouTube';
    $('player').append(player, link);
    return;
  }
  if (track.type === 'video' || track.type === 'audio') {
    if (track.type === 'audio' && cover) {
      const sleeve = new Image();
      sleeve.src = asset(cover);
      sleeve.alt = '';
      $('player').append(sleeve);
    }
    player = document.createElement(track.type);
    player.src = asset(track.src);
    player.controls = track.type === 'video';
    player.preload = 'metadata';
    player.playsInline = true;
    player.setAttribute('aria-label', title);
    if (track.poster) player.poster = asset(track.poster);
    player.addEventListener('play', () => {
      for (const other of $('player').querySelectorAll('audio,video')) if (other !== player) other.pause();
    });
    player.onerror = () => {
      if (player.isConnected) $('feedback').textContent = 'Couldn’t load the recording. Please try again.';
    };
    $('player').append(track.type === 'audio' ? audioControls(player) : player);
  }
}

function clearPlayer() {
  for (const player of $('player').querySelectorAll('audio,video')) player.pause();
  $('player').replaceChildren();
  $('feedback').textContent = '';
}

function neighbour(dir) {
  for (let n = current + dir; n >= 1 && n <= 25; n += dir) if (days[n]) return n;
}

function open(n, fromHistory = false) {
  if (!days[n]) return;
  current = n;
  if (!opened.has(n)) {
    opened.add(n);
    drawers.get(n).classList.add('reveal');
    label(n);
    updateStatus();
    if (!preview) {
      try { localStorage.setItem(key, JSON.stringify([...opened])); } catch {}
    }
  }

  clearPlayer();
  const entry = days[n];
  const date = n === 25 ? 'Christmas Day' : `${n} December`;
  $('date').textContent = `${drafts[n] ? 'Preview · ' : ''}${date} 2025`;
  $('title').textContent = entry.title || entry.by;
  $('by').replaceChildren();
  if (entry.title && entry.by) {
    const [credit, detail] = entry.by.split(/ \((.+)\)$/);
    $('by').append(credit);
    if (detail) {
      const line = document.createElement('small');
      line.textContent = detail;
      $('by').append(line);
    }
  }
  for (const track of entry.media || []) showMedia(track, $('title').textContent, entry.cover);
  for (const text of [entry.message, entry.note]) {
    if (!text) continue;
    const p = document.createElement('p');
    p.textContent = text;
    $('player').append(p);
  }
  $('prev').disabled = !neighbour(-1);
  $('next').disabled = !neighbour(1);
  $('share').hidden = !!drafts[n];
  if (!fromHistory) {
    if (dialog.open) history.replaceState(null, '', '#day-' + n);
    else history.pushState(null, '', '#day-' + n);
  }
  if (!dialog.open) dialog.showModal();
  else if (document.activeElement?.disabled) dialog.querySelector('.close').focus();
  dialog.scrollTop = 0;
}

$('prev').onclick = () => open(neighbour(-1));
$('next').onclick = () => open(neighbour(1));
dialog.querySelector('.close').onclick = () => dialog.close();
dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
dialog.onkeydown = e => {
  if (e.target.matches('audio, video, input')) return;
  if (e.key === 'ArrowLeft') open(neighbour(-1));
  if (e.key === 'ArrowRight') open(neighbour(1));
};
dialog.onclose = () => {
  clearPlayer();
  drawers.get(current).focus();
  if (!returning) history.back();
  returning = false;
};
$('share').onclick = async () => {
  const url = location.origin + location.pathname + '#day-' + current;
  try {
    if (navigator.share) return await navigator.share({ title: $('title').textContent, url });
    await navigator.clipboard.writeText(url);
    $('feedback').textContent = 'Link copied';
  } catch (error) {
    if (error.name !== 'AbortError') $('feedback').textContent = url;
  }
};

const linkedDay = () => Number(location.hash.match(/^#day-(\d+)$/)?.[1]);
addEventListener('popstate', () => {
  const day = linkedDay();
  if (days[day]) open(day, true);
  else if (dialog.open) {
    returning = true;
    dialog.close();
  }
});

async function read(name) {
  const response = await fetch(asset('data/' + name + '.json'), { cache: 'no-cache' });
  if (preview && response.status === 404) return {};
  if (!response.ok) throw new Error('Could not read ' + name);
  return (await response.json()).days;
}

async function start() {
  const [live, pending] = await Promise.all([read('submissions'), preview ? read('preview') : {}]);
  drafts = pending;
  for (const n of order) {
    days[n] = drafts[n] || live[n];
    label(n);
  }
  updateStatus();
  const day = linkedDay();
  if (days[day]) {
    // Let Back close a direct link without taking the listener away from the cabinet.
    history.replaceState(null, '', location.pathname + location.search);
    open(day);
  }
}

order.forEach(addDrawer);
start().catch(() => {
  $('status').innerHTML = 'Couldn’t load the recordings. <button>Try again</button>';
  $('status').querySelector('button').onclick = () => location.reload();
});

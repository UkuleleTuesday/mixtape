// Fictional entries for a 12 December walkthrough. All audio is synthesised on the device.
export const today = 12;
export const entries = { year: 2026, days: {} };
const recordings = new Map();
[
  [
    'First Frost',
    'The Harbour Trio',
    'A little tune for the first of December.',
    'The first few notes came to me on a very cold walk home.',
  ],
  ['Winter Waltz', 'Nora', 'A waltz for a winter evening.', 'Try a little sway with this one.'],
  [
    'The Long Way Home',
    'Conor & Lee',
    'Two ukes, one kitchen and a lot of tea.',
    'We finally got the harmony on take seven!',
  ],
  ['December Rain', 'Fia', 'A tune for a rainy afternoon.', 'That little rhythm is the rain on the windowsill.'],
  [
    'Market Lights',
    'The Late Bus',
    'A song for the crowd on the last bus home.',
    'We had a lot of fun working out the ending.',
  ],
  ['A Cosy Corner', 'Nell', 'A quiet one for the end of a long day.', 'I played this on my very first ukulele.'],
  [
    'Paper Stars',
    'Tom & Eve',
    'Tonight’s tune comes with a little bit of swing.',
    'We made the decorations while we worked out the chords.',
  ],
  [
    'Dancing on Ice',
    'The Tuesday Trio',
    'A wee tune for a frosty day.',
    'There’s a little run in the middle I’m particularly fond of.',
  ],
  [
    'Halfway to Home',
    'Jo',
    'A song for everyone travelling home this month.',
    'I came up with this picking pattern on the train.',
  ],
  [
    'After the Snow',
    'Kit & Sam',
    'A bright little duet for a dark morning.',
    'We recorded this in the kitchen before the rest of the house woke up.',
  ],
  [
    'The Long Night',
    'Mae',
    'A gentle tune to round off the evening.',
    'This is a thank you to everyone who showed me a new chord this year.',
  ],
  [
    'Liffey Lights',
    'Rua & Finn',
    'Halfway to Christmas! Here’s a tune for the walk home after a Tuesday session.',
    'We wrote this one crossing the river on a cold night. See if you can hear the second uke come in.',
  ],
].forEach(([title, by, message, note], i) => {
  const day = i + 1;
  let url;
  const media = [{
    type: 'audio',
    get src() {
      // An immediate tap or a deep link can beat the background render.
      return url ??= URL.createObjectURL(recordings.get(day) ?? sample(day));
    },
  }];
  entries.days[day] = { title, by, message, note, media };
});

// A small, original fingerpicking pattern per day. Reuse each pluck within the tune.
const chords = {
  C: [67, 60, 64, 69],
  F: [65, 60, 65, 69],
  G: [67, 62, 67, 71],
  a: [69, 60, 64, 69],
  d: [69, 62, 65, 69],
  e: [67, 64, 67, 71],
  H: [67, 60, 64, 72],
  D: [69, 62, 66, 69],
};
const progressions = ['HaeFFGCH', 'FdHGadGF', 'aFeaFGHa', 'CGadFGHC', 'GDeCDGDG', 'dFaGHeGd'];
const rate = 24000;

function pluck(note) {
  const hz = 440 * 2 ** ((note - 69) / 12);
  const sound = new Float32Array(rate * 2);
  for (let index = 0; index < sound.length; index++) {
    const t = index / rate,
      phase = 2 * Math.PI * hz * t;
    const wave =
      Math.sin(phase) +
      0.34 * Math.sin(2.001 * phase) * Math.exp(-t * 4) +
      0.17 * Math.sin(3 * phase) * Math.exp(-t * 6) +
      0.11 * Math.sin(5.002 * phase) * Math.exp(-t * 11);
    sound[index] = wave * Math.min(1, t * 250) * Math.exp(-t * 4.2) * 0.14;
  }
  return sound;
}

function sample(day) {
  const d = day - 1;
  const beat = 0.38 + (d % 4) * 0.03,
    shift = [0, 2, 3, 5, 0, 2, 5, -2, 3, 0, 2, 0][d];
  const samples = new Float32Array(Math.round((beat * 48 + 2) * rate));
  const notes = new Map();
  function pick(note, time, volume) {
    if (!notes.has(note)) notes.set(note, pluck(note + shift));
    const sound = notes.get(note);
    const start = Math.floor(rate * time);
    for (let i = 0; i < sound.length; i++) {
      const a = sound[i] * volume,
        k = start + i;
      samples[k] += a;
      samples[k + 3207] += a * 0.1;
      samples[k + 5902] += a * 0.05;
    }
  }
  [...progressions[d % progressions.length]].forEach((key, i) => {
    const chord = chords[key],
      t = i * beat * 6;
    [1, 2, 0, 3].forEach((n, j) => pick(chord[n], t + 0.023 * j, 0.83));
    if (i === 7) return pick(chord[3] + 12, t + beat * 2, 0.52);
    const pattern = [
      [2, 0, 3, 2, 0],
      [0, 2, 3, 0, 2],
      [3, 2, 0, 3, 2],
    ][(i + d) % 3];
    pattern.forEach((n, j) => pick(chord[n], t + (j + 1) * beat, j === 2 ? 1 : 0.68));
    if (i % 2 === 0) pick(chord[1], t + beat * 3, 0.65);
  });
  return wav(samples);
}

// Encode one mono PCM track for the browser's regular audio element.
function wav(samples) {
  const pcm = new Int16Array(samples.length);
  for (let i = 0; i < samples.length; i++) {
    pcm[i] = Math.round(Math.max(-1, Math.min(1, samples[i])) * 32767);
  }
  const header = new ArrayBuffer(44),
    view = new DataView(header);
  const label = (offset, text) => new Uint8Array(header, offset, text.length).set(new TextEncoder().encode(text));
  label(0, 'RIFF');
  view.setUint32(4, 36 + pcm.byteLength, true);
  label(8, 'WAVEfmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  label(36, 'data');
  view.setUint32(40, pcm.byteLength, true);
  return new Blob([header, pcm], { type: 'audio/wav' });
}

// Prepare today's tune first. Keep synthesis off the UI thread during the door swing.
if (typeof window === 'undefined') {
  for (let day = today; day >= 1; day--) self.postMessage([day, sample(day)]);
  self.close();
} else {
  const worker = new Worker(import.meta.url, { type: 'module' });
  worker.onmessage = ({ data: [day, recording] }) => recordings.set(day, recording);
}

// Two rows of 56×40 cells, fox then hare. Both face right. Feet are at (31, 38).
// 0–3 rest, 4–9 trot, 10–15 crouch/leap/catch, 16–17 face forward to turn.
export async function makeFriends(canvas, pixelSprite) {
  const ctx = canvas.getContext('2d');
  const sheet = new Image();
  sheet.src = new URL('./assets/snow-friends.png', import.meta.url);
  await sheet.decode();
  const ball = pixelSprite(['#51598c', '#8391cc', '#c4cffb', '#e3ecff', '#fff'],
    '   00000', '  0333330', ' 034444430', '03444444420', '03444444320',
    '03444443320', '03344333210', ' 023332210', '  0122210', '   00000');

  function shadow(x, radius) {
    ctx.fillStyle = '#d7daf9';
    ctx.fillRect(x - radius, 41, radius * 2, 2);
    ctx.fillStyle = '#a7b2e3';
    ctx.fillRect(x - radius + 4, 41, radius * 2 - 8, 1);
  }

  function powder(x, age) {
    if (age < 0 || age > 5) return;
    ctx.fillStyle = age < 3 ? '#909dd4' : '#c1cbf6';
    const height = age * (5 - age);
    for (const sign of [-1, 1]) {
      const d = sign * (6 + age * 2);
      ctx.fillRect(x + d, 40 - height, 2, 2);
      ctx.fillRect(x + d + sign * 4, 39 - Math.floor(height / 2), 1, 1);
    }
  }

  // At ten poses per second, approach, toss, turn back, then collect the return.
  // The hare covers the same ground in two bounds while the fox trots.
  const walks = [0, 37, 83, 111];
  const hop = [10, 10, 12, 12, 12, 13];
  const toss = [10, 10, 11, 12, 12, 11, 13, 13, 15, 15, 1];
  const catchBall = [14, 14, 13, 10, 14, 14, 1, 3, 15];
  function player(hare, t, held) {
    const home = hare ? 28 : 33;
    const start = walks.find(s => t >= s && t < s + 12);
    let pose, lift = 0, turn = false;
    let x = (t >= 12 && t < 37) || (t >= 95 && t < 111) ? 54 : home;
    if (held) {
      pose = held.pose;
      x = held.x ?? x;
      lift = held.lift ?? 0;
    } else if (start !== undefined) {
      const step = t - start;
      turn = start === 37 || start === 111;
      const progress = hare ? [0, 0, 3, 7, 11, 13, 13, 13, 16, 20, 24, 26][step] : Math.round(step * 21 / 11);
      x = turn ? 54 - progress : home + progress;
      pose = hare ? hop[step % 6] : 4 + step % 6;
      if (hare) lift = [0, 0, 4, 7, 5, 0][step % 6];
    } else if (t >= 14 && t < 25) {
      pose = toss[t - 14];
      lift = [0, 0, 2, 5, 4, 1, 0, 0, 0, 0, 0][t - 14];
    } else if (t >= 95 && t < 104) {
      pose = catchBall[t - 95];
    } else if (t === 33 || t === 34 || t === 106) {
      pose = 15;
    } else if (t === 57 || t === 81) {
      pose = 3;
    } else if (t === 35 || t === 36 || t === 109 || t === 110) {
      pose = 16;
    } else if ((t >= 49 && t <= 52) || (t >= 123 && t <= 126)) {
      pose = t === 49 || t === 123 ? 16 : 17;
    } else {
      pose = [0, 0, 1, 1, 0, 0, 2, 0][Math.floor(t / 3) % 8];
    }
    shadow(x, 15 - Math.floor(lift / 2));
    ctx.save();
    ctx.translate(x, 41 - lift);
    if (turn) ctx.scale(-1, 1);
    ctx.drawImage(sheet, pose * 56, hare ? 40 : 0, 56, 40, -31, -38, 56, 40);
    ctx.restore();
    powder(54, t - 20);
    powder(54, t - 97);
    if (hare && pose === 13 && (start !== undefined || held)) powder(x, 1);
  }

  function snowball(t) {
    let x = 71, y = 37;
    if (t >= 15 && t < 17) {
      y -= (t - 15) * 2;
    } else if (t >= 17 && t < 32) {
      // The parabola carries the ball over the lettering and below the steps.
      const u = (t - 17) / 15;
      x += 220 * u;
      y = 33 - 108 * u * (1 - u);
    } else if (t >= 32) {
      // A soft rebound off the other paw, then a short roll to a stop.
      const u = Math.min(1, (t - 32) / 7);
      const roll = Math.max(0, Math.min(1, (t - 39) / 6));
      x = 291 - 11 * u + 11 * roll * (2 - roll);
      y = 33 + 4 * u - 38 * u * (1 - u);
      powder(280, Math.floor(t) - 39);
    }
    x = Math.round(x);
    if (y > 29) shadow(x, 6);
    ctx.drawImage(ball, x - 5, Math.round(y) - 5);
  }

  // Between passes both wait at home, breathing, with the odd ear flick or glance out.
  function fidget(shift) {
    return { shift, at: 30 + Math.floor(Math.random() * 50), poses: [] };
  }
  function restPose(f, p) {
    if (f >= p.at + p.poses.length) {
      p.at = f + 30 + Math.floor(Math.random() * 50);
      p.poses = Math.random() < .5 ? [3] : [16, 17, 17, 17, 17, 17, 17, 16];
    }
    return f >= p.at ? p.poses[f - p.at] : [0, 0, 1, 1, 0, 0, 2, 0][Math.floor((f + p.shift) / 3) % 8];
  }

  // The canvas spans the footer, so each comes in from the window's edge, `reach` pixels beyond the street's.
  // The fox trots in. The hare follows in bounds of 13 pixels.
  let margin = 0, reach = 0;
  function arrival(hare, f) {
    const far = reach + 66;
    if (!hare) return f * 21 / 11 < far ? { pose: 4 + f % 6, x: 33 - far + Math.round(f * 21 / 11) } : undefined;
    const bounds = Math.ceil(far / 13), s = f % 6;
    if (f >= bounds * 6) return;
    return { pose: hop[s], x: 28 - 13 * bounds + 13 * Math.floor(f / 6) + [0, 0, 3, 7, 11, 13][s], lift: [0, 0, 4, 7, 5, 0][s] };
  }
  const arrivalFrames = hare => hare ? 6 * Math.ceil((reach + 66) / 13) : Math.ceil((reach + 66) * 11 / 21);

  // They stay away until the reader leaves the page alone, then come one at a time, in either order.
  // The second waits a rest of ARRIVE_GAP seconds after the first is home, and the first pass waits
  // FIRST_REST after both are; later passes wait REST. Every step also waits for QUIET seconds untouched.
  const ARRIVE_GAP = [15, 40], FIRST_REST = [6, 10], REST = [10, 25], QUIET = 8;
  let quietSince = performance.now();
  for (const type of ['scroll', 'wheel', 'pointermove', 'pointerdown', 'touchstart', 'keydown']) {
    addEventListener(type, () => { quietSince = performance.now(); }, { capture: true, passive: true });
  }
  const order = Math.random() < .5 ? [false, true] : [true, false];
  const here = hare => order.indexOf(hare) < present;
  let present = 0, arriving, playing = false, rested = 0, restFor = 0, fidgets = [fidget(0), fidget(12)];
  function rest([shortest, longest], entering) {
    arriving = entering;
    playing = false;
    rested = 0;
    restFor = (shortest + Math.random() * (longest - shortest)) * 10 + (entering === undefined ? 0 : arrivalFrames(entering));
    fidgets = [fidget(0), fidget(12)];
  }

  // Advance only on screen. Each pass ends with both at home and the ball by the next thrower.
  // Interpolate the snowball between the animals' poses.
  let visible = false, time = 0, last = null, stillLast = false;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(canvas);
  // Keep one canvas pixel per sprite pixel, the street's 362 centred, with an even margin either side.
  function fit() {
    const { width, height } = canvas.getBoundingClientRect();
    margin = height ? Math.max(0, Math.round((width * canvas.height / height - 362) / 2)) : 0;
    if (canvas.width === 362 + 2 * margin) return;
    canvas.width = 362 + 2 * margin;
    last = null;
    draw(stillLast ? undefined : 0);
  }
  new ResizeObserver(fit).observe(canvas);
  function draw(dt) {
    const still = dt === undefined;
    stillLast = still;
    if (!still && !visible) return;
    if (!still && !playing) {
      rested += dt * 10;
      if (rested >= restFor && performance.now() - quietSince >= QUIET * 1000) {
        if (present < 2) {
          reach = margin;
          rest(present ? FIRST_REST : ARRIVE_GAP, order[present++]);
          last = null;
        } else playing = true;
      }
    } else if (!still) {
      const end = time < 64 ? 64 : 128;
      time += dt * 10;
      if (time >= end) {
        time = end % 128;
        rest(REST);
      }
    }
    const frame = Math.floor(time), pass = time % 64, beat = Math.floor(rested);
    const key = playing ? frame : -1 - beat;
    if (!still && last === key && (!playing || pass < 15 || pass >= 45)) return;
    last = still ? null : key;
    const hold = hare => still || playing ? undefined
      : (arriving === hare && arrival(hare, beat)) || { pose: restPose(beat, fidgets[+hare]) };

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.translate(margin, 0);
    if (still || here(false)) player(false, still ? 12 : frame, hold(false));
    ctx.save();
    ctx.translate(362, 0);
    ctx.scale(-1, 1);
    if (still || here(true)) player(true, still ? 105 : (frame + 64) % 128, hold(true));
    if (!still && frame >= 64) snowball(pass);
    ctx.restore();
    if (still || frame < 64) snowball(still ? 0 : pass);
    ctx.restore();
  }
  return draw;
}

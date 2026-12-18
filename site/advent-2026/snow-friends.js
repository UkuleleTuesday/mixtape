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
  function player(hare, t) {
    const home = hare ? 28 : 33;
    const start = walks.find(s => t >= s && t < s + 12);
    let pose, lift = 0, turn = false;
    let x = (t >= 12 && t < 37) || (t >= 95 && t < 111) ? 54 : home;
    if (start !== undefined) {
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
    if (hare && pose === 13 && start !== undefined) powder(x, 1);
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

  // Advance only on screen. Interpolate the snowball between the animals' poses.
  let visible = false, time = 0, last = -1;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(canvas);
  return function draw(dt) {
    const still = dt === undefined;
    if (!still && !visible) return;
    if (!still) time = (time + dt * 10) % 128;
    const frame = Math.floor(time), pass = time % 64;
    if (!still && last === frame && (pass < 15 || pass >= 45)) return;
    last = still ? -1 : frame;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    player(false, still ? 12 : frame);
    ctx.save();
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
    player(true, still ? 105 : (frame + 64) % 128);
    if (!still && frame >= 64) snowball(pass);
    ctx.restore();
    if (still || frame < 64) snowball(still ? 0 : pass);
  };
}

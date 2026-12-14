// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Zero-Asset Web Audio Arcade Synthesizer
// ============================================================================

const MUTE_KEY = "cool01-city-king-muted";
let audioCtx = null;
let muted = loadMuteState();

function loadMuteState() {
  try {
    return localStorage.getItem(MUTE_KEY) === "1";
  } catch (_) {
    return false;
  }
}

function getCtx() {
  if (muted) return null;
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return null;
  if (!audioCtx) {
    audioCtx = new AudioCtx();
  }
  if (audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

function playTone(freq, startOffset, duration, type = "triangle", gainPeak = 0.08, slideTo = null) {
  const ctx = getCtx();
  if (!ctx) return;
  const now = ctx.currentTime + startOffset;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  if (slideTo) {
    osc.frequency.exponentialRampToValueAtTime(slideTo, now + duration);
  }
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(gainPeak, now + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.02);
}

export function isMuted() {
  return muted;
}

export function toggleMute() {
  muted = !muted;
  try {
    localStorage.setItem(MUTE_KEY, muted ? "1" : "0");
  } catch (_) {
    // ignore
  }
  if (!muted) playClick();
  return muted;
}

export function playClick() {
  playTone(540, 0, 0.045, "sine", 0.05, 680);
}

export function playCoin() {
  playTone(987.77, 0, 0.07, "square", 0.04);
  playTone(1318.51, 0.065, 0.14, "triangle", 0.06);
}

export function playOpenShop() {
  const notes = [523.25, 659.25, 783.99, 1046.5];
  notes.forEach((n, idx) => {
    playTone(n, idx * 0.055, 0.16, idx === 3 ? "square" : "triangle", 0.065);
  });
}

export function playUpgrade() {
  const notes = [440, 554.37, 659.25, 880, 1108.73];
  notes.forEach((n, idx) => {
    playTone(n, idx * 0.048, 0.14, "triangle", 0.065);
  });
}

export function playMonopoly() {
  const fanfare = [
    [523.25, 0, 0.12],
    [659.25, 0.11, 0.12],
    [783.99, 0.22, 0.12],
    [1046.5, 0.34, 0.32],
    [783.99, 0.5, 0.12],
    [1046.5, 0.63, 0.42]
  ];
  for (const [f, t, d] of fanfare) {
    playTone(f, t, d, "square", 0.06);
  }
}

export function playOvertake() {
  const seq = [587.33, 739.99, 880, 1174.66];
  seq.forEach((f, i) => playTone(f, i * 0.06, 0.2, "triangle", 0.075));
}

export function playActUnlock() {
  const seq = [440, 554.37, 659.25, 880, 1108.73, 1318.51];
  seq.forEach((f, i) => playTone(f, i * 0.075, 0.26, i >= 4 ? "square" : "triangle", 0.07));
}

export function playBubbleSpawn(bubbleType = "opportunity") {
  if (bubbleType === "opportunity") {
    playTone(660, 0, 0.12, "sine", 0.05, 990);
  } else if (bubbleType === "boom") {
    playTone(587.33, 0, 0.09, "triangle", 0.055);
    playTone(880, 0.08, 0.14, "triangle", 0.06);
  } else {
    playTone(392, 0, 0.1, "sawtooth", 0.04, 330);
  }
}

export function playGachaRoll(rarity = "R") {
  if (rarity === "SSR" || rarity === "MYTHIC") {
    [523.25, 659.25, 783.99, 987.77, 1318.51].forEach((f, i) =>
      playTone(f, i * 0.055, 0.24, "square", 0.065)
    );
  } else if (rarity === "SR") {
    [493.88, 622.25, 739.99, 987.77].forEach((f, i) =>
      playTone(f, i * 0.055, 0.18, "triangle", 0.06)
    );
  } else {
    playTone(523.25, 0, 0.09, "triangle", 0.055);
    playTone(659.25, 0.08, 0.14, "triangle", 0.055);
  }
}

export function playEventAlert(bubbleType = "opportunity") {
  if (bubbleType === "opportunity") {
    playTone(520, 0, 0.16, "sine", 0.06, 860);
    playTone(860, 0.14, 0.2, "triangle", 0.06, 1080);
  } else if (bubbleType === "boom") {
    [523.25, 783.99, 1046.5].forEach((f, i) =>
      playTone(f, i * 0.06, 0.15, "square", 0.055)
    );
  } else {
    playTone(440, 0, 0.11, "sawtooth", 0.045);
    playTone(349.23, 0.12, 0.16, "sawtooth", 0.05);
  }
}

export function playError() {
  playTone(210, 0, 0.14, "sawtooth", 0.045, 155);
}

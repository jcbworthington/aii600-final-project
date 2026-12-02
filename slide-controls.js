const NAMES = ["const", "cdd", "hdd", "d_cdd", "d_hdd"];
const COEF_GRID = [{"tau": 0.4, "const": 1139.01, "cdd": -218.6, "hdd": -21.8, "d_cdd": 56.39, "d_hdd": 28.03}, {"tau": 0.42, "const": 1289.4, "cdd": -211.6, "hdd": -20.22, "d_cdd": 58.27, "d_hdd": 28.69}, {"tau": 0.44, "const": 1469.43, "cdd": -209.93, "hdd": -20.18, "d_cdd": 61.58, "d_hdd": 28.8}, {"tau": 0.46, "const": 1660.92, "cdd": -208.01, "hdd": -20.75, "d_cdd": 70.49, "d_hdd": 28.75}, {"tau": 0.48, "const": 1854.09, "cdd": -202.64, "hdd": -21.45, "d_cdd": 75.04, "d_hdd": 29.55}, {"tau": 0.5, "const": 2045.35, "cdd": -200.22, "hdd": -23.04, "d_cdd": 77.12, "d_hdd": 29.18}, {"tau": 0.52, "const": 2238.06, "cdd": -195.7, "hdd": -24.88, "d_cdd": 84.35, "d_hdd": 29.0}, {"tau": 0.54, "const": 2436.44, "cdd": -191.34, "hdd": -26.23, "d_cdd": 88.91, "d_hdd": 27.56}, {"tau": 0.56, "const": 2682.06, "cdd": -188.45, "hdd": -29.27, "d_cdd": 91.3, "d_hdd": 27.78}, {"tau": 0.58, "const": 2931.1, "cdd": -188.14, "hdd": -33.16, "d_cdd": 99.84, "d_hdd": 25.67}, {"tau": 0.6, "const": 3171.54, "cdd": -185.81, "hdd": -36.63, "d_cdd": 101.93, "d_hdd": 24.39}, {"tau": 0.62, "const": 3367.84, "cdd": -178.85, "hdd": -38.7, "d_cdd": 109.47, "d_hdd": 24.76}, {"tau": 0.64, "const": 3615.57, "cdd": -172.75, "hdd": -43.16, "d_cdd": 115.69, "d_hdd": 25.96}, {"tau": 0.66, "const": 3841.03, "cdd": -166.59, "hdd": -45.17, "d_cdd": 121.89, "d_hdd": 23.95}, {"tau": 0.68, "const": 4074.04, "cdd": -154.29, "hdd": -48.01, "d_cdd": 127.4, "d_hdd": 24.12}, {"tau": 0.7, "const": 4317.9, "cdd": -144.5, "hdd": -51.93, "d_cdd": 122.58, "d_hdd": 24.21}, {"tau": 0.72, "const": 4554.52, "cdd": -137.36, "hdd": -54.86, "d_cdd": 130.01, "d_hdd": 24.83}, {"tau": 0.74, "const": 4823.49, "cdd": -129.95, "hdd": -59.0, "d_cdd": 123.76, "d_hdd": 26.58}, {"tau": 0.76, "const": 5078.09, "cdd": -113.73, "hdd": -63.2, "d_cdd": 131.87, "d_hdd": 28.42}, {"tau": 0.78, "const": 5296.03, "cdd": -93.06, "hdd": -64.41, "d_cdd": 135.76, "d_hdd": 29.63}, {"tau": 0.8, "const": 5518.02, "cdd": -75.06, "hdd": -65.48, "d_cdd": 129.16, "d_hdd": 28.75}, {"tau": 0.82, "const": 5735.37, "cdd": -51.48, "hdd": -66.2, "d_cdd": 119.7, "d_hdd": 28.98}, {"tau": 0.84, "const": 5980.16, "cdd": -37.67, "hdd": -67.8, "d_cdd": 123.86, "d_hdd": 32.1}, {"tau": 0.86, "const": 6251.24, "cdd": -16.16, "hdd": -69.31, "d_cdd": 124.02, "d_hdd": 34.86}, {"tau": 0.88, "const": 6518.96, "cdd": 11.58, "hdd": -69.81, "d_cdd": 115.45, "d_hdd": 38.06}, {"tau": 0.9, "const": 6851.84, "cdd": 36.16, "hdd": -72.78, "d_cdd": 113.87, "d_hdd": 42.67}];
const FIT_TAU = 75 / 115;
const FIT_LINE = { const: 3775.809115, cdd: -172.147749, hdd: -45.234674, d_cdd: 120.17509, d_hdd: 24.77151 };

function lineAt(tau) {
  if (Math.abs(tau - FIT_TAU) < 1e-12) return { coef: FIT_LINE, clamped: false };
  const rows = COEF_GRID;
  if (tau <= rows[0].tau) return { coef: rows[0], clamped: true };
  if (tau >= rows[rows.length - 1].tau) return { coef: rows[rows.length - 1], clamped: true };
  let hi = 1;
  while (rows[hi].tau < tau) hi += 1;
  const lo = hi - 1;
  const t = (tau - rows[lo].tau) / (rows[hi].tau - rows[lo].tau);
  const coef = {};
  for (const name of NAMES) coef[name] = rows[lo][name] + t * (rows[hi][name] - rows[lo][name]);
  return { coef, clamped: false };
}

function degrees(tempNow, tempThen) {
  const cdd = Math.max(tempNow - 65, 0);
  const hdd = Math.max(65 - tempNow, 0);
  const cddThen = Math.max(tempThen - 65, 0);
  const hddThen = Math.max(65 - tempThen, 0);
  return { cdd, hdd, d_cdd: cdd - cddThen, d_hdd: hdd - hddThen };
}

function applyLine(coef, weather) {
  return coef.const + coef.cdd * weather.cdd + coef.hdd * weather.hdd + coef.d_cdd * weather.d_cdd + coef.d_hdd * weather.d_hdd;
}

function mw(n) {
  const rounded = Math.round(n * 10) / 10;
  const digits = Number.isInteger(rounded) ? 0 : 1;
  return rounded.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: 1 });
}

const live = {
  cu: 75,
  co: 40,
  forecast: 90000,
  tempNow: 75,
  tempThen: 75,
};

function signed(n) {
  const rounded = Math.round(n * 10) / 10;
  const body = mw(Math.abs(rounded));
  return `${rounded < 0 ? "−" : "+"} ${body}`;
}

function renderLive() {
  const tau = live.cu / (live.cu + live.co);
  const fitted = lineAt(tau);
  const weather = degrees(live.tempNow, live.tempThen);
  const shift = applyLine(fitted.coef, weather);
  const coef = fitted.coef;
  document.getElementById("s-formula").textContent =
    `a = F ${signed(coef.const)} ${signed(coef.cdd)} CDD ${signed(coef.hdd)} HDD ${signed(coef.d_cdd)} ΔCDD ${signed(coef.d_hdd)} ΔHDD`;
  document.getElementById("s-tau").textContent = tau.toFixed(3);
  document.getElementById("s-addon").textContent = mw(shift);
  document.getElementById("s-commit").textContent = mw(live.forecast + shift);
  document.getElementById("s-cu").textContent = String(live.cu);
  document.getElementById("s-co").textContent = String(live.co);
  document.getElementById("s-temp-now").textContent = String(live.tempNow);
  document.getElementById("s-temp-then").textContent = String(live.tempThen);
  document.getElementById("s-forecast").textContent = Number(live.forecast).toLocaleString("en-US");
  document.getElementById("s-clamp").hidden = !fitted.clamped;
}

function bindLive() {
  const root = document.getElementById("live-controls");
  if (!root) return;
  root.querySelectorAll("input").forEach((el) => {
    el.addEventListener("keydown", (event) => event.stopPropagation());
    el.addEventListener("input", () => {
      live[el.dataset.key] = Number(el.value);
      const twin = root.querySelector(`[data-twin="${el.dataset.key}"]`);
      if (twin && twin !== el) twin.value = el.value;
      renderLive();
    });
  });
  root.querySelectorAll("[data-preset]").forEach((button) => {
    button.addEventListener("click", () => {
      const [cu, co] = button.dataset.preset.split(",").map(Number);
      live.cu = cu;
      live.co = co;
      root.querySelectorAll('[data-key="cu"]').forEach((el) => { el.value = String(cu); });
      root.querySelectorAll('[data-key="co"]').forEach((el) => { el.value = String(co); });
      renderLive();
    });
  });
  renderLive();
}

bindLive();

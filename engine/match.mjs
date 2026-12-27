import { spawn } from "node:child_process";

export const MATCH = {
	size: [108, 192], tiles: [4, 8], every: 0.2, // thumbnail, tiles across and down, seconds between samples
	blur: 4, detail: 3, corr: 0.5, // local mean's radius in px; a tile under this RMS detail (0-255) in both has none to compare; below corr it differs
	chroma: 16, grey: 8, // a tile with detail and this mean chroma (max - min of RGB) that comes back under `grey` has lost its colour
	share: 0.15, hold: 2, // this share of the tiles, on this many samples in a row, is a stretch
};

export function thumbs(file, step, { size: [w, h] } = MATCH) {
	return new Promise((res, rej) => {
		const p = spawn("ffmpeg", ["-nostdin", "-v", "error", "-i", file, "-an", "-vf", `select=not(mod(n\\,${step})),scale=${w}:${h}:flags=area,format=rgb24`, "-fps_mode", "passthrough", "-f", "rawvideo", "-"]);
		const out = []; let err = "";
		p.stdout.on("data", (d) => out.push(d)); p.stderr.on("data", (d) => (err += d)); p.on("error", rej);
		p.on("close", (c) => (c ? rej(new Error(err.trim().split("\n").at(-1) || `ffmpeg exited ${c}`)) : res(Buffer.concat(out))));
	});
}

function planes(buf, at, [w, h], r) {
	const L = new Float32Array(w * h), C = new Float32Array(w * h), S = new Float64Array((w + 1) * (h + 1));
	for (let i = 0, p = at; i < w * h; i++, p += 3) {
		const [x, y, z] = [buf[p], buf[p + 1], buf[p + 2]];
		L[i] = 0.2126 * x + 0.7152 * y + 0.0722 * z; C[i] = Math.max(x, y, z) - Math.min(x, y, z);
	}
	for (let y = 0; y < h; y++) for (let x = 0, s = 0; x < w; x++) { s += L[y * w + x]; S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + s; }
	const D = new Float32Array(w * h);
	for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
		const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1), y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1), W = w + 1;
		D[y * w + x] = L[y * w + x] - (S[y1 * W + x1] - S[y0 * W + x1] - S[y1 * W + x0] + S[y0 * W + x0]) / ((x1 - x0) * (y1 - y0));
	}
	return { D, C };
}

export function compare(ref, out, o = {}) {
	const c = { ...MATCH, ...o }, [w, h] = c.size, [tx, ty] = c.tiles, bytes = w * h * 3, n = Math.min(ref.length, out.length) / bytes | 0, list = [];
	for (let k = 0; k < n; k++) {
		const a = planes(ref, k * bytes, c.size, c.blur), b = planes(out, k * bytes, c.size, c.blur);
		let differs = 0, grey = 0;
		for (let j = 0; j < ty; j++) for (let i = 0; i < tx; i++) {
			let aa = 0, bb = 0, ab = 0, ca = 0, cb = 0, m = 0;
			for (let y = (j * h) / ty | 0; y < ((j + 1) * h) / ty | 0; y++) for (let x = (i * w) / tx | 0; x < ((i + 1) * w) / tx | 0; x++, m++) {
				const p = y * w + x; aa += a.D[p] ** 2; bb += b.D[p] ** 2; ab += a.D[p] * b.D[p]; ca += a.C[p]; cb += b.C[p];
			}
			if (Math.max(aa, bb) / m > c.detail ** 2 && ab / Math.sqrt(Math.max(aa, 1e-6) * Math.max(bb, 1e-6)) < c.corr) differs++;
			if (aa / m > c.detail ** 2 && ca / m > c.chroma && cb / m < c.grey) grey++;
		}
		list.push({ detail: differs / (tx * ty), grey: grey / (tx * ty) });
	}
	return list;
}

export function stretches(list, dt, o = {}) {
	const c = { ...MATCH, ...o }, out = []; let run = null;
	const close = () => { if (run && run.n >= c.hold) out.push({ from: +(run.i * dt).toFixed(2), to: +((run.i + run.n) * dt).toFixed(2), detail: +run.detail.toFixed(2), grey: +run.grey.toFixed(2) }); run = null; };
	list.forEach((s, i) => {
		if (s.detail < c.share && s.grey < c.share) return close();
		run ??= { i, n: 0, detail: 0, grey: 0 }; run.n++; run.detail = Math.max(run.detail, s.detail); run.grey = Math.max(run.grey, s.grey);
	});
	close();
	return { status: out.length ? "fail" : "pass", samples: list.length, stretches: out, limit: c.share };
}


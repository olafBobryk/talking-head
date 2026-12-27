import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export const EYES = {
	fps: 10, width: 1080, // frames sampled per second, scaled to this width when wider
	tx: 0.07, down: 0.035, up: 0.05, // off-lens: sideways, down or up past these
	yaw: 20, pitch: 15, // or the head turned or tilted away from his baseline by more than these degrees
	blink: 0.6, // both eyes under this share of his baseline opening: a blink, ignored
	minEye: 10, // eye width in px (at `width`) under which a face is too small to judge
	minDur: 0.25, merge: 0.3, // an off-lens stretch longer than this during speech warns; stretches this close are one
	plausible: 0.06, // baseline from samples whose eyes' mean sideways offset is within this (a lens look)
	wordMax: 0.8, pad: 0.1, // speech: each word from its onset to the next word, at most wordMax s; padded each side
	hintAfter: 3, keep: 10, // the hint below joins a stretch flagged on this many runs in a row (history: the last `keep` runs)
};
export const EYES_HINT = "try another take first; if none is clean, a look inside the line can be covered by a visual laid over him (he stays on screen), timed on where his eyes go";

export function eyesStreak(history, intervals, { at = null, video = null, o = {} } = {}) {
	const c = { ...EYES, ...o }, runs = history?.runs ?? [], hit = (a, b) => a.from < b[1] && b[0] < a.to;
	const out = intervals.map((x) => {
		let streak = 1;
		for (let i = runs.length - 1; i >= 0 && runs[i].spans.some((s) => hit(x, s)); i--) streak++;
		return { ...x, streak, ...(streak >= c.hintAfter ? { hint: EYES_HINT } : {}) };
	});
	return { intervals: out, history: { runs: [...runs, { at, video, spans: intervals.map((x) => [x.from, x.to]) }].slice(-c.keep) } };
}

const median = (a) => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length ? (s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2) : null; };
const r2 = (x) => +x.toFixed(2), r3 = (x) => +x.toFixed(3);
const off2 = (e) => e.d ?? e.v; // the dark-pixel iris centroid, else Vision's pupil

export function pickSpeaker(frames) {
	const n = new Map();
	for (const f of frames) for (const id of new Set(f.faces.map((x) => x.id))) n.set(id, (n.get(id) ?? 0) + 1);
	return [...n].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
}

const speakerFace = (f, id) => f.faces.filter((x) => x.id === id).sort((a, b) => b.r[2] - a.r[2])[0] ?? null;
const judgeable = (x, o) => x && x.eyes?.length === 2 && x.eyes.every((e) => e.w >= o.minEye && off2(e));

export function baseline(faces, o = {}) {
	const c = { ...EYES, ...o }, ok = faces.filter((x) => judgeable(x, c));
	if (!ok.length) return null;
	const open = median(ok.map((x) => (x.eyes[0].open + x.eyes[1].open) / 2));
	const lens = ok.filter((x) => Math.abs((off2(x.eyes[0])[0] + off2(x.eyes[1])[0]) / 2) <= c.plausible && (x.eyes[0].open + x.eyes[1].open) / 2 >= c.blink * open);
	const use = lens.length >= 5 ? lens : ok;
	return {
		eyes: [0, 1].map((k) => [0, 1].map((a) => r3(median(use.map((x) => off2(x.eyes[k])[a]))))),
		open: r3(median(use.map((x) => (x.eyes[0].open + x.eyes[1].open) / 2))),
		yaw: median(use.map((x) => x.yaw).filter((y) => y != null)), pitch: median(use.map((x) => x.pitch).filter((y) => y != null)),
		samples: use.length, lensLike: lens.length >= 5,
	};
}

const agree = (a, b) => (Math.sign(a) === Math.sign(b) ? Math.sign(a) * Math.min(Math.abs(a), Math.abs(b)) : 0);

export function judge(x, base, o = {}) {
	const c = { ...EYES, ...o };
	const open = (x.eyes[0].open + x.eyes[1].open) / 2;
	if (open < c.blink * base.open) return { state: "blink", open: r3(open) };
	const dev = [0, 1].map((k) => off2(x.eyes[k]).map((v, a) => v - base.eyes[k][a]));
	const gx = agree(dev[0][0], dev[1][0]), gy = agree(dev[0][1], dev[1][1]);
	const why = [];
	if (Math.abs(gx) > c.tx) why.push(gx < 0 ? "eyes left" : "eyes right"); // image left/right
	if (gy > c.down) why.push("eyes down");
	if (gy < -c.up) why.push("eyes up");
	if (x.yaw != null && base.yaw != null && Math.abs(x.yaw - base.yaw) > c.yaw) why.push(`head turned ${Math.round(x.yaw - base.yaw)}°`);
	if (x.pitch != null && base.pitch != null && Math.abs(x.pitch - base.pitch) > c.pitch) why.push(`head tilted ${Math.round(x.pitch - base.pitch)}°`);
	return { state: why.length ? "off" : "on", gx: r3(gx), gy: r3(gy), open: r3(open), why };
}

export function speechSpans(words, o = {}) {
	const c = { ...EYES, ...o };
	return words.map((w, i) => [w.t - c.pad, Math.min(words[i + 1]?.t ?? Infinity, w.t + c.wordMax) + c.pad]);
}

export function eyesCheck({ frames, words = null, o = {} }) {
	const c = { ...EYES, ...o }, dt = 1 / c.fps;
	const id = pickSpeaker(frames);
	if (id == null) return { status: "skip", reason: "no face in the sampled frames", samples: frames.length };
	const mine = frames.map((f) => ({ t: f.t, face: speakerFace(f, id) }));
	const base = baseline(mine.map((m) => m.face).filter(Boolean), c);
	const others = [...new Set(frames.flatMap((f) => f.faces.map((x) => x.id)).filter((x) => x !== id))]
		.map((p) => ({ id: p, samples: frames.filter((f) => f.faces.some((x) => x.id === p)).length }));
	if (!base) return { status: "skip", reason: "the speaker's eyes are never large enough to judge", speaker: id, samples: frames.length, others };
	const spans = words?.length ? speechSpans(words, c) : null;
	const speaking = (t) => !spans || spans.some(([a, b]) => t >= a && t <= b);
	const rows = mine.map(({ t, face }) => {
		if (!face) return { t, state: "unseen" };
		if (!judgeable(face, c)) return { t, state: "small" };
		return { t, ...judge(face, base, c), box: face.r };
	});
	// stretches of off samples while speaking; a blink inside neither counts nor breaks one
	const intervals = [];
	let run = null;
	const close = () => {
		if (run && run.last - run.first + dt > c.minDur) {
			const from = run.first, to = run.last + dt;
			const said = (words ?? []).filter((w) => w.t >= from - c.pad && w.t <= to).map((w) => w.w).join(" ");
			intervals.push({ from: r2(from), to: r2(to), seconds: r2(to - from), why: [...new Set(run.why)], ...(said ? { words: said } : {}), at: run.at });
		}
		run = null;
	};
	for (const r of rows) {
		if (r.state === "blink") continue;
		if (r.state === "off" && speaking(r.t)) {
			// a stretch that resumes within `merge` s (a pause, one on-lens sample) continues the last one
			const prev = intervals.at(-1);
			if (!run && prev && r.t - prev.to <= c.merge - 1e-9) { intervals.pop(); run = { first: prev.from, last: prev.to - dt, why: [...prev.why], at: prev.at }; }
			run ??= { first: r.t, why: [], at: [] };
			run.last = r.t; run.why.push(...r.why); run.at.push({ t: r2(r.t), box: r.box, gx: r.gx, gy: r.gy });
		} else close();
	}
	close();
	const seen = rows.filter((r) => r.state !== "unseen").length, judged = rows.filter((r) => ["on", "off", "blink"].includes(r.state)).length;
	const rule = "review the speaker’s gaze and consider trimming or using another take";
	return {
		status: intervals.length ? "warn" : "pass", speaker: id, baseline: base, fps: c.fps, speechFrom: spans ? "words" : "every sample (no --words)",
		samples: rows.length, seen, judged, blinks: rows.filter((r) => r.state === "blink").length, others, intervals,
		...(intervals.length ? { message: `${intervals.length} off-lens stretch(es) over ${c.minDur} s while speaking: ${rule}` } : {}),
		rows,
	};
}

const SWIFT_FILE = fileURLToPath(new URL("./eyes.swift", import.meta.url));
const SWIFT = () => process.env.SWIFT ?? "/usr/bin/swift";
export const hasVision = () => process.platform === "darwin" && existsSync(SWIFT());

export function detectGaze(video, o = {}) {
	const c = { ...EYES, ...o }, dir = mkdtempSync(join(tmpdir(), "qa-eyes-"));
	try {
		execFileSync("ffmpeg", ["-v", "error", "-i", video, "-vf", `fps=${c.fps},scale='min(${c.width},iw)':-2`, "-q:v", "3", join(dir, "%05d.jpg")]);
		const out = JSON.parse(execFileSync(SWIFT(), ["-O", SWIFT_FILE, dir], { encoding: "utf8", maxBuffer: 1 << 28 }));
		return out.map((r) => ({ t: r3((parseInt(r.f, 10) - 1) / c.fps), faces: r.faces }));
	} finally { rmSync(dir, { recursive: true, force: true }); }
}

export function eyesSheet(video, intervals, out, size = [1080, 1920]) {
	const rows = intervals.slice(0, 8).map((iv) => {
		const at = iv.at.length <= 4 ? iv.at : [0, 1, 2, 3].map((k) => iv.at[Math.round((k * (iv.at.length - 1)) / 3)]);
		return at.filter((a) => a.box);
	}).filter((r) => r.length);
	if (!rows.length) return null;
	const [W, H] = size, T = 240, inputs = [], parts = [];
	let n = 0;
	rows.forEach((at, ri) => {
		const tiles = at.map((a) => {
			const [x, y, w, h] = a.box, s = Math.min(W, H, Math.round(Math.max(w * W, h * H) * 1.8));
			const cx = Math.round(Math.min(Math.max((x + w / 2) * W - s / 2, 0), W - s)), cy = Math.round(Math.min(Math.max((y + h / 2) * H - s / 2, 0), H - s));
			inputs.push("-ss", String(a.t), "-i", video);
			parts.push(`[${n}:v]scale=${W}:${H},crop=${s}:${s}:${cx}:${cy},scale=${T}:${T},setsar=1[c${n}]`);
			return `[c${n++}]`;
		});
		parts.push(`${tiles.join("")}${tiles.length > 1 ? `hstack=${tiles.length}` : "null"},pad=${4 * T}:${T}:0:0:black[r${ri}]`);
	});
	parts.push(`${rows.map((_, i) => `[r${i}]`).join("")}${rows.length > 1 ? `vstack=${rows.length}` : "null"}[o]`);
	execFileSync("ffmpeg", ["-v", "error", "-y", ...inputs, "-filter_complex", parts.join(";"), "-map", "[o]", "-frames:v", "1", "-q:v", "3", out]);
	return out;
}


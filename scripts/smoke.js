#!/usr/bin/env node
// Smoke-тест встроенных данных сайта: читает index.html и проверяет,
// что все каталоги на месте и согласованы между собой.
'use strict';
const fs = require('fs');
const path = require('path');

function fail(msg) {
  console.error('FAIL: ' + msg);
  process.exit(1);
}

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

function markerValue(marker) {
  const start = html.indexOf('<script type="application/x-' + marker + '">');
  if (start < 0) fail('не найден маркер ' + marker);
  const begin = html.indexOf('>', start) + 1;
  const end = html.indexOf('</script>', begin);
  return html.slice(begin, end).trim();
}

function b64_to_u16(b64) {
  const bin = Buffer.from(b64, 'base64');
  const n = Math.floor(bin.length / 2);
  const out = new Array(n);
  for (let i = 0; i < n; i++) out[i] = bin.readUInt16LE(i * 2);
  return out;
}
function b64_to_i16(b64) {
  const bin = Buffer.from(b64, 'base64');
  const n = Math.floor(bin.length / 2);
  const out = new Array(n);
  for (let i = 0; i < n; i++) out[i] = bin.readInt16LE(i * 2);
  return out;
}
function b64_to_u8(b64) {
  return Array.from(Buffer.from(b64, 'base64'));
}

// --- данные ---
const starsB64 = markerValue('stars');
const raw = Buffer.from(starsB64, 'base64');
const nStars = raw.readUInt16LE(4);
if (nStars < 4000) fail('слишком мало звёзд: ' + nStars);
if (raw.length !== 6 + nStars * 9) fail('размер stars не сходится: ' + raw.length);
console.log('stars:', nStars);

// контролируем Сириус: проверяем, что самая яркая звезда имеет mag <= -1.4
let bestMag = 99;
for (let i = 0; i < nStars; i++) {
  const off = 6 + i * 9;
  const mag = raw[off + 4] / 25 - 2;
  if (mag < bestMag) bestMag = mag;
}
if (Math.abs(bestMag - (-1.44)) > 0.05) fail('Сириус не на месте: mag=' + bestMag);

const names = JSON.parse(markerValue('names'));
if (names.length < 400) fail('слишком мало имён: ' + names.length);

const consts = JSON.parse(markerValue('consts'));
if (consts.abbrs.length < 88) fail('созвездий меньше 88');
const ruCount = consts.ru.filter((x) => x && x.length > 0).length;
if (ruCount < 88) fail('русских названий созвездий меньше 88: ' + ruCount);

const lines = b64_to_u16(markerValue('lines'));
const nFeat = lines[0];
if (nFeat !== consts.abbrs.length) fail('число фигур линий не совпало: ' + nFeat);
let segTotal = 0, p = 1;
for (let f = 0; f < nFeat; f++) {
  const nseg = lines[p++];
  segTotal += nseg;
  p += nseg * 4;
}
if (p !== lines.length) fail('lines: длина не сходится');
if (segTotal < 300) fail('слишком мало сегментов линий: ' + segTotal);
console.log('constellation lines: segs =', segTotal);

const bounds = b64_to_u16(markerValue('bounds'));
if (bounds[0] !== nFeat) fail('bounds: число фигур не совпало');

const mw = b64_to_u16(markerValue('mw'));
if (mw[0] < 1) fail('млечный путь пуст');

const dso = JSON.parse(markerValue('dso'));
if (dso.length < 25) fail('мало объектов глубокого космоса');

const facts = JSON.parse(markerValue('facts'));
if (Object.keys(facts.constellations).length < 88) fail('мало фактов о созвездиях');
if (Object.keys(facts.stars).length < 50) fail('мало фактов о звёздах');

const planets = JSON.parse(markerValue('planets'));
if (planets.order.length !== 9) fail('должно быть 9 светил с планетами');

console.log('dso:', dso.length, '| names:', names.length, '| facts:', Object.keys(facts.stars).length);
console.log('SMOKE OK');

#!/usr/bin/env node
'use strict';

const assert = require('assert');

global.window = {
  URL: URL,
  URLSearchParams: URLSearchParams,
  location: { href: 'file:///site/labs/lab-chaos.html' }
};
global.document = { body: null, addEventListener: function () {} };
require('../assets/lab.js');
const Lab = window.Lab;

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('ok - ' + name);
}

function sequence(seed, count) {
  const r = Lab.rng(seed), out = [];
  for (let i = 0; i < count; i++) out.push(r());
  return out;
}

function bigPowMod(base, exponent, modulus) {
  let result = 1n % BigInt(modulus);
  base = BigInt(base) % BigInt(modulus);
  while (exponent > 0) {
    if (exponent & 1) result = result * base % BigInt(modulus);
    base = base * base % BigInt(modulus);
    exponent = Math.floor(exponent / 2);
  }
  return Number(result);
}

console.log('Lab math tests');

test('rng repeats the same sequence for the same seed', function () {
  assert.deepStrictEqual(sequence(11, 32), sequence(11, 32));
  assert.notDeepStrictEqual(sequence(11, 32), sequence(12, 32));
});

test('rng reset restores the current seed and can replace it', function () {
  const r = Lab.rng(123), first = sequenceFrom(r, 12);
  r.reset();
  assert.deepStrictEqual(sequenceFrom(r, 12), first);
  assert.strictEqual(r.getSeed(), 123);
  Lab.resetRng(r, 456);
  assert.strictEqual(r.getSeed(), 456);
  assert.deepStrictEqual(sequenceFrom(r, 12), sequence(456, 12));
});

test('rng helpers stay inside the seeded stream', function () {
  const a = Lab.rng(8), b = Lab.rng(8);
  for (let i = 0; i < 20; i++) {
    assert.strictEqual(a.int(17), b.int(17));
    assert.strictEqual(a.normal(), b.normal());
    assert.strictEqual(a.pick(['a', 'b', 'c']), b.pick(['a', 'b', 'c']));
  }
  const left = [1, 2, 3, 4, 5], right = [1, 2, 3, 4, 5];
  assert.deepStrictEqual(a.shuffle(left), b.shuffle(right));
});

test('randomSeed returns a uint32 and supports the old-browser fallback', function () {
  const oldCrypto = window.crypto, oldRandom = Math.random;
  try {
    window.crypto = { getRandomValues: function (a) { a[0] = 305419896; return a; } };
    assert.strictEqual(Lab.randomSeed(), 305419896);
    window.crypto = null;
    Math.random = function () { return 0.5; };
    assert.strictEqual(Lab.randomSeed(), 2147483648);
  } finally {
    window.crypto = oldCrypto;
    Math.random = oldRandom;
  }
});

test('sieve marks exactly the primes up to n', function () {
  assert.deepStrictEqual(Array.from(Lab.sieve(0)), [0]);
  assert.deepStrictEqual(Array.from(Lab.sieve(1)), [0, 0]);
  assert.deepStrictEqual(Array.from(Lab.sieve(30)), [
    0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 1, 0,
    0, 0, 1, 0, 0, 0, 0, 0, 1, 0
  ]);
});

test('isPrime handles small values and a larger prime', function () {
  [-3, 0, 1, 4, 9, 25, 49].forEach(function (n) { assert.strictEqual(Lab.isPrime(n), false, String(n)); });
  [2, 3, 5, 7, 31, 97, 104729, 2147483647].forEach(function (n) { assert.strictEqual(Lab.isPrime(n), true, String(n)); });
});

test('gcd handles signs and zero', function () {
  assert.strictEqual(Lab.gcd(54, 24), 6);
  assert.strictEqual(Lab.gcd(-54, 24), 6);
  assert.strictEqual(Lab.gcd(0, 9), 9);
  assert.strictEqual(Lab.gcd(0, 0), 0);
});

test('mulmod handles both number and BigInt paths', function () {
  assert.strictEqual(Lab.mulmod(12, 13, 17), 3);
  const a = 9007199254740991, b = 9007199254740991, m = 94906266;
  assert.strictEqual(Lab.mulmod(a, b, m), Number(BigInt(a) * BigInt(b) % BigInt(m)));
});

test('modpow agrees with BigInt modular exponentiation', function () {
  [[2, 10, 1000], [7, 0, 13], [5, 20, 1], [123456789, 1000, 1000000007]].forEach(function (p) {
    assert.strictEqual(Lab.modpow(p[0], p[1], p[2]), bigPowMod(p[0], p[1], p[2]));
  });
});

test('hist uses half-open bins and ignores values outside the range', function () {
  assert.deepStrictEqual(Lab.hist([0, 0.25, 0.5, 0.75, 1, -1, 2], 0, 1, 4), [1, 1, 1, 1]);
  assert.deepStrictEqual(Lab.hist([], 0, 1, 3), [0, 0, 0]);
});

test('share links restore chaos-game parameters offline', function () {
  window.location.href = 'file:///site/labs/lab-chaos.html?seed=11#stage';
  const url = Lab.shareLink({ seed: 22, m: 4, c: 0.5, N: 50000, color: 1 });
  window.location.href = url;
  assert.deepStrictEqual(Lab.urlParams(), { seed: '22', m: '4', c: '0.5', N: '50000', color: '1' });
  assert.strictEqual(new URL(url).hash, '#stage');
});

test('share links restore random-walk parameters offline', function () {
  window.location.href = 'file:///site/labs/lab-randomwalk.html';
  const state = { seed: 7, envSeed: 9, mode: 'rwre', n: 2000, sigma: 1.5, bias: 0.5 };
  window.location.href = Lab.shareLink(state);
  const restored = Lab.urlParams();
  Object.keys(state).forEach(function (k) { assert.strictEqual(restored[k], String(state[k])); });
});

test('share links restore standard-map parameters offline', function () {
  window.location.href = 'file:///site/labs/lab-standardmap.html';
  window.location.href = Lab.shareLink({ seed: 5, K: 0.97 });
  assert.deepStrictEqual(Lab.urlParams(), { seed: '5', K: '0.97' });
});

test('share-link fallback works without URL APIs and can delete parameters', function () {
  const oldURL = window.URL, oldParams = window.URLSearchParams;
  try {
    window.URL = undefined;
    window.URLSearchParams = undefined;
    window.location.href = 'file:///site/labs/lab-chaos.html?keep=a+b&%73eed=11&seed=old#frag';
    const url = Lab.shareLink({ seed: 22, m: 4, obsolete: null });
    window.URL = oldURL;
    window.URLSearchParams = oldParams;
    const parsed = new URL(url);
    assert.strictEqual(parsed.searchParams.get('keep'), 'a b');
    assert.deepStrictEqual(parsed.searchParams.getAll('seed'), ['22']);
    assert.strictEqual(parsed.searchParams.get('m'), '4');
    assert.strictEqual(parsed.searchParams.get('obsolete'), null);
    assert.strictEqual(parsed.hash, '#frag');
    assert.strictEqual(url.indexOf('%73eed'), -1);
  } finally {
    window.URL = oldURL;
    window.URLSearchParams = oldParams;
  }
});

function sequenceFrom(r, count) {
  const out = [];
  for (let i = 0; i < count; i++) out.push(r());
  return out;
}

console.log(passed + ' tests passed');

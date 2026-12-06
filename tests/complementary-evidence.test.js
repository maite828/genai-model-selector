import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {complementarySummary,complementaryMarkup} from '../src/complementary-evidence.js';
const receipt=JSON.parse(readFileSync(new URL('../evaluation/evidence/arturo-corpus.json',import.meta.url)));
const copy=()=>structuredClone(receipt);
test('The documented corpus keeps detector and reference denominators separate from corpus size',()=>{
 const s=complementarySummary(receipt);
 assert.equal(s.requests,315);assert.equal(s.guard.cases,120);assert.equal(s.reference.cases,40);
 assert.equal(s.reference.passed_assertions,122);assert.equal(s.guard.confusion.FN,0);
});
test('Missing evidence and a partial diagnostic cannot be presented as a verified zero',()=>{
 assert.equal(complementarySummary({ready:false}),null);
 const r=copy();delete r.guard_diagnostic.confusion.FN;assert.equal(complementarySummary(r),null);
 assert.match(complementaryMarkup(null),/no está disponible/);
});
test('Inconsistent partition and confusion totals fail closed',()=>{
 const a=copy();a.partitions.P3.requests++;assert.equal(complementarySummary(a),null);
 const b=copy();b.guard_diagnostic.confusion.TP++;assert.equal(complementarySummary(b),null);
 const c=copy();c.reference_calibration.passed_cases=41;assert.equal(complementarySummary(c),null);
});
test('An incompatible independence claim is not silently described by the old disclaimer',()=>{
 const r=copy();r.guard_diagnostic.independent_annotation=true;assert.equal(complementarySummary(r),null);
});
test('Receipt strings cannot inject markup and the date must exist',()=>{
 const a=copy();a.received_date_local='<img src=x onerror=alert(1)>';assert.equal(complementarySummary(a),null);
 const b=copy();b.received_date_local='2026-02-31';assert.equal(complementarySummary(b),null);
 const c=copy();c.scope='<script>alert(1)</script>';assert.doesNotMatch(complementaryMarkup(complementarySummary(c)),/<script>/);
});

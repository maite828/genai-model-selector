import test from 'node:test';
import assert from 'node:assert/strict';
import {phaseSummaries,phaseMarkup} from '../src/evaluation-summary.js';
test('Completed captures keep unknown grades and operational abstentions separate',()=>{
 const s=phaseSummaries({P2:{attempted:50},P2_quality:{rated:49,unrated:1,disabled_families:['reasoning','writing']},P3:{released:true,attempted:150,ready:true},P3_quality:{rated:147,unrated:3},P3_op:{recorded:30,planned:30,completed:18,abstentions:12,truncated:0}});
 assert.equal(s[0].detail,'49 con nota; 1 sin nota.');assert.equal(s[1].detail,'147 con nota; 3 sin nota.');assert.match(s[2].detail,/18 ejecuciones completadas; 12 abstenciones/);
});
test('Missing phase evidence is not a completed phase or an inferred zero',()=>{
 const s=phaseSummaries({P2:{},P3:{released:false}});assert.match(s[0].metric,/—/);assert.equal(s[1].metric,'Prueba sin liberar');assert.equal(s[2].metric,'Sin registro verificado');assert.doesNotMatch(phaseMarkup({}),/NaN|undefined|0 ejecuciones/);
});
test('Names in phase records are rendered as text',()=>{
 assert.doesNotMatch(phaseMarkup({P2_quality:{disabled_families:['<script>bad()</script>']}}),/<script>/);
});

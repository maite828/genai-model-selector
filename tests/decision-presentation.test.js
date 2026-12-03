import test from 'node:test';
import assert from 'node:assert/strict';
import {decisionPresentation,rankingObserved,qualityReference,sampleLabel} from '../src/decision-presentation.js';
test('A clarification is visible even when the preliminary catalogue has eligible rows',()=>{
 const r={status:'abstained',selected:null,candidates:[{eligible:true}],agent:{status:'needs_clarification'},workflow:{status:'needs_clarification',steps:[{tools:['analyze_request']}]}};
 assert.equal(decisionPresentation(r).badge,'Aclaración necesaria');assert.equal(rankingObserved(r),false);
});
test('An unknown attempt cannot become successful just because a model was selected',()=>{
 assert.equal(decisionPresentation({selected:{id:'local'},execution:{status:'failed',outcome_unknown:true},workflow:{status:'failed'}}).kind,'failed');
});
test('Verification failure overrides a provider completion',()=>{
 assert.equal(decisionPresentation({execution:{status:'completed'},workflow:{status:'failed'}}).kind,'failed');
});
test('Completion and preview remain different outcomes',()=>{
 assert.equal(decisionPresentation({selected:{},workflow:{status:'selected'}}).kind,'selected');
 assert.equal(decisionPresentation({selected:{},execution:{status:'completed'},workflow:{status:'completed'}}).kind,'completed');
});
test('Availability inspection alone is not a ranking event',()=>{
 assert.equal(rankingObserved({workflow:{steps:[{tools:['inspect_candidates']}]}}),false);
 assert.equal(rankingObserved({workflow:{steps:[{tools:['rank_candidates']}]}}),true);
});
test('Quality is a score on its original scale, with unknown distinct from zero',()=>{
 assert.equal(qualityReference(.91),'0,910');assert.equal(qualityReference(null),'N/D');assert.equal(qualityReference(0),'0,000');
});
test('Sample counts come from the catalogue rather than an assumed twenty',()=>{
 assert.equal(sampleLabel({quality_samples:{code:7,writing:12}}),'n=7–12/familia');assert.equal(sampleLabel({}),'n sin informar');
});
test('Analyst failure is not displayed as an empty admissible set',()=>{
 assert.equal(decisionPresentation({agent:{status:'failed'},status:'abstained'}).kind,'analysis_failed');
});

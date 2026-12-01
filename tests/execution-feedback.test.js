import test from 'node:test';
import assert from 'node:assert/strict';
import {executionFailure} from '../src/execution-feedback.js';

const failed={selected:null,status:'abstained',candidates:[{eligible:true},{eligible:true}],constraints:{output_tokens:512},workflow:{status:'failed',reason:'truncated_response'},execution:{status:'failed',reason:'truncated_response',attempts:[{model:'llama3.2:latest',output_tokens:512}]}};
test('Truncated generation with two eligible models is distinguished from an empty candidate set',()=>{
 const status=executionFailure(failed);
 assert.equal(status.badge,'Respuesta incompleta');assert.match(status.message,/512 tokens/);
 assert.match(status.message,/2 candidatos admisibles/);assert.match(status.message,/llama3.2/);
 assert.doesNotMatch(status.eyebrow,/SIN CANDIDATOS/);
});
test('Eligibility alone does not turn a failed generation into success',()=>{
 assert.equal(executionFailure({...failed,execution:{status:'failed',reason:'empty_response'}}).badge,'No completado');
});
test('Uncertain outcomes give no instruction to retry automatically',()=>{
 const status=executionFailure({...failed,execution:{status:'failed',reason:'timeout',outcome_unknown:true}});
 assert.match(status.message,/No se conoce/);assert.match(status.message,/no se repite automáticamente/);
});
test('Selection abstention and successful generation retain their own presentation',()=>{
 assert.equal(executionFailure({status:'abstained',candidates:[],workflow:{status:'abstained'}}),null);
 assert.equal(executionFailure({selected:{id:'local'},execution:{status:'completed'},workflow:{status:'completed'}}),null);
});
test('Analyst failure remains an analysis error rather than a generation error',()=>{
 assert.equal(executionFailure({workflow:{status:'failed'},agent:{status:'failed'}}),null);
});

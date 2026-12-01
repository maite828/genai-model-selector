import test from 'node:test';
import assert from 'node:assert/strict';
import {formatResponse} from '../src/response-format.js';
test('AI lists, emphasis and inline code become readable semantic markup',()=>{
 const html=formatResponse('## Resumen\n1. **Ventaja**: compartir.\n2. Usar `datos`.\n\n- Límite');
 assert.match(html,/<h3>Resumen<\/h3>/);assert.match(html,/<ol start="1">/);
 assert.match(html,/<strong>Ventaja<\/strong>/);assert.match(html,/<code>datos<\/code>/);assert.match(html,/<ul><li>Límite<\/li><\/ul>/);
});
test('Fenced code preserves whitespace and special characters',()=>{
 assert.equal(formatResponse('```python\n  a < b\n```'),'<pre><code>  a &lt; b</code></pre>');
});
test('Model HTML and event handlers never become executable markup',()=>{
 const html=formatResponse('<img src=x onerror=alert(1)>\n**<script>alert(1)</script>**\n`<svg onload=alert(1)>`');
 assert.doesNotMatch(html,/<(?:img|script|svg)\b/i);assert.match(html,/&lt;img/);assert.match(html,/&lt;script/);
});
test('Code blocks cannot escape their wrapper',()=>{
 const html=formatResponse('```\n</code></pre><img src=x onerror=alert(1)>\n```');
 assert.doesNotMatch(html,/<img/);assert.match(html,/&lt;\/code&gt;/);
});
test('JSON stays literal and is never treated as HTML or Markdown',()=>{
 assert.equal(formatResponse('{"x":"**bold** <img>"}','json'),'<pre><code>{&quot;x&quot;:&quot;**bold** &lt;img&gt;&quot;}</code></pre>');
});
test('An unfinished code fence displays the complete remaining text',()=>{
 assert.equal(formatResponse('```\nprint(1)\n'),'<pre><code>print(1)\n</code></pre>');
});
test('Unsafe Markdown links stay literal without clickable or embedded URLs',()=>{
 assert.doesNotMatch(formatResponse('[run](javascript:alert(1)) ![x](https://example.org/a)'),/<a\b|<img\b/);
});

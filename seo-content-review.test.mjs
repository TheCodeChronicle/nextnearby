import {test} from 'node:test';
import assert from 'node:assert/strict';
import {contentSignal,contentReview} from './seo-content-review.mjs';
test('review ignores non-main content, navigation, scripts and markup',()=>{
 assert.deepEqual(contentSignal('<header>Header text</header><main><nav>menu menu</nav><script>ignored()</script><h1>Local project</h1><p>Reported stage.</p></main>'),{words:4,key:'local project reported stage'});
 assert.equal(contentSignal('<body>no main</body>'),null);
});
test('exact main text duplicates are flagged but distinct places are separate',()=>{
 const rows=[{route:'/a/',html:'<main><p>Project in Clayton</p></main>'},{route:'/b/',html:'<main>Project in Clayton</main>'},{route:'/c/',html:'<main>Project in Dunn</main>'}];
 const review=contentReview(rows);
 assert.equal(review.shortMain.length,3);
 assert.deepEqual(review.duplicateMain,[{routes:['/a/','/b/']}]);
});

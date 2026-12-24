// Editable starting sheets. The user's next visit opens their saved workbook.
(() => {
  const shape = (id,x,y,title,cat='Proposed',type='process',sheetId) =>
    ({id,x,y,title,cat,shape:type,sheetId,compact:true});
  const note = (id,x,y,note,paper,chapter,width=290,height=222) =>
    ({id,x,y,title:'Sticky note',shape:'sticky',note,paper,chapter,width,height});
  const sheet = (id,name,color,nodes=[],links=[]) => ({id,name,color,graph:{nodes,links}});
  const route = (a,b,points=[],label='',offset=[0,0],from='right',to='left') =>
    [a,b,label,{from,to,points,...(label ? {offset,fontSize:19,labelWidth:268} : {})}];

  // Custom layouts for the talks and their worked examples.
  function talkDiagram(layout,nodes,links) {
    const frame = (id,x,y,title,paper) => ({
      id,x,y,title,paper,shape:'group',width:282,height:509,fontSize:22
    });
    // Compare the two possible outcomes of one action in different states.
    function outcomes(action,first,second) {
      nodes.push(shape('action',0,95,action,'Existing','terminal'));
      [first,second].forEach(([condition,result],i)=>{
        nodes.push(shape('case'+i,325,i*190,condition),
          shape('result'+i,650,i*190,result,i ? 'Question' : 'Later'));
        links.push(route('action','case'+i),route('case'+i,'result'+i));
      });
    }
    if (layout==='compaction') {
      nodes.push(frame('before',0,0,'Current session','Blue'),
        frame('after',674,0,'Fresh session','Mint'),
        shape('tools',22,55,'Instructions and tools','Existing'),
        shape('work',22,206,'Search, edit and test'),
        shape('save',22,357,'Summarize progress'),
        shape('handoff',359,357,'progress.md','Question','document'),
        shape('review',359,206,'Check facts and gaps','Question'),
        shape('setup',696,55,'Instructions and tools','Existing'),
        shape('load',696,206,'Read progress.md'),
        shape('next',696,357,'Run the next check','Later'));
      for (const [a,b] of [['tools','work'],['work','save'],['setup','load'],['load','next']])
        links.push(route(a,b,[],'',[0,0],'bottom','top'));
      links.push(route('save','handoff'),route('handoff','review',[],'',[0,0],'top','bottom'),route('review','load'));
    } else if (layout==='research-plan-implement') {
      const phases=[
        ['Research','Trace one date','Verified facts'],
        ['Plan','Choose the fix','Decision and tests'],
        ['Implement','Apply the change','Patch and results']
      ];
      phases.forEach(([name,task,result],i)=>{
        const x=i*340;
        nodes.push({...frame('phase'+i,x,0,name,['Blue','Lilac','Mint'][i]),height:390},
          shape('task'+i,x+22,56,task,'Existing'),
          shape('result'+i,x+22,236,result,i===2?'Later':'Proposed','document'));
        links.push(route('task'+i,'result'+i,[],'',[0,0],'bottom','top'));
        if (i) links.push(route('result'+(i-1),'task'+i,[[x-29,300],[x-29,120]]));
      });
    } else if (layout==='research-handoff') {
      nodes.push(shape('research',0,0,'research.md','Existing','document'),
        shape('intent',0,190,'PRD, ticket or bug report','Question','document'),
        shape('create',345,95,'/create_plan','Later'),
        shape('plan',690,95,'plan.md','Proposed','document'));
      links.push(route('research','create'),route('intent','create'),route('create','plan'));
    } else if (layout==='alignment') {
      outcomes('Lock during a paste',['Check again at insert','Image stays off sheet'],['Check only at start','Image appears']);
    } else if (layout==='repo-compression') {
      const columns=[
        ['Codebase','Board files','Image paste code','Blue'],
        ['Compression','Write a repo guide','Trace addImages()','Lilac'],
        ['Context window','Start in editor.js','Two lock checks','Mint']
      ];
      columns.forEach(([name,top,bottom,color],i)=>{
        const x=i*340;
        nodes.push({...frame('column'+i,x,0,name,color),height:390},
          shape('guide'+i,x+22,56,top,'Existing'),
          shape('trace'+i,x+22,236,bottom,i===2?'Later':'Proposed'));
        if (i) links.push(route('guide'+(i-1),'guide'+i),route('trace'+(i-1),'trace'+i));
      });
    } else if (layout==='context-routing') {
      nodes.push(shape('rules',0,0,'Read all required guidance','Existing'),
        shape('inspect',310,0,'Inspect local evidence'),
        shape('gap',620,0,'Name any open decision'),
        shape('need',930,0,'Need extra advice?','Question','decision'),
        shape('continue',1280,0,'Continue','Later','terminal'),
        shape('guide',930,246,'Read one optional guide'),
        shape('reassess',620,246,'Reassess the decision'));
      links.push(route('rules','inspect'),route('inspect','gap'),route('gap','need'),
        ['need','continue','No',{from:'right',to:'left',fontSize:22,labelWidth:50}],
        ['need','guide','Yes',{from:'bottom',to:'top',fontSize:22,labelWidth:56,offset:[38,21]}],
        route('guide','reassess',[],'',[0,0],'left','right'),
        route('reassess','gap',[],'',[0,0],'top','bottom'));
    } else if (layout==='context-worker') {
      nodes.push({...frame('parent',0,0,'Main agent','Blue'),height:393},
        {...frame('worker',345,0,'Subagent · Separate context','Mint'),width:620,height:393},
        shape('ask',22,58,'Locate the image lock check','Existing'),
        shape('find',367,58,'Find paste, drop and upload'),
        shape('read',705,58,'Trace each caller'),
        shape('proof',705,239,'All three call addImages()'),
        shape('report',367,239,'Return file and line numbers','Question','document'),
        shape('verify',22,239,'Verify both lock checks','Later'));
      links.push(route('ask','find'),route('find','read'),route('read','proof',[],'',[0,0],'bottom','top'),
        route('proof','report',[],'',[0,0],'left','right'),route('report','verify',[],'',[0,0],'left','right'));
    } else if (layout==='budget') {
      outcomes('Before a hard decision',['Facts are easy to find','Continue the task'],['Logs bury the facts','Keep the evidence and start fresh']);
    } else if (layout==='trajectory') {
      outcomes('Date looks wrong',['10 May in storage','Trace the display step'],['Assume a parser bug','Edit the parser again']);
    } else if (layout==='indirect-dependency') {
      outcomes('Move Reader?',['Trace the helper’s imports','Find Hadoop and rethink the move'],['Check Reader’s imports only','Miss the link to Hadoop']);
    } else if (layout==='review-queue') {
      outcomes('Ten patches ready',['Each includes a replay','Judge the results'],['Each says “done”','Recheck ten fixes by hand']);
    } else if (layout==='leverage') {
      outcomes('QA plan misses a risk',['Add a shared check','Future plans cover the risk'],['Fix this plan once','The next plan can miss it']);
    } else if (layout==='lint-message') {
      outcomes('Direct fetch call',['“Use the client with a timeout”','Change the call and retest'],['“Invalid request”','Search for the rule']);
    } else if (layout==='review-comments') {
      outcomes('Two comments',['Reload loses data','Reproduce and fix'],['Rename four functions?','Weigh the benefit']);
    } else if (layout==='time-saved') {
      outcomes('25 min per fix',['5 min coding + 2 min replay','7 min · Save 18'],['2.5 min coding + 20 min manual QA','22.5 min · Save 2.5']);
    } else if (layout==='continue') {
      outcomes('Agent pauses',['How do I test it?','Give it the command'],['Refund shipping too?','Ask the policy owner']);
    } else if (layout==='refund-scope') {
      nodes.push({...frame('orders',0,0,'orders/','Blue'),height:382},
        {...frame('refunds',344,0,'payments/refunds/','Mint'),width:612,height:382},
        shape('request',22,56,'Request a refund','Existing'),
        shape('public',366,56,'Public · refund()'),
        shape('private',696,56,'Private · Round in cents','Question'),
        shape('remainder',696,230,'Assign the remainder','Question'),
        shape('return',366,230,'Return the amount'),
        shape('show',22,230,'Display the result','Later'));
      links.push(route('request','public'),route('public','private'),
        route('private','remainder',[],'',[0,0],'bottom','top'),
        route('remainder','return',[],'',[0,0],'left','right'),
        route('return','show',[],'',[0,0],'left','right'));
    } else if (layout==='predict') {
      outcomes('New database query',['Same helper in every module','Follow the example'],['Three different styles','Which one fits?']);
    } else if (layout==='review-cycle') {
      nodes.push(shape('feedback',0,90,'Recurring review comment','Existing'),
        shape('rule',322,90,'Write the standard','Proposed','document'),
        shape('lint',644,0,'Check a known pattern'),
        shape('review',644,180,'Ask a specialist'),
        shape('author',966,90,'Author sees the finding','Later'));
      links.push(route('feedback','rule'),route('rule','lint'),route('rule','review'),
        route('lint','author'),route('review','author'),
        route('author','feedback',[[1085,382],[119,382]],'Review the next batch',[0,0],'bottom','bottom'));
    } else if (layout==='token-share') {
      const uses=['Plan and document','Write the code','Run agents in CI'];
      uses.forEach((use,i)=>{
        const x=i*304;
        nodes.push({...frame('share'+i,x,0,'About ⅓',['Blue','Lilac','Mint'][i]),height:210},
          shape('use'+i,x+22,57,use,['Existing','Proposed','Later'][i]));
      });
    } else if (layout==='missing-cent') {
      nodes.push(shape('root',0,90,'Project root','Existing'),
        shape('catalog',323,178,'catalog/ · Skip','Existing'),
        shape('payments',323,0,'payments/'),
        shape('refunds',646,0,'refunds/'),
        shape('cents',646,178,'Last unit gets the remainder','Question'),
        shape('amounts',969,178,'333 + 333 + 334 = 1,000 cents','Later'),
        shape('test',969,0,'Retry · Still 1,000 cents','Later'));
      links.push(route('root','catalog'),route('root','payments'),route('payments','refunds'),
        route('refunds','cents',[],'',[0,0],'bottom','top'),route('cents','amounts'),
        route('amounts','test',[],'',[0,0],'top','bottom'));
    } else if (layout==='context-effort') {
      nodes.push(shape('scope',0,240,'Task scope','Existing','terminal'));
      const choices=[
        ['Small fix','Ask directly'],
        ['Small feature','Make a short plan'],
        ['Several repositories','Research, plan, build in phases'],
        ['Large refactor','Repeat for each part']
      ];
      choices.forEach(([scope,approach],i)=>{
        nodes.push(shape('scope'+i,340,160*i,scope),shape('action'+i,680,160*i,approach,'Later'));
        links.push(route('scope','scope'+i),route('scope'+i,'action'+i));
      });
    } else if (layout==='harness-map') {
      nodes.push(shape('block',0,178,'Agent is blocked','Existing','terminal'));
      const choices=[
        ['Unclear outcome','Decide the rule','sequence'],
        ['Missing tool','Enable the check','tools'],
        ['Skipped a step','Define done','qa-plan']
      ];
      choices.forEach(([reason,action,target],i)=>{
        nodes.push(shape('reason'+i,330,i*178,reason,i===0?'Question':'Proposed'),
          shape('action'+i,660,i*178,action,'Later','process',target));
        links.push(route('block','reason'+i),route('reason'+i,'action'+i));
      });
    } else if (layout==='dune') {
      nodes.push(frame('services',0,0,'App framework','Blue'),
        frame('rules',674,0,'Development rules','Mint'),
        shape('dune',359,190,'Dune','Existing','terminal'));
      const services=['Navigation','Rendering','IPC · Messaging'];
      const rules=['One folder per feature','Strict import bans','No comments in code'];
      services.forEach((name,i)=>{
        const y=55+i*145;
        nodes.push(shape('service'+i,22,y,name),shape('rule'+i,696,y,rules[i],'Later'));
        links.push(route('service'+i,'dune'),route('rule'+i,'dune',[],'',[0,0],'left','right'));
      });
    } else if (layout==='directories') {
      nodes.push({...shape('renderer',22,0,'electron-renderer/'),fontSize:21},
        {...shape('main',696,0,'electron-main/','Existing'),fontSize:21},
        shape('types',359,0,'shared/ · Types','Later'),
        frame('ui',0,159,'Interface folders','Blue'),
        frame('app',674,159,'App folders','Rose'),
        shape('allowed',359,161,'Pass this check','Later','terminal'),
        shape('boundary',359,349,'Import across sides?','Question','decision'),
        shape('blocked',359,537,'Block even type imports','Question'));
      ['features/','client/','primitives/'].forEach((name,i)=>{
        nodes.push(shape('ui'+i,22,214+i*145,name));
      });
      ['startup/','notifications/','update/'].forEach((name,i)=>{
        nodes.push(shape('app'+i,696,214+i*145,name,'Existing'));
      });
      links.push(route('renderer','types'),route('main','types',[],'',[0,0],'left','right'),
        ['boundary','allowed','No',{from:'top',to:'bottom',labelWidth:50,fontSize:22,offset:[35,21]}],
        ['boundary','blocked','Yes',{from:'bottom',to:'top',labelWidth:55,fontSize:22,offset:[37,21]}]);
    } else if (layout==='hot-path') {
      nodes.push({...shape('file',0,85,'src/sim/tick.hot.ts','Existing','document'),fontSize:20},
        shape('tick',406,0,'Runs every tick'),shape('cost',406,170,'No allocations','Question'));
      links.push(route('file','tick'),route('file','cost'));
    } else if (layout==='markdown') {
      nodes.push(shape('change',0,174,'A menu opens too early','Existing'),
        shape('decision',342,174,'What goes in the .md file?','Question','decision'),
        shape('guess',342,0,'“Always wait 200 ms”','Question'),
        shape('spread',690,0,'Another agent copies the delay','Question'),
        shape('goal',342,350,'“Wait for the items to load”','Proposed'),
        shape('test',690,350,'Test fast and slow responses','Later'));
      links.push(route('change','decision'),
        ['decision','guess','',{from:'top',to:'bottom'}],route('guess','spread'),
        ['decision','goal','',{from:'bottom',to:'top'}],route('goal','test'));
    } else if (layout==='driver') {
      nodes.push(shape('map',0,0,'Feature map · What to check','Existing'),
        shape('cli',0,186,'CLI · How to run it','Existing'),
        shape('check',330,93,'Add a sticky and reopen the sheet'),
        shape('proof',660,93,'Compare the saved text','Later'));
      links.push(route('map','check'),route('cli','check'),route('check','proof'));
    } else if (layout==='watched' || layout==='protection') {
      const watch = layout==='watched';
      nodes.push(shape('a',0,82,watch?'Unwatched':'Editable','Existing','terminal'),
        shape('b',460,82,watch?'Watched':'Protected',watch?'Later':'Question','terminal'));
      links.push(['a','b',watch?'Click checkbox':'Protect',{from:'right',to:'left',fontSize:22,labelWidth:204}],
        route('b','a',[[579,12],[119,12]],watch?'Click again':'Unprotect',[0,0],'top','top'));
      if (!watch) {
        nodes.push(shape('add',0,303,'One new sticky','Later'),shape('keep',460,303,'No change','Existing'));
        for (const [a,b] of [['a','add'],['b','keep']]) {
          links.push([a,b,'Press N',{from:'bottom',to:'top',fontSize:22,labelWidth:106,offset:[68,22]}]);
        }
      }
    } else if (layout==='pyramid') {
      // Resizable sticky notes keep each tier editable while preserving the taper.
      const layers=[
        ['Codebase · APIs, architecture and refactoring','Mint'],
        ['Static analysis · Lint, types and CI','Blue'],
        ['Verification · Runtime and formal','Lilac'],
        ['Prose · Rules and skills','Yellow'],
        ['Human review','Rose']
      ];
      layers.forEach(([label,paper],i)=>{
        nodes.push({...note('tier'+i,285+74*i,132*i,label,paper,undefined,860-148*i,118),fontSize:28});
      });
      nodes.push(shape('low',0,0,'Lower repeat cost','Existing','terminal'),
        shape('high',0,518,'Higher repeat cost','Question','terminal'));
      links.push(route('low','high',[],'',[0,0],'bottom','top'));
    } else if (layout==='factory') {
      const starts=['Low trust · You start','High trust · You start','Factory · Release triggers work'];
      starts.forEach((start,i)=>{
        const y=i*226;
        nodes.push(shape('start'+i,0,y,start,i===2?'Later':'Existing'),
          shape('build'+i,327,y,'Agent writes code'),
          shape('check'+i,654,y,i===0?'Human verifies':'Agent verifies',i===0?'Question':'Later'));
        links.push(route('start'+i,'build'+i),route('build'+i,'check'+i),
          route('check'+i,'build'+i,[[773,y+163],[446,y+163]],'Issues found',[0,41],'bottom','bottom'));
      });
    } else if (layout==='autosave') {
      outcomes('B saves Friday',['Same revision','Friday saved'],['A saved Tuesday','Save blocked · Tuesday stays']);
    } else if (layout==='contract') {
      outcomes('Paste an image',['Editable sheet','Add one image'],['Protected sheet','Keep the sheet unchanged']);
    } else if (layout==='regression') {
      nodes.push(shape('patch',0,94,'Build or revise','Existing'),
        shape('new',333,0,'New feature · Can I paste?'),
        shape('old',333,188,'Existing rule · Does the lock hold?'),
        shape('check',666,94,'Both pass?','Question','decision'),
        shape('pass',1026,94,'Ready for review','Later','terminal'));
      links.push(route('patch','new'),route('patch','old'),route('new','check'),route('old','check'),
        ['check','pass','Yes',{from:'right',to:'left',fontSize:22,labelWidth:62}],
        route('check','patch',[[785,389],[119,389]],'No · Fix and retry',[0,-4],'bottom','bottom'));
    } else if (layout==='handoff') {
      outcomes('v1 approved',['v1 still current','v1 can proceed'],['v2 now current','Check v2 first']);
    }
  }

  // Give each lesson its own workbook. The original seven patterns already
  // have sheets in the main workbook, so keep using those IDs and edits.
  function diagram(section) {
    const flow = section.flow;
    const nodes = [], links = [];
    if (flow.layout) {
      talkDiagram(flow.layout,nodes,links);
    } else if (flow.branches) {
      const y = (flow.branches.length - 1) * 85;
      nodes.push(shape('start',0,y,flow.start,'Existing'), shape('end',700,y,flow.end,'Later'));
      flow.branches.forEach((label,i) => {
        const id = 'path'+i;
        nodes.push(shape(id,350,170*i,label));
        links.push(route('start',id),route(id,'end'));
      });
    } else {
      const steps = flow.steps || flow;
      steps.forEach((label,i) => {
        const cat = i===0 ? 'Existing' : i===steps.length-1 ? 'Later' : 'Proposed';
        nodes.push(shape('step'+i,320*i,0,label,cat));
        if (i) links.push(route('step'+(i-1),'step'+i));
      });
      if (flow.retry) {
        const i=flow.retryFrom ?? steps.length-1;
        links.push(route('step'+i,'step0',[[320*i+119,208],[119,208]],flow.retry,[0,0],'bottom','bottom'));
      }
    }
    return sheet(section.id,section.title.slice(0,64),'#8ed4c1',nodes,links);
  }
  const lessonId = new URLSearchParams(location.search).get('lesson');
  const lesson = window.lessons?.find(item => item.id === lessonId);
  if (lesson && lesson.id !== 'patterns') {
    // Supporting examples keep their original sheet IDs and saved edits.
    const parts = lesson.sections.concat(lesson.sections.flatMap(s=>s.examples || []));
    const sheets = parts.filter(s=>s.flow).map(diagram);
    document.querySelector('.project a[href="notes.html"]').href += '#'+lesson.id;
    window.startFlowBoard({
      id:'lesson-'+lesson.id, title:lesson.title, version:2, activeId:sheets[0].id, sheets,
      lessonAdditions:parts.filter(s=>s.flow?.layout || s.addToBoard).map(s=>s.id)
    });
    return;
  }

  // All five paths share a trunk on each side of the pattern column.
  const routes = [
    ['single','Single thread','Simple'],
    ['verify','1. Builder + verifier','Medium'],
    ['split','2. Parallel lanes','Independent parts'],
    ['best','3. Best of N','Hard · Automated tests'],
    ['council','4. Council of models','Hard · Open-ended']
  ];
  const choose = sheet('choose','Choosing the right pattern','#7eaef2',[
    shape('task',0,320,'Task','Existing','terminal'),
    shape('large',960,320,'Large change?','Question','decision'),
    shape('review',1310,145,'5. Specialist reviewers'),
    shape('done',1310,320,'Done','Later','terminal'),
    note('test-tip',1000,556,'Best of N · Automated tests\n\nRun the same tests on every attempt. Extra tries help less when you can’t reliably pick a winner.','Yellow',250,408,205)
  ],[
    ['large','review','Yes',{from:'top',to:'left',points:[[1079,209]],offset:[30,0],fontSize:19,labelWidth:52}],
    ['large','done','No',{from:'right',to:'left',fontSize:19,labelWidth:46}],
    ['review','done','',{from:'bottom',to:'top'}]
  ]);
  routes.forEach(([id,name,label],i)=>{
    const y=i*160, dy=y-320;
    choose.graph.nodes.push(shape(id,610,y,name,i===0?'Existing':'Proposed','process',id==='best'?'best-of-n':undefined));
    // Labels follow the midpoint of each path, including any vertical leg.
    choose.graph.links.push(route('task',id,dy ? [[280,384],[280,y+64]] : [],label,[22+Math.abs(dy)/2,Math.sign(dy)*Math.max(0,Math.abs(dy)/2-144)]));
    choose.graph.links.push(route(id,'large',dy ? [[899,y+64],[899,384]] : []));
  });

  const summaries = [
    ['Builder + verifier','One agent builds. A second agent with fresh context checks the result against the original brief.','Blue',104],
    ['Parallel lanes','Give each agent an independent part. Keep edits separate and check that the parts work together.','Mint',152],
    ['Best of N','Run several attempts in parallel. Automated tests make it much easier to pick a reliable winner.','Yellow',225],
    ['Council of models','For open-ended decisions, collect proposals from different models, hide the authors and vote.','Lilac',306],
    ['Specialist reviewers','Give each reviewer a focus. Combine findings on usability, security, edge cases and simplicity.','Rose',417],
    ['Verbatim instructions','Quote the original request when delegating. A coordinator can lose details by paraphrasing.','Blue',615],
    ['Super team loop','Council → builder → verifier → specialist reviewers. Fix and repeat. The full loop is YK’s own suggestion.','Mint',663],
    ['Coordination tax','When each step depends on the last, more agents can slow things down. Start simple.','Yellow',56]
  ];
  const notes = sheet('patterns','7 patterns','#bfe7d8',summaries.map(([title,body,color,time],i)=>
    note('chapter-'+time,(i%4)*312,Math.floor(i/4)*264,(i<7?(i+1)+'. ':'')+title+'\n\n'+body,color,time,290,242)));

  const best = sheet('best-of-n','Best of N','#ffdc78',[
    shape('brief',0,190,'One task','Existing','terminal'),
    shape('a',365,0,'Attempt A'),
    shape('b',365,190,'Attempt B'),
    shape('c',365,380,'Attempt C'),
    shape('tests',750,190,'Run the same automated tests','Question'),
    shape('winner',1120,190,'Keep the best passing result','Later','terminal'),
    note('example',730,396,'Example · Chess engines\n\nPlay each engine against the same opponents. Compare the results under the same conditions.','Yellow',250,314,223),
    note('question',1070,396,'Choosing a winner\n\nWhat can the tests measure? If no attempt passes, what needs a human decision?','Mint',undefined,314,223)
  ], ['a','b','c'].flatMap(id=>[route('brief',id),route(id,'tests')]).concat([route('tests','winner')]));

  // Keep each branch editable, including the individual handoffs.
  function parallel(id,name,input,dispatch,workers,collect,tip,time) {
    const nodes = [
      shape('input',0,190,input,'Existing','terminal'),
      shape('send',320,190,dispatch,'Existing'),
      shape('collect',1110,190,collect,'Later','terminal'),
      note('tip',140,410,tip,'Mint',time,420,188)
    ];
    const links = [route('input','send')];
    workers.forEach((title,i)=>{
      const key='lane-'+i, y=190*i;
      nodes.push(shape(key,715,y,title));
      links.push(route('send',key,i===1?[]:[[635,254],[635,y+64]]),
                 route(key,'collect',i===1?[]:[[1030,y+64],[1030,254]]));
    });
    return sheet(id,name,'#8ed4c1',nodes,links);
  }
  const verbatim = parallel('verbatim','Verbatim instructions','Your exact prompt','Main thread sends original text',
    ['Worker 1 · exact text','Worker 2 · exact text','Worker 3 · exact text'],'Main thread collects results',
    'Keep the original brief intact. Give each worker a separate assignment underneath it. Skip intermediate summaries.',615);
  const lanes = parallel('lanes','Parallel lanes','Shared brief','Agree on fields and examples',
    ['Build the API','Build the view','Write usage examples'],'Integrate and test',
    'Before splitting up, agree on one sample input and its expected output. Give each person separate files to edit.',152);
  const council = parallel('council','Council of models','Design question','Share constraints and decision criteria',
    ['Model A · proposal','Model B · proposal','Model C · proposal'],'Hide names and vote',
    'Collect independent proposals before sharing them. Record the reasoning behind the vote and any unresolved tradeoffs.',306);
  const reviewers = parallel('reviewers','Specialist reviewers','One change','Share the same diff and brief',
    ['Security review','Usability review','Edge cases and tests'],'Merge findings',
    'Remove duplicates. Link each issue to an example and agree on which fixes block release.',417);

  function loop(id,name,steps,tip,time) {
    const nodes = steps.map(([title,target],i)=>shape('step'+i,330*i,80,title,
      i===0?'Existing':'Proposed','process',target));
    const x=steps.length*330;
    nodes.push(shape('check',x,80,'Ready?','Question','decision'),
      shape('done',x,340,'Deliver result','Later','terminal'),
      note('tip',0,285,tip,'Yellow',time,465,190));
    const links=steps.map((_,i)=>route('step'+i,i===steps.length-1?'check':'step'+(i+1)));
    links.push(route('check','done',[],'Yes',[34,0],'bottom','top'),
      route('check','step1',[[x+119,-30],[449,-30]],'No · fix and retry',[0,-22],'top','top'));
    return sheet(id,name,'#ffdc78',nodes,links);
  }
  const verify = loop('verify','Builder + verifier',[['Original brief'],['Build or revise'],['Independent check']],
    'Start the verifier with fresh context. Compare the work to the original brief. Return a failing example if a fix is needed.',104);
  const team = loop('team','Super team loop',[['Agree on design','council'],['Build and verify','verify'],['Specialist reviews','reviewers']],
    'Open a linked step to explore it. Decide when to stop before starting. Escalate unresolved tradeoffs to the owner.',663);
  const workflow = sheet('workflow-v0','Workflow v0','#8ed4c1',[
    shape('goal',0,0,'Define done','Existing','document'),
    shape('build',312,0,'Build'),
    shape('check',624,0,'Passes?','Question','decision'),
    shape('show',936,0,'Show the result','Later','terminal'),
    note('trial',0,274,'First task\n\nTry a new idea on a copy of this sheet. Keep the original intact.','Blue',undefined,374,190),
    note('test',400,274,'One check\n\nDuplicate this tab. Edit the yellow note on the copy. Reopen both sheets. Only the copy should change.','Mint',undefined,374,190),
    note('idea',800,274,'One idea for v1\n\nWhat went wrong? What single change would help?','Yellow',undefined,374,190)
  ],[
    route('goal','build'),route('build','check'),
    ['check','show','Yes',{from:'right',to:'left',fontSize:19,labelWidth:56}],
    route('check','build',[[743,208],[431,208]],'No · Fix and retry',[0,0],'bottom','bottom')
  ]);
  const plan = sheet('plan','Plan a task','#c9adfa',[
    shape('brief',0,0,'Original request','Existing','document'),
    shape('design',330,0,'Choose a workflow','Proposed','process','choose'),
    shape('build',660,0,'Assign the work','Proposed','process','verbatim'),
    shape('check',990,0,'Check the result','Question','process','verify'),
    ...[
      ['Goal','Paste the exact request here. What should change for the user?','Blue'],
      ['Shared contract','Agree on inputs, outputs and one example before anyone starts.','Mint'],
      ['Ownership','Who owns each part? What can proceed independently?','Lilac'],
      ['Evidence','What did we run? What did we observe? What still needs a decision?','Yellow']
    ].map(([title,body,color],i)=>note('plan-'+i,330*i-28,190,title+'\n\n'+body,color,undefined,294,232))
  ],[route('brief','design'),route('design','build'),route('build','check')]);
  const additions = [plan,verify,lanes,council,reviewers,verbatim,team];
  const drill = {verify:'verify',split:'lanes',council:'council',review:'reviewers'};
  for (const n of choose.graph.nodes) if (drill[n.id]) n.sheetId=drill[n.id];
  window.startFlowBoard({
    id:'orchestra', title:'ORCHESTRA',version:2,activeId:'choose',
    additions:additions.map(s=>s.id),
    lessonAdditions:[workflow.id],
    sheets:[choose,workflow,plan,notes,verify,lanes,best,council,reviewers,verbatim,team,sheet('scratchpad','Scratchpad','#c9adfa')]
  });
})();

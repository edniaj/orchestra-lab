/* IDs also identify saved notes and board sheets. Keep them stable when renaming a chapter. */
(() => {
  const patterns = {
    id: 'patterns', title: '7 agent orchestration patterns', author: 'CS Dojo · YK', video: 'IA6tr2Vq-3s',
    refs: [['Companion article','https://agenticcoding.substack.com/p/5-agent-orchestration-patterns-backed']],
    intro: 'A second agent can check an answer, do a different job or compete for the same job. The difference is what each worker receives and how you combine their results.',
    sections: [
      {
        id: 'verify', time: '1:44', title: 'Builder + verifier', sheet: 'verify',
        takeaway: 'Give the verifier the original request and the result so it can check the work independently.',
        summary: 'One agent does the work. A second checks the result against the original request with fresh context.',
        teach: 'Imagine a CSV export that loses its last row. Give the verifier the original file, the requirement and the exported result. Let it compare row IDs before it reads the builder’s explanation. Otherwise both agents might accept the same mistaken assumption about a trailing blank line.',
        why: 'A second opinion helps when it can uncover a different mistake. Ask for the smallest failing input and the expected output so the builder can reproduce the disagreement.'
      },
      {
        id: 'lanes', time: '2:32', title: 'Parallel lanes', sheet: 'lanes',
        takeaway: 'Agree on the interface, then split work across agents that can finish their parts independently.',
        summary: 'Split a task into independently useful pieces. Each worker owns a different output.',
        teach: 'Suppose one worker builds a search endpoint while another builds the results list. They can start together once they agree on an example response, including what an empty result looks like. If the two sides keep renegotiating that response, one is still waiting for the other.',
        why: 'Parallel work saves time only when the time saved exceeds the cost of splitting and reassembling the work. Run the pieces together before calling the job complete.',
        more: [['0:56','Coordination tax']]
      },
      {
        id: 'best-of-n', time: '3:45', title: 'Best of N', sheet: 'best-of-n',
        takeaway: 'Have agents try the same task separately. Use the same automated tests to pick the winner.',
        summary: 'Give several workers the same task, then compare their independent attempts against the same test.',
        teach: 'For a chess engine, try each candidate against the same opponents, with the same time limit and balanced colors. A longer explanation earns no points. Score only legal play and game results. Keep some positions out of the practice set so a candidate cannot win by memorizing the examples.',
        why: 'More attempts increase the chance that a good answer exists. The judge still has to recognize it. A weak test can reward the candidate that exploits its blind spots most effectively.',
        more: [['4:10','Chess engine example']]
      },
      {
        id: 'council', time: '5:06', title: 'Council of models', sheet: 'council',
        takeaway: 'Collect independent proposals before the models compare them, so the first idea has less influence.',
        summary: 'Different models propose answers independently. Hide the authors before comparing the proposals.',
        teach: 'Consider two designs for an offline editor. One saves complete copies. The other records each change. Ask each model to defend a design before reading its peers. Compare how each proposal handles crashes, conflicting edits and recovery. Keep the strongest objection next to the preferred design.',
        why: 'Independent drafts reduce anchoring on the first idea. An anonymous vote can reveal preferences, but shared assumptions can still produce a unanimous mistake. Test any disputed factual claim.'
      },
      {
        id: 'reviewers', time: '6:57', title: 'Specialist reviewers', sheet: 'reviewers',
        takeaway: 'Give each reviewer a different failure to hunt for in the same patch.',
        summary: 'Give multiple reviewers the same change and a different question each.',
        teach: 'A checkout form has a valid payment method and a working submit button. One reviewer tries keyboard navigation. Another tries submitting twice. A third checks what happens when the payment service responds late. Each returns a concrete observation, the steps that produced it and the consequence.',
        why: 'Narrow assignments direct attention toward easy-to-miss failures. Merge duplicate findings before asking for fixes. A tiny change may only need one reviewer.'
      },
      {
        id: 'verbatim', time: '10:15', title: 'Pass instructions verbatim', sheet: 'verbatim', sourceDiagram: true,
        takeaway: 'Keep the original request intact. Add each worker’s assignment separately so constraints survive.',
        slide: {src:'pass-instructions-verbatim.png', width:775, height:340, title:'Pass instructions verbatim',
          alt:'The main agent passes the original instructions to each of three workers.'},
        summary: 'Forward the original wording directly to each worker. Put the worker’s assignment in a separate paragraph.',
        teach: '“Export all rows, including rows with no email” can become “export contacts” after one handoff. The second version quietly loses the edge case. Give the worker the exact requirement and then specify which file it owns. Keep later corrections with the brief and identify what they replace.',
        why: 'Fewer paraphrases mean fewer chances to lose a constraint. A worker can still have a narrow task without receiving every unrelated discussion that preceded it.',
        more: [['9:20','The middle manager problem']]
      },
      {
        id: 'team', time: '11:03', title: 'Super team loop', sheet: 'team',
        takeaway: 'Combine design, implementation and review. Each retry should address a specific finding.',
        summary: 'Combine design proposals, implementation, verification and specialist review. YK presents the combined sequence as a suggestion.',
        teach: 'Start with a design choice worth debating. Once the team picks a direction, build one version and check it independently. Reviewers return concrete failures to the builder. Agree in advance on which failures block delivery and how many retries are worth spending.',
        why: 'Every round needs new information. When two rounds reproduce the same failure, revisit the assumption or ask for a decision. Repeating a vote is unlikely to resolve a missing requirement.',
        more: [['11:35','What the presenter qualifies']]
      },
      {
        id: 'choose', title: 'Choosing the right pattern', time: '8:42', sheet: 'choose', sourceDiagram: true, recap: true,
        takeaway: 'Choose the extra help you need, from independent verification to competing solutions.',
        slide: {src:'orchestration-patterns.png', width:823, height:394, title:'Choosing the right pattern',
          alt:'A decision tree routes tasks to a single thread, builder and verifier, parallel lanes, best of N or a council of models. Large changes get a team of reviewers.'},
        summary: 'Identify the uncertainty before choosing a team. A single agent is a reasonable starting point for a straightforward change.',
        teach: 'Ask what a second worker would actually contribute. If work can be divided, split it. If a solution is hard to find but cheap to check, compare attempts. If the difficulty is judging trade-offs, compare arguments. For a large change, add targeted review where a mistake would be costly.',
        why: 'The key distinction is between finding an answer and recognizing a good one. The same task may need a council during design and a single verifier once the contract is clear.'
      }
    ]
  };

  const base='https://github.com/cursor/plugins/blob/main/';
  const skills=base+'pstack/skills/';
  const contextSkills='https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/';
  const pstack={
    id:'pstack',title:'Poteto Mode and pstack',author:'Source notes · Cursor plugins',url:base+'pstack/README.md',
    refs:[['Feature playbook',skills+'poteto-mode/playbooks/feature.md'],['TDD',skills+'tdd/SKILL.md'],['Decision log script',skills+'show-me-your-work/scripts/log.sh']],
    intro:'Read the instructions alongside the code they invoke. A playbook tells the agent how to choose the next step. A script makes a particular operation repeatable.',
    sections:[
      {id:'router',title:'Let the lead agent select the playbook',url:skills+'poteto-mode/SKILL.md',
       summary:'The lead agent matches a request to a playbook, then calls tools or delegates as it works through the steps.',
       teach:'Imagine a bug report with a screenshot but no reproduction steps. The playbook directs the agent to reproduce the problem. The agent decides which input to try. An executable test can then repeat that input and compare the result. This distinction matters because the written instruction alone cannot guarantee the test actually ran.',
       flow:['Read the request','Choose a playbook','Run a check','Inspect evidence']},
      {id:'restate',title:'In your own words',url:skills+'in-your-own-words/SKILL.md',addToBoard:true,
       summary:'Lauren Tan’s /in-your-own-words asks the agent to explain what it thinks you want and what problem you’re trying to solve.',
       teach:'In our example, you ask for an expectations tracker. The agent replies, “I think you want to see which forecasts were available when you bought a stock, because later revisions can distort how you judge that decision.”',
       why:'Now you can say, “Actually, I want to compare how accurate the analysts were.” That changes what the agent should investigate. The skill itself only asks for a restatement. We added the chance to correct it before research.',
       credit:'Our example · Clarifying the goal',
       flow:['Track expectations','Explain the goal','Check the interpretation']},
      {id:'frame',title:'Frame the work before a long run',url:skills+'figure-it-out/SKILL.md#phase-a-frame',addToBoard:true,
       summary:'When no existing playbook fits a big task, Phase A of /figure-it-out uses an initial investigation to define success, estimate the work and decide how much checking it needs.',
       teach:'Tan’s Frame assumes the agent has already gathered evidence. Our workflow separates that work. During Problem Framing we use the conversation alone. “Do the reports include publication dates?” stays an open question until Research. Here is how we place the five checks in our tracker example.',
       checkHeaders:['Frame','When we ask','Our tracker example'],
       checks:[
         ['1. Definition of done','Problem Framing · What should the user see?','Suppose a forecast rose from $90M on Monday to $100M on Friday. Wednesday’s view should show $90M.'],
         ['2. Scope and effort','Research · How much work is involved?','Count the available reports and examine a sample to estimate the work.'],
         ['3. Blockers','Research · What could prevent the outcome?','Suppose three of 20 reports lack publication dates. Check for another source of dates before concluding that we can’t place them in time.'],
         ['4. Rigor based on risk','Research · What could go wrong and what evidence will we need?','If a new import replaces earlier forecasts, flag the risk and recommend checking that the earlier versions survive.'],
         ['5. Human checkpoint','After research · What should you review before a long run?','If three dates remain unknown, decide whether to proceed with the 17 dated reports or find the missing dates first.']
       ],
       why:'“Prove It Works” means checking the actual result. “Never Block on the Human” lets the agent proceed with reversible work. Before a multi-hour run, Tan calls for one checkpoint to show the scope and trade-offs.',
       links:[['Mermaid board','mermaid.html'],['Prove It Works',skills+'principle-prove-it-works/SKILL.md'],['Never Block on the Human',skills+'principle-never-block-on-the-human/SKILL.md']],
       credit:'Our example · Applying Phase A',
       flow:['Inspect reports','Define the check','Size the work','Review the risks']},
      {id:'guard',title:'Guard the Context Window',url:contextSkills+'principle-guard-the-context-window/SKILL.md?plain=1#L1-L12',
       summary:'Lauren Tan keeps large reads out of the lead’s chat. A helper can read a long transcript and return just the decisions, evidence and unfinished work. The lead can then check the important claims.',
       teach:'Context pollution means stale, conflicting or irrelevant material competes with what the agent needs now. Suppose an old report says Friday’s forecast passed. You corrected the task to Wednesday. A useful handoff says “The importer saved both reports. Wednesday’s query still needs checking.” The lead can open the evidence without rereading the old investigation.',
       checkHeaders:['When','What pstack does','What the lead gets'],
       checks:[
         ['Large read','Send the bulk of the reading to a helper. Keep each phase small.','A finding and a route to the evidence.'],
         ['Parallel work','Swarm checks the revision and method requested in each brief. Retry a missing result once, then record the gap.','One report with evidence and unresolved questions.'],
         ['Correction','Show Me Your Work records a new decision that supersedes the wrong one.','A trail showing which conclusion still applies.'],
         ['Explicit pause','Save the goal, progress, checks, open issues and next action outside the chat.','A checkpoint another session can use.'],
         ['Resume','Session Pickup follows one prior run. Recall can divide a larger search across helpers and check the results against current records.','A short account of where to continue.']
       ],
       why:'This limits new material entering the chat. A summary by itself leaves the existing history in place. Compaction happens when the system running the conversation replaces that history with a smaller input for the next turn.',
       links:[['Lauren Tan at 20:32 · Summarization','https://www.youtube.com/watch?v=MN9dGgmLyso&t=1232s'],['Delegate large reads',contextSkills+'poteto-mode/SKILL.md?plain=1#L65-L68'],['Pause safely',contextSkills+'poteto-mode/playbooks/pause-safely.md?plain=1#L3-L10'],['Session pickup',contextSkills+'poteto-mode/playbooks/session-pickup.md?plain=1#L3-L9'],['Recall',contextSkills+'recall/SKILL.md?plain=1#L17-L22'],['Swarm',contextSkills+'swarm/SKILL.md?plain=1#L31-L41'],['Show Me Your Work',contextSkills+'show-me-your-work/SKILL.md?plain=1#L40-L63'],['Our Codex trials','notes.html#context/compaction-trials'],['How Codex compacts a conversation','https://openai.com/index/unrolling-the-codex-agent-loop/'],['Ryan · Proposed compaction tool','https://hyperbo.la/w/agent-platform/#composition-makes-new-behavior-possible'],['Dex · Intentional compaction','notes.html#context/compact']],
       credit:'Our example · Resuming a forecast investigation',
       flow:['Long transcript','Helper reads it','Short timeline','Lead checks evidence']},
      {id:'architecture',title:'Decide the interface before splitting work',url:skills+'architect/SKILL.md',
       summary:'Architect asks for two possible designs. Compare who owns the state and how much each caller has to learn.',
       teach:'For a shared shopping cart, two workers could each calculate discounts or they could ask a single pricing module. A shared calculation makes it harder for the receipt and checkout to disagree. Write down one example input and its exact total before dividing up the work. The example resolves ambiguities that a numeric type alone cannot express.',
       flow:{start:'One pricing rule',branches:['Checkout','Receipt'],end:'Compare totals'}},
      {id:'evidence',title:'Reproduce the failure before testing the fix',url:skills+'tdd/SKILL.md',
       summary:'For a small reproducible bug, check that a regression test fails for the right reason before changing the implementation.',
       teach:'A broken import can turn the test red without exercising the bug. Fix the test setup first. If the assertion already passed before the fix, it cannot demonstrate the change repaired the defect. Compare both actual runs and keep the result, including any gap in the evidence. If a focused test is impractical, describe the closest direct check you could run.',
       flow:['Run the test','Check the failure','Apply the fix','Rerun unchanged']},
      {id:'readability',title:'Unslop and deslop',url:skills+'unslop/SKILL.md',
       summary:'Unslop edits prose. Deslop reviews a code diff against the style and conventions of the surrounding files.',
       teach:'Try rewriting “The migration was successful” as “The script copied 99 of 100 records. One failed validation.” The second statement is more useful because the caveat survives. For a code change, compare an extra guard with the caller’s guarantees before removing it. A shorter diff is only useful if it preserves behavior.',
       links:[['Deslop · cursor-team-kit',base+'cursor-team-kit/skills/deslop/SKILL.md'],['Reddit recommendation','https://www.reddit.com/r/ClaudeCode/comments/1wdmdhp/cursors_pstack_skills_now_work_in_claude_code/']],
       flow:{start:'Review a change',branches:['Prose · keep meaning','Code · keep behavior'],end:'Compare versions'}},
      {id:'benchmark',title:'Check benchmark claims against individual runs',url:'https://relai.ai/blog/1-2m-github-stars-6-skills-most-made-claude-code-codex-and-antigravity-worse',
       summary:'RELAI tested 15 unattended bug fixes, three runs each. Codex produced 20 merge-ready runs without skills and 22 with pstack. Cost per run rose 138%.',
       teach:'The same bug appears three times in each result. That gives us repeated observations of 15 tasks. The two-run difference was inconclusive, and the test tells us little about interactive architecture work. A different configuration using Sonnet and Matt Pocock’s TDD skill reported an initial test failure five times when the recorded runs contradicted it. Compare reports with the underlying evidence.',
       flow:{start:'Same 15 issues',branches:['Baseline · 20 of 45','pstack · 22 of 45'],end:'Inconclusive gap'}}
    ]
  };

  window.lessons = [patterns, ...window.talkLessons, ...window.designLessons, window.vibeLesson,
    ...window.articleLessons, pstack];
})();

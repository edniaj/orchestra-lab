// The timestamps point into the talks. The examples and diagram layouts are teaching aids.
window.designLessons = [
  {
    id: 'modules',
    title: 'A Philosophy of Software Design',
    author: 'John Ousterhout',
    video: 'bmSAYlu0NcY',
    refs: [['Transcript', 'https://www.usetranscribe.io/yt/bmSAYlu0NcY/software-design']],
    intro: 'How much of a feature could you change without telling the people who use it? That question gives you a practical way to judge a module boundary.',
    sections: [
      {
        id: 'depth', time: '13:14', title: 'Hide complex decisions behind a small interface',
        summary: 'A deep module does substantial work behind a small interface.',
        teach: 'Imagine a thumbnail generator. One version asks callers to choose a decoder, plan a crop, handle rotation and select an encoder. Another accepts a photo and a target size. Both may use identical machinery. The second saves every caller from learning the pipeline. That saving is the depth you care about. Count the decisions the caller still has to make, including any hidden ordering rules.',
        flow: ['Photo and size', 'Make thumbnail', 'Finished image']
      },
      {
        id: 'wrapper', time: '15:13', title: 'Give each wrapper a decision to own',
        summary: 'A new function adds a name, a contract and a place the reader may need to inspect.',
        teach: 'Suppose savePhoto takes exactly the same arguments as writeFile and forwards them unchanged. You still need to understand writeFile, and now you have to check whether savePhoto does anything else. A wrapper earns its place when it owns a real decision. If it picks the destination and prevents partial writes, callers gain a useful guarantee even if the function is only a few lines long.',
        flow: ['Caller picks options', 'savePhoto forwards', 'writeFile']
      },
      {
        id: 'files', time: '20:18', title: 'Keep the interface stable as storage changes',
        summary: 'The operating system can change how it stores and retrieves bytes while applications keep using familiar operations.',
        teach: 'Ask to read some bytes from a file. They might already be in memory, or the operating system might need to fetch blocks from a device. The caller handles the bytes returned, the end of the file or an error. The caching strategy can change behind that boundary. A good test of the abstraction is whether the same caller still works on a different storage device.',
        flow: {start: 'Read bytes', branches: ['Cached in memory', 'Fetch from device'], end: 'Return bytes'}
      },
      {
        id: 'absence', time: '23:11', title: 'Design away a common exception',
        summary: 'Define the operation by the state the caller needs afterward.',
        teach: 'A cleanup routine removes temporary variables after a calculation stops early. Some variables may never have been created. If the contract is “make sure this variable is absent,” both cases can succeed. A missing variable only matters when the caller needed evidence that it existed. Notice how changing one sentence in the contract removes a whole family of error handlers while preserving genuine failures.',
        flow: {start: 'Remove variable', branches: ['Present → delete', 'Absent → do nothing'], end: 'Variable absent'}
      }
    ]
  },
  {
    id: 'log',
    title: 'Turning the Database Inside Out',
    author: 'Martin Kleppmann',
    video: 'fU9hR3kiOK0',
    refs: [
      ['Talk slides', 'https://speakerdeck.com/ept/turning-the-database-inside-out-with-apache-samza'],
      ['Transcript', 'https://lilys.ai/en/notes/670355']
    ],
    intro: 'Follow a single change through a system. The interesting design choice is where to record the change so several readers can make different uses of it.',
    sections: [
      {
        id: 'derived', time: '17:43', title: 'Spot the derived data',
        summary: 'An index, a replica and a cached result all depend on information held elsewhere.',
        teach: 'A library stores one record per book. An author index points to those records. A separate table counts the books on each shelf. Rename an author and the index needs updating, while the shelf count can stay put. Calling both structures derived data prompts two useful questions. Which facts determine this answer? Could we reconstruct it if the table disappeared?',
        flow: {start: 'Book records', branches: ['Index by author', 'Count by shelf'], end: 'Answer queries'}
      },
      {
        id: 'append', time: '20:43', title: 'Make the change log available',
        summary: 'Let readers consume a sequence of changes that the database would usually keep internal.',
        teach: 'Consider a seat reservation that gets cancelled and rebooked. A table containing only the latest status says “reserved.” An ordered record of the three actions also tells you how it got there. Appending the cancellation preserves the earlier reservation. A reader can resume at a known position, provided the log still retains the entries that reader needs.',
        flow: ['Seat booked', 'Booking cancelled', 'Seat booked again']
      },
      {
        id: 'views', time: '22:15', title: 'Build a view for each question',
        summary: 'A materialized view stores a computed answer so readers can look it up quickly.',
        teach: 'Scanning the whole reservation history whenever someone opens the seating chart would be expensive. One consumer can maintain the current seat map while another counts daily cancellations. Both read the same changes at their own pace. If the counting code had a bug, you could fix it and replay retained events into a fresh table. Until it catches up, the two views may describe different moments.',
        flow: {start: 'Booking events', branches: ['Live seat map', 'Cancellations by day'], end: 'Fast lookups'}
      }
    ]
  },
  {
    id: 'context',
    title: 'No Vibes Allowed',
    author: 'Dex Horthy',
    video: 'rmvDxxNubIg',
    refs: [['Transcript', 'https://github.com/getElementsByName/paper-review-agentic-software-engineering/blob/main/source_data/youtube-No-Vibes-Allowed.md'],
      ['Dex’s article','https://www.humanlayer.dev/blog/advanced-context-engineering'],
      ['Prompt library','https://github.com/humanlayer/humanlayer/tree/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands']],
    intro: 'In a large codebase, one wrong assumption can steer an entire feature off course. Dex Horthy shows how to give a coding agent the facts it needs, review the decisions that follow and keep the team clear on what will change.',
    shortcuts: [['effort','Choose a workflow'],['compact','Hand off a session'],['plan','HumanLayer prompts'],['fresh','Context guides'],['alignment','Human review']],
    sections: [
      {
        id: 'compact', time: '4:02', title: 'Intentional compaction',
        takeaway: 'Hand off the verified facts, the open failure and the next check to a fresh session.',
        slide: {src:'slides/intentional-compaction.png', width:1578, height:697, title:'Intentional compaction',
          alt:'Dex Horthy shows a long session condensed into progress.md. A fresh session reads the file and continues the work with its own instructions and tools.'},
        summary: 'When an agent keeps trying the same failed fix, give a fresh session a short account of what you learned. Dex calls this intentional compaction. You can also do it at a natural handoff while work is going well.',
        teach: 'On the slide, the first session writes progress.md and the next one reads it. The new session still has its own instructions and tools. Imagine a bug where a calendar date appears one day early after import. Here is a handoff the next session can use.',
        checkHeaders: ['Keep','Example entry in progress.md','Why it matters'],
        checks: [
          ['Goal and approach','Keep the date on row 42 unchanged. Trace it from import to display.','The next agent knows which behavior matters.'],
          ['Verified progress','The file and database both say 10 May. The screen says 9 May.','The agent can skip repeating the import investigation.'],
          ['Open failure','The date test still fails in Los Angeles. Time zone conversion is a hypothesis.','A guess stays separate from an observation.'],
          ['Next check','Run the same fixture in UTC and Los Angeles. Compare the value immediately before rendering.','The next step can confirm or rule out the hypothesis.']
        ],
        why: 'A short handoff can spread a mistake very efficiently. Before starting fresh, check the claims against the files and test results, link the evidence and keep unresolved questions visible. The useful test is whether another agent can take the next step without guessing or repeating the search.',
        links: [['Context isolation with subagents','notes.html#context/isolation'],
            ['Lauren Tan · Guard the Context Window','notes.html#pstack/guard'],
            ['Ryan Lopopolo · Proposed compaction tool','https://hyperbo.la/w/agent-platform/#composition-makes-new-behavior-possible'],
          ['Ryan Lopopolo · What survives compaction','https://github.com/lopopolo/harness-engineering/blob/trunk/docs/just-in-time-context/README.md#L264-L270'],
          ['OpenCode example · Select which messages to compress','https://github.com/Tarquinen/opencode-dynamic-context-pruning#compress']],
        more: [['1:09','Rework in existing codebases'],['2:52','The cycle of repeated corrections'],['3:24','Starting over'],['3:46','Intentional compaction'],['7:46','Handing off between phases']],
        credit: 'Adapted from your 4:02 slide · The review step checks the handoff',
        sourceDiagram: true,
          flow: {layout:'compaction',ratio:2.02},
          examples: [{
            id:'compaction-trials',title:'What survives a smaller context?',
            url:'https://developers.openai.com/codex/app-server/#trigger-thread-compaction',
            summary:'We tested manual and automatic compaction in Codex and a fresh conversation given a model-written progress.md. In a synthetic forecast task, all three kept the corrected date, the evidence for 83 and the fact that nobody had tested the screen.',
            checkHeaders:['Our test','What happened','What helped'],
            checks:[
              ['A new question','When we asked for a random receipt from an earlier log, all three said UNKNOWN in the first randomized trial.','The project map led to one indexed receipt. All three retrieved it.'],
              ['A changed rule','The saved conclusion was 83. The current rule made 91 eligible instead.','Reopening the rule corrected the answer.'],
              ['A missing rule','Only a rule for another edition remained.','All three left the affected fields unknown.']
            ],
            why:'A short handoff helps the next agent resume. To recover details it omitted, preserve a path to the source. We supplied the reminder as text in the trial. A project hook needs separate trust. The trials used synthetic data and cannot predict a long project’s success rate.',
            links:[['Dex · Intentional compaction','https://www.humanlayer.dev/blog/advanced-context-engineering'],['HumanLayer · Check prior findings','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/create-design-discussion/process.md?plain=1#L7-L15'],['Ryan · How to recover context','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L6671-L6697'],['Lauren · Guard the Context Window','notes.html#pstack/guard'],['Codex · SessionStart after compaction','https://developers.openai.com/codex/hooks/#sessionstart']],
            credit:'Our synthetic Codex trials · December 2026',
            flow:['Resume the task','Find the source','Check the revision','Update the answer']
          }]
      },
      {
        id: 'trajectory', time: '4:52', title: 'Context quality and trajectory',
        takeaway: 'Correct false assumptions first. Keep the evidence that points the next agent toward a better test.',
        slides: [
          {src:'slides/context-quality.png', width:1574, height:881, title:'Optimize Context Window For',
            alt:'Dex Horthy lists four qualities to consider when choosing context. They are correctness, completeness, size and trajectory.'},
          {src:'slides/context-problems.png', width:1436, height:890, title:'Context Problems Ranked',
            alt:'Horthy ranks incorrect information as the most serious problem, followed by missing information and then too much noise.'}
        ],
        summary: 'Trajectory is the direction the conversation nudges the agent to take next. Even a short handoff can send it back down a path you already ruled out.',
        teach: 'Dex jokes that a conversation can settle into a rhythm of mistakes and scolding. In our date example, three failed attempts to fix the parser can make a fourth parser edit seem like the obvious next move. The clue that breaks the pattern is the correct date in storage.',
        checkHeaders: ['Quality','Problem in the handoff','What to pass on'],
        checks: [
          ['Correctness','“The parser lost a day.”','The file and database both show 10 May. The cause is still open.'],
          ['Completeness','“The screen shows 9 May.”','Keep the failing row number, 42, and the Los Angeles time zone.'],
          ['Size','Pages of unrelated import logs.','Keep the failing row and a link to the full log.'],
          ['Trajectory','“Try another parser fix.”','Trace the stored date to the screen. Compare the value just before rendering in UTC and Los Angeles.']
        ],
        why: 'Dex ranks wrong information as the biggest risk, then missing facts, then noise. A false diagnosis points the next agent at the wrong code. Correct that claim first, restore the clues needed to reproduce the bug, then trim the rest.',
        more: [['5:06','Four qualities of context'],['5:39','Context problems in order of severity']],
        credit: 'Teaching example · Retry the parser or trace the date from storage to the screen',
        flow: {layout:'trajectory',ratio:2.65}
      },
      {
        id: 'budget', time: '6:13', title: 'Leave room in the context window',
        slide: {src:'slides/context-budget.png', width:1595, height:916, title:'The smart zone and the dumb zone',
          alt:'Dex’s Claude Code example labels a roughly 168k context window, a 40% guideline and reservations of 23k for auto-compaction and 32k for output.'},
        takeaway: 'Treat 40% as Dex’s cue to check for clutter. The useful limit depends on the task and model.',
        summary: 'The context window holds what the model can use in its next step. Instructions, tool descriptions, prior messages and test output all compete for that space. A task can get harder before the window is full.',
        teach: 'Read the slide from the top down. The blue blocks already occupy space before the green user request arrives. The red blocks mark space reserved for automatic compaction and output. The 168k, 23k and 32k labels describe Dex’s Claude Code example. They do not tell you how full your own chat is.',
        why: 'Dex calls the two regions the “smart zone” and “dumb zone.” His 40% line is a rough warning that varies by model and task. Before a hard decision, check whether the agent has the right facts. In the date example, keep row 42, the time zone and the two observed dates. Leave the full log available by reference.',
        more: [['6:01','The example window'],['6:14','Tool descriptions occupy space'],['6:25','Why the guideline varies']],
        credit: 'Teaching diagram · A decision to keep working or condense the history',
        flow: {layout:'budget',ratio:2.65}
      },
      {
        id: 'isolation', time: '7:24', title: 'Context isolation with subagents',
        slide: {src:'slides/context-subagents.png',width:1584,height:742,title:'Managing context with subagents',
          alt:'The main agent delegates a file search. A subagent reads and searches in its own context window and returns a file location. The main agent opens that file to continue.'},
        takeaway: 'Delegate the search. Bring back the location and evidence the main agent needs to make a decision.',
        summary: 'Follow the arrows from left to right and back. The main agent asks one question. A subagent searches in a separate conversation and returns a short finding the main agent can check.',
        teach: 'On Dex’s slide, the purple search and read operations stay on the right. Only the answer comes back to the left. Here is a real example from the Board. Suppose we want to check whether someone can paste an image on a protected sheet.',
        checkHeaders: ['Who','What happens','What the main agent sees'],
        checks: [
          ['Main agent','Asks where image protection is enforced. Requests the function, callers and supporting lines.','One specific assignment.'],
          ['Subagent','Traces the Image button, drag and drop, and clipboard paste in board/editor.js.','All three paths reach addImages(), defined at line 1573. The calls are at lines 1606, 1617 and 1972.'],
          ['Main agent','Opens addImages() and checks lines 1574 and 1581.','The function checks the lock before reading the file and again before adding it.']
        ],
        why: 'The second check matters because the user could protect the sheet while the image loads. The main agent can now test that case. It avoided carrying the whole search history, although the subagent still spent tokens doing the search.',
        links: [
          ['How parallel research works','notes.html#context/parallel-research'],
          ['Compare Ryan Lopopolo · Keep one primary trajectory','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L141-L181'],
          ['Ryan’s exception · Parallel research','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L4517-L4532'],
          ['Research · Choosing optional guidance','notes.html#harness/routing']
        ],
        more: [['6:35','Why split the context'],['7:41','Frequent compaction']],
        credit: 'Adapted from Dex’s slide · Worked example from our Board',
        sourceDiagram: true,
        flow: {layout:'context-worker',ratio:2.38},
        examples: [
          {
            id: 'parallel-research', title: 'Parallel researchers · One lead combines the evidence',
            url: 'https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/create-research/process.md?plain=1#L7-L34',
            summary: 'HumanLayer’s newer RPI skill takes a direct question or a list of questions. The lead groups questions that use the same evidence, then gives independent areas to separate researchers. If nobody knows where to start, locate the files first. Each researcher gets a specific read-only task and returns findings with file and line references.',
            checkHeaders: ['HumanLayer role','What to ask','Evidence to return'],
            checks: [
              ['Locator','Where do we save forecasts and where do we query historical values?','Relevant files and their purpose.'],
              ['Analyzer','Does Friday replace Monday? A second researcher can independently trace which version Wednesday selects.','The code path and lines behind each finding. Flag any behavior that still needs a running check.'],
              ['Pattern finder','How does a related feature handle dated revisions?','Examples and tests. A similar feature is a clue, not proof about this one.']
            ],
            why: 'In Codex, the lead can give a general subagent the role instructions and its specific assignment. HumanLayer suggests two to six researchers depending on scope. We keep one lead and split only independent work. Use the same reports and revision. Check each answer against the code, resolve conflicts and distinguish tests read from tests actually run.',
            links: [['Research process · RPI','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/create-research/process.md?plain=1#L7-L34'],['Assign a role','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/SKILL.md?plain=1#L65-L81'],['Codex delegation test','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/scripts/test-rpi-workflows.ts#L600-L609'],['Locator','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/subagents/codebase-locator.md?plain=1#L1-L18'],['Analyzer','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/subagents/codebase-analyzer.md?plain=1#L1-L19'],['Pattern finder','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/subagents/codebase-pattern-finder.md?plain=1#L1-L19'],['Tests and open questions','https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/create-research/process.md?plain=1#L52-L60'],['Earlier command · 2025','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/research_codebase.md?plain=1#L30-L83'],['Ryan · Parallel discovery','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L141-L181']],
            credit: 'Our tracker example using HumanLayer’s research roles',
            addToBoard: true,
            flow: {start:'Same reports and revision',branches:['Trace saved revisions','Trace Wednesday’s query'],end:'Lead checks both findings'}
          }
        ]
      },
      {
        id: 'plan', time: '7:46', title: 'Research → Plan → Implement',
        slides: [
          {src:'slides/research-plan-implement.png',width:1546,height:914,title:'Three phases · Research, plan, implement',
            alt:'Dex Horthy introduces research, planning and implementation as three phases of a workflow built around context management.'},
          {src:'slides/implementation-plan.png',width:1593,height:909,title:'8:11 · The planning prompt and its template',
            alt:'Excerpts from HumanLayer’s create_plan.md. On the left, read the ticket and investigate the code. On the right, present options and write the desired outcome, scope and changes for each phase.'}
        ],
        takeaway: 'Pass verified facts into planning, then give the builder the decisions and tests it needs.',
        summary: 'Research → Plan → Implement is one way to practice frequent intentional compaction. At each handoff, choose what the next phase needs and keep the longer investigation available for reference.',
        teach: 'At 8:11 Dex shows create_plan.md, the reusable prompt. Its instructions help the agent investigate the ticket and produce plan.md for this particular task. The plan names the outcome, what stays out of scope and how to check each change. Follow the date on row 42 through the three phases.',
        checkHeaders: ['Phase','Work in this phase','Carry forward'],
        checks: [
          ['Research','Trace row 42 through import, storage and display. Find the first point where it changes.','The stored value is 10 May. The display formatter shows 9 May in Los Angeles. Include the file and failing test.'],
          ['Plan','Decide which behavior to preserve. Check that the proposed change leaves real timestamps alone.','Change only the calendar-date formatter. Test 10 May in UTC and Los Angeles. Keep a separate test for timestamps.'],
          ['Implement','Make the change and run the agreed tests. If a new fact breaks the plan, revisit the decision.','Return the patch, the actual results and anything still unverified.']
        ],
        why: 'In Dex’s BAML example, a test could pass while silently ignoring @assert. The first plan put a check in the parser. After research, the second plan used the existing test validator and its test suite. It also spelled out a manual check. Try @assert on a test field and verify that the error points to it. Then try the valid @@assert at the block level and verify that it still works.',
        revisit: {
          title: 'Revisit when building skills and workflows · HumanLayer',
          groups: [
            {
              text: 'Start with the planning prompt from 8:11. The skill holds the reusable procedure. Each task gets its own plan with the files to change, the boundaries of the work and the checks to run.',
              links: [
                ['Research the code','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/research_codebase.md'],
                ['Create the plan · 8:11','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/create_plan.md?plain=1#L38'],
                ['Implement the plan','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/implement_plan.md'],
                ['Validate the result','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/validate_plan.md']
              ]
            },
            {
              text: 'Compare the two BAML plans for the same bug. Look for the file each plan changes and the test that would catch the mistake.',
              links: [
                ['Plan without research','https://github.com/ai-that-works/ai-that-works/blob/main/2025-08-05-advanced-context-engineering-for-coding-agents/thoughts/shared/plans/fix-assert-syntax-validation-no-research.md'],
                ['BAML research','https://github.com/ai-that-works/ai-that-works/blob/main/2025-08-05-advanced-context-engineering-for-coding-agents/thoughts/shared/research/2025-08-05_05-15-59_baml_test_assertions.md'],
                ['Plan with research','https://github.com/ai-that-works/ai-that-works/blob/main/2025-08-05-advanced-context-engineering-for-coding-agents/thoughts/shared/plans/baml-test-assertion-validation-with-research.md']
              ]
            },
            {
              text: 'Decide what a subagent should return and which checks need a person. The optional Thoughts CLI organizes and syncs the Markdown documents.',
              links: [
                ['Subagent roles','https://github.com/humanlayer/humanlayer/tree/02f3bb203604061e80bd32858583ba6c7191d606/.claude/agents'],
                ['Checks for each phase','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/create_plan.md?plain=1#L225-L240'],
                ['Thoughts CLI','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/hlyr/README.md#thoughts']
              ]
            }
          ]
        },
        more: [['7:41','Frequent intentional compaction'],['7:48','The three phases'],['8:11','Planning prompt'],['8:49','Two plans for the same BAML bug'],['9:40','The Parquet failure'],['16:46','Review the plan'],['18:39','Why the steps can change']],
        credit: 'Teaching diagram · What to hand over at each phase',
        flow: {layout:'research-plan-implement',ratio:2.38}
      },
      {
        id: 'judgment', time: '10:13', title: 'Own the design decisions',
        takeaway: 'Before approving a plan, name the assumption it depends on and the evidence that would change your mind.',
        slides: [
          {src:'slides/keep-design-judgment.png',width:1578,height:908,title:'10:13 · Do not outsource the thinking',
            alt:'Dex Horthy quotes Jake Nations on how AI can amplify the thinking a person brings to a problem.'},
          {src:'slides/four-practices.png',width:1581,height:877,title:'11:50 · Four practices that work for Dex’s team',
            alt:'Dex describes research as compression and planning as leverage. He urges people to keep thinking for themselves and watch for dopamine flywheels.'}
        ],
        summary: 'Dex and Blake Smith tried to remove Hadoop dependencies from Parquet Java. Their research missed indirect dependencies. They scrapped the plan and went back to the whiteboard to work out how the pieces fit together.',
        teach: 'Dex then explains semantic diffusion. People say “spec-driven development” (SDD) and mean anything from a detailed prompt to a set of checks. At 11:50 he sets the label aside and shares four practices his team finds useful. Imagine a spec that says “Reader must read a sample file without Hadoop installed.”',
        checkHeaders: ['Practice','Why it helps','Example with Reader'],
        checks: [
          ['Research is compression','Keep the facts that matter for this decision.','Reader calls a helper that imports Hadoop. Moving Reader alone would bring Hadoop along.'],
          ['Planning is leverage','Catch a mistake before it spreads through the code.','Review how the helper will change before moving any classes.'],
          ['Keep thinking for yourself','Decide which tradeoffs you accept.','Should every reader work without Hadoop, or only the local file reader? The answer changes the design.'],
          ['Watch for dopamine flywheels','Generating documents can feel rewarding enough to keep doing it.','A fifth plan feels productive. A sample read returning the expected rows without Hadoop gives you evidence.']
        ],
        why: 'The spec describes the promise. The plan describes how to keep it. At 18:39 Dex says even the research, plan and implement sequence may change. The lasting skill is choosing what the agent needs to know and where human review can change the outcome.',
        more: [['9:40','Why the Parquet plan failed'],['10:13','Dex quotes Jake Nations'],['10:47','Semantic diffusion'],['11:03','What people mean by a spec'],['11:50','Four practices that work'],['14:40','Planning and intent'],['17:00','Review early decisions'],['18:39','Why the steps can change']],
        links: [['Jake Nations · Vibe Coding Our Way to Disaster','https://www.arthropod.software/p/vibe-coding-our-way-to-disaster'],
          ['Martin Fowler · Semantic Diffusion','https://martinfowler.com/bliki/SemanticDiffusion.html'],
          ['Dex’s account of the dependency problem','https://www.humanlayer.dev/blog/advanced-context-engineering']],
        credit: 'Teaching example · Reader and its helper are illustrative',
        flow: {layout:'indirect-dependency',ratio:2.66}
      },
      {
        id: 'fresh', time: '12:57', title: 'Progressive disclosure',
        slides: [
          {src:'slides/task-scope.png',width:1597,height:968,title:'12:21 · Where the work happens',
            alt:'An organization branches into teams, repositories, products, modules, directories and files. Blue marks the small area involved in one task.'},
          {src:'slides/repo-compression.png',width:1619,height:890,title:'12:27 · Repository guides compress knowledge in advance',
            alt:'Arrows lead from large groups of files and modules up to thin blue strips representing onboarding guides at the repository level.'},
          {src:'slides/context-guide-budget.png',width:1558,height:892,title:'One large guide can crowd out the task',
            alt:'Inside a tall context window the agent reads a large blue context.md document. The resulting stack of instructions, tools, request and guide approaches Dex’s 40 percent line.'},
          {src:'slides/progressive-disclosure.png',width:1578,height:704,title:'Progressive disclosure · Load the relevant guides as you go',
            alt:'Blue strips mark guides at the repository, product, module and directory levels. At the bottom, Dex points to the source files themselves for implementation details.'}
        ],
        takeaway: 'Start with a short map. Open the next guide only when it helps answer your question.',
        more: [['12:21','The area of work'],['12:27','Repository guides'],['12:36','The cost of a large guide'],['12:57','Progressive disclosure'],['13:06','The blue strips'],['13:19','Load the relevant guides'],['13:38','Guides go stale']],
        links: [['On-demand research','notes.html#context/on-demand'],['Ryan Lopopolo · AGENTS.md as a map','https://openai.com/index/harness-engineering/'],['Just-in-time context','notes.html#harness/timing']],
        summary: 'Progressive disclosure means showing a little information first and making the details easy to find later. One agent can do this alone.',
        teach: 'Imagine an agent trying to find where the tracker saves a forecast. The project has hundreds of folders. A short guide points to the right one. The next guide points to a specific file. The agent can skip all the instructions about billing.',
        checkHeaders: ['What the agent opens','What it learns in our example','Why open this now?'],
        checks: [
          ['AGENTS.md','“Forecasts live in estimates/.”','Find the right part of the project.'],
          ['The guide in estimates/','“The importer saves each report.”','Find the code that handles a revision.'],
          ['The importer','Look for what happens to the previous forecast.','Now the agent has a specific question for the code.']
        ],
        why: 'On Dex’s slide each blue strip is a guide someone prepared earlier. Dex likes the space this saves. His concern is maintenance. A detailed guide might still promise that the importer keeps every version after someone changed the code. Ryan Lopopolo’s team uses a short map and checks for stale documentation. The next chapter explains how Dex verifies the behavior when the question comes up.',
        credit: 'Our example · Follow the short guides to the importer',
        flow: ['Project map','Forecast guide','Open the importer'],
        addToBoard: true
      },
      {
        id: 'on-demand', time: '14:04', title: 'On-demand research',
        summary: 'Read the current code or run a small check to answer a question that matters now. Dex prefers this for details that change often.',
        teach: 'Suppose Monday’s forecast was $90M. On Friday the same analyst revised it to $100M. You want Wednesday’s view to show $90M. Can the system still find Monday’s number? Start with the importer you located in the previous chapter.',
        checkHeaders: ['Question','Where to look','What would that tell us?'],
        checks: [
          ['Does Friday replace Monday?','Trace the line that saves the revision.','An update to the same row suggests the older value may be lost.'],
          ['Is there another copy?','Check for a history table or archived reports.','The system may keep both versions somewhere else.'],
          ['Which version does Wednesday show?','Import the two samples into a disposable copy and request Wednesday.','Record what came back and which part of the system selected it.']
        ],
        why: 'A lead agent can trace this itself or ask a subagent to investigate. In the second case the subagent returns a short finding with the relevant lines, the result of the check and anything still unknown. That separate choice is called context isolation.',
        links: [['Progressive disclosure','notes.html#context/fresh'],['Context isolation with subagents','notes.html#context/isolation'],['HumanLayer research command','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/research_codebase.md']],
        more: [['13:38','The cost of maintaining guides'],['14:32','The research handoff']],
        credit: 'Our example · Can we recover the earlier forecast?',
        flow: ['One question','Trace the save','Check Wednesday','Report evidence'],
        addToBoard: true
      },
      {
        id: 'research', time: '14:32', title: 'Research compresses truth. Planning compresses intent.',
        takeaway: 'Combine observed behavior with the requested outcome to choose changes and tests.',
        slides: [
          {src:'slides/research-compression.png',width:1225,height:704,title:'14:32 · Subagents investigate the relevant code',
            alt:'A locator, two analyzers and a pattern finder trace paths through the codebase. The research command collects their findings in research.md.'},
          {src:'slides/research-snapshot.png',width:1567,height:749,title:'Research as a snapshot of the relevant code',
            alt:'The research document points to a few highlighted paths through the repository hierarchy. The slide shows a 300–1,000 line example and a separate 40 percent context marker.'},
          {src:'slides/objective-research.png',width:1556,height:710,title:'14:36 · Keep the research objective',
            alt:'Dex asks researchers to describe the current system, keep opinions out of the findings and leave proposed changes for planning.'},
          {src:'slides/plan-intent.png',width:1597,height:901,title:'14:48 · Planning as compression of intent',
            alt:'A research document and a product requirements document, ticket or bug report feed into /create_plan, which produces plan.md.'}
        ],
        summary: 'Dex calls planning “compression of intent.” The /create_plan command takes research.md and a product requirements document, ticket or bug report. It produces a plan that tells the builder what to change, what to preserve and how to check the result.',
        teach: 'Follow the purple paths. Subagents locate files, trace behavior and find similar code. They choose what to investigate and record the evidence in research.md. They leave design choices for planning. The planner can ask subagents to check a fact before settling on the steps.',
        checkHeaders: ['Stage','Purpose','Example from the Board'],
        checks: [
          ['Research task','Choose what to trace.','Find every way an image can enter a sheet and check when the lock is read.'],
          ['research.md','Report what exists.','Paste, drop and upload call addImages(). In board/editor.js, lines 1574 and 1581 check the lock before and after loading.'],
          ['Ticket','Specify the desired outcome.','Protect the existing behavior with a regression test. A sheet locked during a paste must stay unchanged.'],
          ['plan.md','Turn that goal into steps and checks.','Delay the image load, lock the sheet, finish loading and assert that no image appears. Repeat without locking and expect one image. Leave the existing paste code alone.']
        ],
        why: 'Both documents on Dex’s slide are 300–1,000 lines long. Those are examples. A plan can be longer than a ticket and still save work. The builder can see why the second check matters and how to test it without reconstructing the whole discussion. The 40% line on the research slide refers to context usage.',
        links: [['Research prompt · roles','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/research_codebase.md?plain=1#L40-L55'],
          ['Planning prompt · follow-up research','https://github.com/humanlayer/humanlayer/blob/02f3bb203604061e80bd32858583ba6c7191d606/.claude/commands/create_plan.md?plain=1#L91-L126']],
        more: [['14:04','Research on demand'],['14:32','The research document'],['14:36','Keep findings objective'],['14:40','Compression of intent'],['14:48','The two inputs to /create_plan']],
        credit: 'Adapted from Dex’s planning slide · Board example for illustration',
        sourceDiagram: true,
        flow: {layout:'research-handoff',ratio:2.76}
      },
      {
        id: 'alignment', time: '15:04', title: 'Build shared understanding through review',
        takeaway: 'Ask two people to predict the same edge case. Different answers expose a decision the team still needs to make.',
        slides: [
          {src:'slides/mental-alignment.png',width:1545,height:875,title:'15:07 · Blake Smith’s code review hierarchy',
            alt:'Mental alignment forms the base of Blake Smith’s pyramid, followed by correct solution, design discussion, finding bugs and style.'},
          {src:'slides/human-review.png',width:1521,height:897,title:'16:49 · Review the research, then the plan',
            alt:'Research, planning and implementation have separate context windows. Two red boxes mark human review of research.md before planning and plan.md before implementation.'}
        ],
        summary: 'Mental alignment means teammates share an understanding of how the system works, what is changing and why. Blake Smith puts it at the base of code review because the next person to change the system needs that knowledge too.',
        teach: 'Dex shows why a checklist can still leave a reviewer guessing. “Load environment variables” leaves the timing open. His code example shows the file loading only when requested, before prompt validation. Include just enough detail to predict the outcome. Try that test on the Board. If someone locks a sheet while a pasted image is loading, should the image appear?',
        checkHeaders: ['View','When the lock matters','Expected result'],
        checks: [
          ['Reviewer A','When the user starts the paste.','The image appears because the sheet was editable at the start.'],
          ['Reviewer B','When the image would be added.','The image stays off the sheet because it is now locked.'],
          ['Current Board','addImages() checks at both points.','The image stays off the sheet. The second check protects a sheet locked during loading.']
        ],
        why: 'The two red boxes at 16:49 catch different mistakes. Review research.md for accuracy. Did the agent find both lock checks? Then review plan.md for intent. Does the proposed test actually lock the sheet while the image loads? A test that starts with a locked sheet could pass even if someone removed the second check. Catching that gap now saves work, and the team still reviews the code afterward.',
        links: [['Blake Smith · Code Review Essentials for Software Teams','https://blakesmith.me/2015/02/09/code-review-essentials-for-software-teams.html']],
        more: [['15:04','Mental alignment'],['15:20','How Dex follows changes'],['16:06','A checklist leaves room for guesses'],['16:10','A snippet makes the order clear'],['16:23','Readability and reliability'],['16:49','The two human reviews'],['17:00','How early mistakes spread'],['19:13','When senior engineers inherit the rework']],
        credit: 'Teaching diagram · Two interpretations of one requirement',
        flow: {layout:'alignment',ratio:2.66}
      },
      {
        id: 'leverage', time: '17:00', title: 'Review shared assumptions early',
        takeaway: 'Ask how much work you would have to redo if one assumption were wrong. Review that assumption early.',
        slides: [
          {src:'slides/research-cascade.png',width:1560,height:888,title:'How an error spreads from research to code',
            alt:'A small yellow section of the research feeds a larger part of the plan and a still larger section of the resulting code.'},
          {src:'slides/hierarchy-of-leverage.png',width:1572,height:811,title:'Dex’s hierarchy of leverage',
            alt:'The diagram moves from a line of code to a plan, research, a specification and a shared command or CLAUDE.md. Wider bars illustrate how many later decisions can depend on an earlier one.'}
        ],
        summary: 'A wrong assumption can survive every handoff. A team can implement a plan perfectly and still solve the wrong problem. Dex’s line counts illustrate how an error can spread. They are not measured conversion rates.',
        teach: 'Suppose a shared instruction says to check sheet protection only when an action starts. Every agent that follows it could miss the same edge case. The sheet can become locked while an image is loading.',
        checkHeaders: ['Where to review','What could go wrong','What to check'],
        checks: [
          ['Shared instruction','Every new editing feature copies the same timing mistake.','Does the rule cover work that finishes later?'],
          ['Specification','People disagree about an upload already in progress.','Agree on what the user should see if the sheet locks mid-upload.'],
          ['Research','A reader misses the second lock check.','Trace the code on both sides of the wait.'],
          ['Plan','The proposed test starts with the sheet already locked.','Lock it during loading to exercise the second check.'],
          ['Code','The implementation adds the image too soon.','Run the test and review when the image is added.']
        ],
        why: 'The earlier review is useful because many decisions depend on it. A single line of shared code can also have broad consequences. Follow the dependencies when deciding where to spend review time.',
        more: [['16:49','Two human reviews'],['17:00','How errors spread'],['17:40','Match the process to the task']],
        links: [['Dex Horthy · On human leverage','https://www.humanlayer.dev/blog/advanced-context-engineering']],
        credit: 'Teaching example · How one missed check can shape a test',
        flow: ['Miss the second check','Test only an already locked sheet','Miss the mid-upload bug'],
        addToBoard: true
      },
      {
        id: 'effort', time: '17:40', recap: true, title: 'Match context engineering to the task',
        takeaway: 'Start small. Add research when the change depends on behavior you haven’t traced.',
        slides: [
          {src:'slides/context-effort.png',width:1595,height:924,title:'18:05 · Four ways to approach a task',
            alt:'Four points rise from a direct request for a small fix to repeated research, plans and implementation sessions for a large refactor. The horizontal axis shows effort spent managing context. The vertical axis shows task difficulty.'},
          {src:'slides/context-practice.png',width:1558,height:878,title:'18:29 · Learn through practice with one tool',
            alt:'Dex recommends repeated practice with one tool to learn how much context engineering a task needs.'},
          {src:'slides/context-and-harness.png',width:1587,height:727,title:'18:52 · How Dex relates harness and context engineering',
            alt:'Overlapping areas show context engineering, harness engineering and building a coding agent. Examples include prompts, retrieval, history, memory, hooks, commands, subagents, MCP tools and codebase design.'}
        ],
        summary: 'Read the graph from left to right. More effort goes into finding the right facts, condensing them and deciding what to pass to the next step. Moving up means harder work becomes feasible. A better handoff can give the next agent fewer words to read.',
        teach: 'The dots are starting points. A change to one line in a shared component can require more investigation than a small standalone feature. Dex suggests practicing with one tool until you recognize when a quick request leaves gaps and when a long plan adds little.',
        checkHeaders: ['Task on the graph','Starting approach','Teaching example from the Board'],
        checks: [
          ['Small fix','Ask directly and check the result.','Rename a toolbar button. Check that the label fits.'],
          ['Small feature','Write a short plan and follow it.','Add a shortcut for zoom. Decide what happens while someone is typing.'],
          ['Feature across repositories','Trace the existing behavior once, review a plan and implement in phases.','If sharing spans a client and a service, trace both before changing who can edit a board.'],
          ['Large refactor','Split the work into smaller investigations, plans and sessions. Hand off verified findings after each step.','Replace board storage. First preserve old boards, then check saves and recovery before switching over.']
        ],
        why: 'In Dex’s diagram, harness engineering is part of context engineering. Consider the locked-sheet example. Context engineering means deciding the agent needs to see what happens if the sheet locks during a paste. Harness engineering could provide a command that runs that test and reports the failure. Building the coding agent itself involves making it able to call the command, read the result and decide what to do next. Those jobs overlap.',
        links: [['Ryan Lopopolo · Just-in-time context','notes.html#harness/timing'],['Dex · Research and planning','notes.html#context/plan']],
        more: [['18:05','Read the four dots'],['18:29','Practice with one tool'],['18:39','The steps can change'],['18:52','Harness engineering and context engineering']],
        credit: 'Teaching diagram · Choose one route for the task',
        flow: {layout:'context-effort',ratio:1.5}
      }
    ]
  },
  {
    id: 'parallel',
    title: 'Building Claude Code',
    author: 'Boris Cherny',
    video: 'julbw1JuAz0',
    refs: [['Transcript', 'https://www.textpurr.com/transcript/building-claude-code-with-boris-cherny']],
    intro: 'Running several agents creates two coordination problems. They can overwrite each other’s work, and they can make incompatible decisions even when their files never overlap.',
    sections: [
      {
        id: 'worktrees', time: '34:14', title: 'Give each change its own working tree',
        summary: 'Git worktrees let separate branches have their own checked-out files while sharing repository history.',
        teach: 'Two agents edit different versions of the same parser. In separate worktrees each can run tests against its own files without switching branches under the other. They can still collide if both start a server on the same port or write to the same database. Set those resources apart where needed, then test the combined change. A clean merge alone tells you very little about behavior.',
        flow: {start: 'Shared Git history', branches: ['Worktree A', 'Worktree B'], end: 'Merge and test'}
      },
      {
        id: 'planning', time: '37:44', title: 'Review plans while other tasks are running',
        summary: 'Reviewing a proposal early gives you a chance to catch incompatible assumptions before two changes depend on them.',
        teach: 'One agent plans to return an empty list when a search has no matches. A second plans to display a special message when it receives null. Both plans look sensible in isolation. Read them together, settle on one response shape, and give both workers the same example. A minute spent comparing those assumptions can save you from debugging two internally consistent implementations later.',
        flow: {start: 'Search feature', branches: ['API plan', 'Display plan'], end: 'Agree on empty list'}
      },
      {
        id: 'run', time: '42:04', title: 'Exercise the software you just built',
        summary: 'Launching the changed program tests assumptions that isolated checks can miss.',
        teach: 'A command-line tool passes every test of its argument parser, but the packaged executable points at the wrong entry file. Run that executable in a clean directory with a known input. Check its exit status and actual output. That short check crosses the packaging boundary where the bug lives. Keep the parser tests too, because they make failures inside the parser much easier to diagnose.',
        flow: ['Build the tool', 'Run the executable', 'Check output']
      }
    ]
  },
  {
    id: 'system-design',
    title: 'System Design in 11 Lessons',
    author: 'Eric Tech',
    video: 'v3yiCJl77U8',
    refs: [['Transcript', 'https://sozai.app/transcript/system-design-knowledge-in-16-minutes/']],
    intro: 'Three decisions from the talk are especially useful when changing a running system. What should stay together, what can overlap safely, and how do you limit a bad release?',
    sections: [
      {
        id: 'release', time: '6:58', title: 'Make a gradual rollout tell you something',
        summary: 'A small rollout limits exposure while you compare the new version with one you trust.',
        teach: 'Suppose a photo upload change fails only on large images. Releasing it to a small group limits the damage, but a chart of all uploads might hide the problem. Compare failures for large images across the old and new versions. Decide which result warrants stopping and how to restore the old behavior before increasing traffic. The useful part of the rollout is the decision you can make from the evidence.',
        flow: ['Release to a few', 'Compare errors', 'Expand or roll back']
      },
      {
        id: 'concurrency', time: '10:44', title: 'Test two requests at the same time',
        summary: 'Write down a rule that must survive every ordering of two competing requests.',
        teach: 'Only one seat remains. Two buyers both read “available” before either saves a booking. Putting the read and write in a transaction can still allow a race under some isolation levels. One solution is a uniqueness constraint on the event and seat. Test it with two simultaneous requests. Expect one booking, one clear rejection and exactly one seat record when both finish.',
        flow: {start: 'One free seat', branches: ['Buyer A tries', 'Buyer B tries'], end: 'One booking wins'}
      },
      {
        id: 'boundaries', time: '15:25', title: 'A service boundary makes versions matter',
        summary: 'A separate service can ship independently, so old and new message formats may coexist.',
        teach: 'A team wants to rename a field in a message. Inside a single app, the writer and reader can often change in one release. Across services, an older reader may still be running when the new writer ships. One migration is to teach readers to accept both names first, switch writers, then remove support for the old name once old messages can no longer arrive.',
        flow: ['Read both names', 'Switch writers', 'Drain old messages', 'Retire old name']
      }
    ]
  },
  {
    id: 'scaling',
    title: 'Give Me 44 Minutes, I’ll Make System Design Click Forever',
    author: 'Zachary Huang',
    video: 'AhPWujejHCs',
    refs: [
      ['Video chapters', 'https://www.youtube.com/watch?v=AhPWujejHCs'],
      ['Circuit breaker states', 'https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker']
    ],
    intro: 'Start with the half-open state if you already know the basics. The links jump to the video’s chapter openings. The examples below illustrate the ideas independently.',
    sections: [
      {
        id: 'half-open', time: '34:47', title: 'Probe recovery before restoring traffic',
        summary: 'A half-open breaker lets a few requests through to test recovery before the rest of the traffic returns.',
        teach: 'In normal operation the circuit is closed and requests pass. Repeated failures can trip it open, so calls fail quickly while the service gets a break. After a cooldown, half-open admits a limited number of probes. Picture a service that can handle ten requests a second while it warms up. Sending all the waiting traffic could knock it down again. A failed probe reopens the circuit. Enough successes close it and restore traffic.',
        flow: {steps: ['Open · wait', 'Half-open · probe', 'Enough successes?', 'Closed · resume'], retry: 'Probe failed', retryFrom: 2}
      },
      {
        id: 'retry', time: '26:32', title: 'Reuse the request ID when retrying',
        summary: 'An idempotent operation can be repeated without multiplying its intended effect.',
        teach: 'You submit a print order and the connection drops. Did the server receive it? Give the order a stable identifier and reuse it on retries. The server can store a unique order row under that identifier and return the existing result when the same request arrives again. A second, intentional order gets a new identifier. The key tells the server which attempts belong to the same decision.',
        flow: ['Submit order 42', 'Lose reply', 'Retry order 42', 'Find existing order']
      },
      {
        id: 'queue', time: '23:42', title: 'Use queues to absorb temporary spikes',
        summary: 'The queue absorbs a temporary burst while workers process the backlog at a sustainable rate.',
        teach: 'A printer can handle ten jobs per minute. If thirty arrive at once, the queue holds the extras and the last job can finish in about three minutes. If thirty arrive every minute, the backlog grows by twenty per minute indefinitely. Watch the age of the oldest request. An immediate “accepted” response can hide an increasingly long wait for the actual result.',
        flow: ['30 print jobs', 'Queue', '10 jobs per minute', 'Completed prints']
      }
    ]
  }
];

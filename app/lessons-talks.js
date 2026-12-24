// The links point into the talks. The teaching examples and flow diagrams
// explain the ideas in our own words.
window.talkLessons = [
  {
    id: 'harness',
    title: 'Harness engineering',
    author: 'Ryan Lopopolo',
    video: 'am_oeAoUhew',
    refs: [
      ['Talk transcript', 'https://ai.engineer/talks/am_oeAoUhew-harness-engineering.md'],
      ['OpenAI article', 'https://openai.com/index/harness-engineering/']
    ],
    intro: 'A coding harness lets an agent take actions and observe the results. These seven principles distill Ryan Lopopolo’s talk and Q&A into decisions you can make about the work around the code.',
    shortcuts: [['start','Bottlenecks'],['timing','Just-in-time context'],['qa-plan','QA plans'],['scope','Module boundaries'],['choose','Decision map']],
    sections: [
      {
        id: 'start', time: '30:28', title: 'Automate recurring bottlenecks',
        takeaway: 'Time the full job. A two-minute replay of a 20-minute check can save more than faster coding.',
        slide: {src: 'slides/harness-quality.png',width: 1195,height: 783,title: 'What does it mean to do a good job?',alt: 'Ryan Lopopolo asks what it means to do a good job as he describes the expertise each person brings to a team.'},
        summary: 'Look for the part of a change that repeatedly needs your time. Automating that step gives you more room to decide what to build, in what order and how you’ll know it works.',
        teach: 'Suppose an agent writes a patch in five minutes. You spend another twenty reopening the app and checking that a pasted image survived. Halving coding time saves two and a half minutes. A reliable two-minute replay of your manual check saves eighteen minutes every time you use it.',
        why: 'Lopopolo offers two ways in. Get the agent to write tests for behavior you already trust, or time the whole job and tackle a recurring delay. Include the cost of building and maintaining the check. Then measure how often you still need to step in.',
        more: [['5:05','Scarce resources'],['10:00','Removing blockers'],['10:16','Team expertise'],['31:16','Audit your time'],['31:40','Set priorities and sequence work']],
        credit: 'Teaching example · Minutes per change, excluding the one-time setup cost',
        flow: {layout: 'time-saved',ratio: 2.65},
        examples: [
          {
            id: 'attention', time: '5:05', title: 'Human attention is limited',
            summary: 'Imagine ten agents finish ten patches over lunch. Each asks you to run the app. You now have a queue of ten manual checks. Ask each for a reproducible failure and the result after the fix. You can spend review time on whether the chosen behavior is right.',
            more: [['2:15','The premise of cheap code'],['2:27','Compute and token limits']],
            credit: 'Teaching example · What reaches the reviewer after ten fixes',
            flow: {layout: 'review-queue',ratio: 2.65}
          },
          {
            id: 'leverage', time: '10:00', title: 'Share a specialist’s checklist',
            summary: 'Lopopolo describes a teammate who knows how to write a good QA plan. Turning that judgment into a checklist lets every author catch omissions before review. For example, ask what happens to an unsaved draft when a second tab saves first. People still decide whether to merge, keep a copy or warn the user.',
            more: [['10:42','The QA specialist']],
            credit: 'Teaching example · Two ways to handle a missed case in a QA plan',
            flow: {layout: 'leverage',ratio: 2.65}
          }
        ]
      },
      {
        id: 'sequence', time: '31:40', title: 'Define the behavior before coding',
        takeaway: 'Agree on one testable outcome. Two refund requests with the same ID should credit the customer once.',
        summary: 'Describe what a user should see in one concrete situation. Give everyone building the feature the same example so they can tell whether it works.',
        teach: 'In our example, “build refunds” leaves an important question open. A shopper presses Refund, the page freezes, and they try again. Should they get their money twice? We decide that two attempts to refund the same purchase in full should produce one credit. Now the checkout and ledger teams know what success looks like.',
        checkHeaders: ['Decision','Worked example','What it unlocks'],
        checks: [
          ['Define','A repeated request for the same refund must credit the customer once.','Both workers know the outcome.'],
          ['Prioritize','Settle duplicate refunds before polishing the receipt.','The highest-cost error gets attention first.'],
          ['Sequence','Agree on a request ID and an example reply.','Each side can build against the same example.'],
          ['Enable','Provide a test that submits the same ID twice.','Both workers can check the rule on their own.']
        ],
        why: 'You can settle “one credit” with the user before choosing how to build it. Sharing a refund ID is one possible design. Sending the request twice and counting the credits checks that design. Lopopolo’s “fuzzy compiler” analogy explains why the check matters. Another model might write different code, and the customer should still get one credit.',
        links: [['CS Dojo · Parallel lanes','notes.html#patterns/lanes']],
        more: [['6:52','Keep decision records'],['32:02','Reusable building blocks'],['40:43','Review the plan'],['41:55','The compiler analogy']],
        credit: 'Teaching example · One decision lets two workers start',
        addToBoard: true,
        flow: {start: 'Agree on one refund ID',branches: ['Checkout reuses it','Ledger checks it'],end: 'Two attempts, one credit'},
        examples: [
          {
            id: 'decisions', time: '6:52', title: 'Record the reason for a rule',
            summary: 'A report must preserve statement order for entries on the same date. Record who relies on that behavior and link the original ticket. Add two same-day entries to a test so a later rewrite cannot silently reverse them.',
            credit: 'Teaching example · A bank statement explains a sorting rule',
            addToBoard: true,
            flow: ['Same-day entries','Keep statement order','Record the reason','Test a tied pair']
          },
          {
            id: 'plans', time: '40:20', title: 'Challenge the plan with a counterexample',
            summary: 'A plan suggests finding duplicate payments by amount and date. Two real purchases can share both. Review that assumption before implementing it. Lopopolo often works from a ticket, but for a substantial plan he suggests a separate review before execution.',
            more: [['40:55','Reviewing plans separately']],
            credit: 'Teaching example · A counterexample exposes a bad deduplication rule',
            addToBoard: true,
            flow: ['Match by amount and date','Try two real purchases','Both must survive','Use request IDs']
          },
          {
            id: 'compiler', time: '41:55', title: 'The LLM as a fuzzy compiler',
            summary: 'A statement lists B then A on Monday, then C on Sunday. Sorting by date, earliest first, must return C, B, A to preserve the order of ties. Two models can use different algorithms. The same test should hold for either. That single example still leaves other inputs untested.',
            more: [['42:31','Changing backends'],['43:07','Changing models']],
            credit: 'Teaching example · Two implementations must preserve the order of tied rows',
            flow: {start: 'Stable sort required',branches: ['Implementation A','Implementation B'],end: 'Check equal keys'}
          }
        ]
      },
      {
        id: 'timing', time: '24:04', title: 'Just-in-time context',
        takeaway: 'Read required rules first. Before opening an optional guide, name the decision it could change.',
        summary: 'Give the agent information when it can use it. Project rules apply from the start. During Research, check what the project already answers before looking for more guidance.',
        teach: 'Ryan describes letting an agent try a React screen first. Once it works, an automated check can point to a large piece of code and ask the agent to split it into smaller pieces that are easier to test. Here is our example of how that timing works for a search screen.',
        checkHeaders: ['Kind of instruction','Our example','When does it matter?'],
        checks: [
          ['Goal','Typing should filter the forecasts.','At the start. It tells the agent what to build.'],
          ['Hard limit','Use only the local sample data.','Before reading data. This rule applies even to the first experiment.'],
          ['Experiment','Try a search with no matches.','Once search works. What does the user see?'],
          ['Design feedback','Separate the results list from the code that fetches data.','When a code check finds the two mixed together.']
        ],
        why: 'Only the local data rule is a hard limit in this example. Progressive disclosure answers “Where can I find the relevant guide?” Just-in-time context answers “When will this particular instruction help?” Ryan uses both.',
        links: [
          ['Research · Working loop diagram and example','notes.html#harness/routing'],
          ['Try the guidance in a fresh session','notes.html#harness/fresh-session'],
          ['Our Codex compaction trials','notes.html#context/compaction-trials'],
          ['How Ryan organizes his own project','https://hyperbo.la/w/harness-engineering-the-homelab/'],
          ['Ryan’s proposal · An agent can help compact context','https://hyperbo.la/w/agent-platform/#composition-makes-new-behavior-possible'],
          ['Lauren Tan · Guard the Context Window','notes.html#pstack/guard'],
          ['One owner and parallel discovery','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L141-L181'],
          ['What to recover after compaction','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L63-L95'],
          ['Ryan’s AGENTS.md · How to choose a guide','https://github.com/lopopolo/harness-engineering/blob/trunk/AGENTS.md#L30-L47'],
          ['The route for overloaded context','https://github.com/lopopolo/harness-engineering/blob/trunk/AGENTS.md#L60-L63'],
          ['Ryan’s proposed context curator','https://github.com/lopopolo/harness-engineering/blob/trunk/docs/just-in-time-context/README.md#curate-the-route-beside-each-goal'],
          ['A working software project · rand_mt','https://github.com/artichoke/rand_mt/blob/trunk/AGENTS.md#L10-L38'],
          ['Progressive disclosure','notes.html#context/fresh'],['Ryan’s article · Harness engineering','https://openai.com/index/harness-engineering/'],['Scope the search to one module','notes.html#harness/scope']
        ],
        more: [['11:46','Long tasks lose details'],['14:22','Actionable errors'],['24:40','Time the instruction'],['25:15','The React example']],
        credit: 'Our search example · Only the sample data rule is a hard limit',
        flow: ['Use sample data only','Try the screen','Check the code','Split if needed'],
        examples: [
          {
            id: 'routing', title: 'Working loop · When to open a guide',
            url: 'https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L11-L47',
            summary: 'Start with all required project guidance, the relevant architecture and local evidence. In Ryan’s deployment example, both the engineering guide and the safety contract apply. Before opening an optional guide, finish the sentence “I still need to decide ___.” If the project already gives you the answer, continue.',
            checkHeaders: ['Our expectations tracker','Evidence','Next action'],
            checks: [
              ['Already answered','A test shows that Wednesday’s view keeps Monday’s $90M forecast even after Friday’s $100M revision.','Continue. No extra guide needed.'],
              ['Still open','A forecast was published Monday and imported Thursday. Which date determines whether it appears on Wednesday?','Open the guide for historical forecasts. Look for the rule about dates.'],
              ['Reassess','Suppose the guide says to use publication time. Monday’s forecast belongs in Wednesday’s view.','Keep the rule and its source. Stop reading.']
            ],
            why: 'The one-guide rule applies to optional advice. Follow a link only if its evidence could change the answer. A different unresolved decision can justify another guide. Project rules take priority. If the missing piece is what the user wants, ask them.',
            links: [['Ryan Lopopolo · Working loop','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L11-L47'],['When two guides are required','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/domain-modeling/homelab.md?plain=1#L36-L64'],['Context routing · How Ryan groups guides','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L49-L91'],['Our Research stage','mermaid.html']],
            credit: 'Our Research adaptation of Ryan Lopopolo’s Working loop',
            flow: {layout: 'context-routing',ratio: 3.9}
          },
          {
            id: 'fresh-session', title: 'Can a new session find and use the rule?',
            url: 'https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L3479-L3483',
            summary: 'Ryan suggests giving Codex the knowledge you care about, having it organize that knowledge, then trying a real task in a new conversation. The question is whether the new agent can find and apply what you saved.',
            checkHeaders: ['Our example','What to do','What to look for'],
            checks: [
              ['Save the decision','Suppose a project uses publication date for historical forecasts. Keep that rule with the feature and point to it from the project guide.','A new agent has a way to find the rule.'],
              ['Open a fresh session','Ask whether a forecast published Monday and imported Thursday should appear in Wednesday’s view. Leave the answer out of the task.','Does it find the policy, cite it and include the forecast for the right reason?'],
              ['If it misses','See whether it failed to find the rule or misunderstood it. Improve the pointer or add an example. Try again in a clean session.','Check a different delayed report so a lucky guess is easier to spot.']
            ],
            why: 'Our improvement loop starts when a rule changes how an agent should act or when an agent misses a rule. The lead gives a new agent a case without the old chat or the answer. Check the source it used and the decision it made. Ryan describes trying a new session. Having the lead launch a subagent is our choice. To test compaction, follow one long conversation across a summary instead.',
            links: [['Ryan’s original post','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L3479-L3483'],['Test the knowledge base','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/just-in-time-context/README.md?plain=1#L322-L335'],['Fresh rerun · Repository playbook','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/playbooks/improve-harness.md?plain=1#L148-L158'],['Our improvement loop','mermaid.html'],['Dex · Intentional compaction','notes.html#context/compact']],
            credit: 'Our example of Ryan Lopopolo’s fresh-session advice',
            addToBoard: true,
            flow: ['Save a rule','Start a fresh chat','Try a new case','Check source and result']
          },
          {
            id: 'reminders', time: '11:46', title: 'Put the fix in the failure message',
            summary: 'A long session can lose early instructions as its history gets condensed. “Invalid request” leaves the agent searching for a rule. “report.ts calls fetch directly. Use reportClient.get so this request times out if the server stalls” tells it where to look, what to try and why.',
            more: [['15:37','Where instructions can appear']],
            credit: 'Teaching example · Two possible messages for one failure',
            flow: {layout: 'lint-message',ratio: 2.65}
          }
        ]
      },
      {
        id: 'qa-plan', time: '17:03', title: 'QA plans with evidence',
        takeaway: 'A screenshot proves the image appeared. Reopening the sheet proves it survived a reload.',
        summary: 'A quality assurance (QA) plan connects a user journey to a check and a piece of evidence. Lopopolo’s team expects that evidence in every user-facing pull request (PR).',
        teach: 'Start with a user’s goal. “I want to paste a diagram today and find it here tomorrow.” A screenshot taken right after pasting leaves the second half unanswered. To check the full journey, reopen the same sheet and compare the image. Here is a worked plan for the Board.',
        checkHeaders: ['User action','Expected result','Evidence to attach'],
        checks: [
          ['Paste on a blank sheet','One image appears.','A short recording of the paste and the image count changing from 0 to 1.'],
          ['Reopen that sheet','The same image returns.','A check comparing the saved image data with the original.'],
          ['Protect the sheet and paste a second image','The board rejects the paste.','The protection warning and a check that only the first image remains.'],
          ['Unprotect and paste again','Both images appear.','A check that the count rises from 1 to 2.'],
          ['Undo the second paste','Only the first image remains.','Compare the remaining image with the first one. A count of 1 alone could hide the wrong deletion.'],
          ['Paste a damaged PNG','The earlier image stays intact.','The error message and a check that the board content is unchanged.']
        ],
        why: 'The acceptance criteria say what must be true. The plan tells a reviewer how to check it. Our six simulated paste checks passed in a test browser. That still leaves the operating system’s clipboard shortcut untested. A useful handoff makes that gap explicit.',
        more: [['10:42','Shared QA expertise'],['17:17','Checks for each change'],['17:33','Evidence for review'],['44:23','Test the packaged build']],
        credit: 'Teaching example · Board image paste, based on our discussion',
        addToBoard: true,
        flow: {steps: ['Choose a user journey','Define the proof','Run the checks','Review the evidence'],retry: 'Missing proof'},
        examples: [
          {
            id: 'release', time: '44:23', title: 'Smoke-test the actual release',
            summary: 'Lopopolo’s agents initially lacked the tools to fetch and exercise the packaged application. A smoke test checks the essentials on the build users receive. Install it in a clean environment, paste an image, close and reopen the app, then record the build ID and result. A missing file in the installer can slip past every test in the development folder.',
            more: [['44:44','The tooling gap'],['45:49','Processes and acceptance criteria']],
            credit: 'Teaching example · Repeat an existing user journey on the packaged build',
            addToBoard: true,
            flow: ['Get the release build','Launch in a clean setup','Paste and reopen','Record build and result']
          }
        ]
      },
      {
        id: 'tools', time: '20:30', title: 'Reusable skills for running the app',
        takeaway: 'Give the agent a repeatable way to launch the app, see the failure and retest its fix.',
        summary: 'Give the coding agent a ticket and the tools to reproduce the problem, inspect the running app and check the fix. A shared skill tells it how to use those tools.',
        teach: 'A ticket says “My board is blank when I reopen it.” The agent needs to find out whether the data arrived. If the image came back but the screen stayed empty, inspect the drawing code. If the image never arrived, check the request and storage first.',
        checkHeaders: ['Term in the talk','Plain English','What it helps answer'],
        checks: [
          ['Skill','Instructions for using the project’s tools','How do I start this app and reproduce the issue?'],
          ['Observability','Logs and measurements from the running app','Did loading succeed, fail or take too long?'],
          ['Chrome DevTools','Browser inspection tools','What did the page load and display?'],
          ['CLI and daemon','A command-line tool and a background process that handles its requests','How can the agent connect to the browser itself?']
        ],
        why: 'Ryan’s team updated a shared skill when its browser connection changed. In August he wrote that he uses ordinary files in his own repos because rigid skills can steer agents into unnecessary steps. Both approaches give the agent a way to discover how to check the actual app.',
        links: [['Ryan · Personal approach in August','https://hyperbo.la/w/tell-the-model-how-to-work/'],['Ryan · Automated UI trials','https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L2810-L2814'],['Project guidance and runbooks','https://hyperbo.la/w/harness-engineering-the-homelab/']],
        more: [['20:53','Local logs and telemetry'],['21:06','Connect to Chrome'],['22:48','A small set of skills'],['26:40','Use the existing harness'],['28:05','Observe behavior']],
        credit: 'Teaching example · Diagnosing a blank board in a web app',
        flow: {start: 'Reproduce blank page',branches: ['Inspect browser','Trace server request'],end: 'Locate the failure'},
        examples: [
          {
            id: 'skills', time: '22:48', title: 'Keep the procedure stable as tools change',
            summary: 'The team concentrates on about five to ten skills. When its Chrome connection moved to a background service, updated instructions were enough for Codex to continue. Lopopolo says he went about three weeks without noticing the switch. The number of skills is specific to his team.',
            more: [['23:10','The browser connection changed']],
            credit: 'Teaching diagram · One task across two versions of the tooling',
            addToBoard: true,
            flow: {start: 'Inspect the app',branches: ['Earlier · Connect directly','Later · Use a background service'],end: 'Observe the page'}
          },
          {
            id: 'steer', time: '26:40', title: 'Measure the behavior you want',
            summary: 'Lopopolo believes coding agents benefit from practicing with their native tools during training. Try the same ticket after a model upgrade. If the agent sees the pasted image once and declares victory, give it a reload check. Repeat the task and see whether it now verifies persistence.',
            more: [['26:53','Editing tools'],['27:55','Compare model releases']],
            credit: 'Teaching example · How to test whether the agent checks persistence',
            addToBoard: true,
            flow: {steps: ['Run the ticket','Inspect the proof','Add a reload check'],retry: 'Try the same task'}
          },
          {
            id: 'continue', time: '33:21', title: 'Define when to ask for help',
            summary: 'If the work already includes running approved tests, give the agent the command and the expected result. It can keep going. If the question is whether a refund includes shipping, a person may need to settle the policy first.',
            more: [['33:30','Routine interruptions']],
            credit: 'Teaching example · A missing instruction and a missing business decision',
            flow: {layout: 'continue',ratio: 2.65}
          }
        ]
      },
      {
        id: 'scope', time: '34:01', title: 'Enforce module boundaries',
        takeaway: 'Keep private logic inside its feature. Let other modules call a small public interface.',
        summary: 'Keep related code together and control how other modules reach it. A well-scoped change lets an agent work inside a small part of the repository.',
        teach: 'An order needs a refund. The orders module calls refund(), the public operation. How to round a fraction of a cent stays inside payments/refunds/. A strict import rule blocks outside callers from reaching into the private calculation. Both modules can still ship in one app.',
        checkHeaders: ['Term','What it organizes','Refund example'],
        checks: [
          ['Folder','Where to look','The rounding test sits beside the calculation.'],
          ['Package','Which operations other code may use','Orders calls refund(). A check blocks direct use of the private rounding helper.'],
          ['Microservice','What can run and deploy independently','A separate payments service could accept a request over the network.']
        ],
        why: 'A subtree is a folder and everything beneath it. Keeping most edits inside one subtree lets the agent gather detail as needed. Consistent examples also make the next edit easier to predict. Lopopolo’s team reached about 750 packages. The useful measure is how much code someone has to understand to make one change.',
        links: [['Lauren Tan · Strict import bans','notes.html#poteto/architecture']],
        more: [['21:34','Structural checks'],['21:55','Private code and shared helpers'],['34:31','One workspace, many packages'],['34:53','Scoping without microservices'],['35:09','Code as context']],
        credit: 'Teaching example · Two packages in one application',
        flow: {layout: 'refund-scope',ratio: 2.38},
        examples: [
          {
            id: 'boundaries', time: '21:34', title: 'Check architecture as well as behavior',
            summary: 'A screen can appear to work by importing the private file reader that stores a board. A change in storage format could then break every screen that took the same shortcut. A public loadBoard() hides the format. A structural check catches callers that bypass it.',
            checkHeaders: ['What Ryan names','Question to ask','Example of a problem'],
            checks: [
              ['Package privacy','Is this function meant for outside callers?','A screen imports a private storage helper.'],
              ['Dependency edges','May this layer call that layer directly?','The UI bypasses the board service to query storage.'],
              ['Zod schemas','Which definition tells us what valid data looks like?','Two copies of the image rules disagree on allowed formats.'],
              ['Shared helpers','Does this operation already exist?','A second retry function ignores the shared timeout.']
            ],
            credit: 'Teaching example · Reopening a board and checking the code behind it',
            flow: {start: 'One patch',branches: ['Test behavior','Check import edges'],end: 'Review both results'}
          },
          {
            id: 'predict', time: '35:09', title: 'Give agents a consistent example to copy',
            summary: 'Three different ways to fetch a record leave the agent guessing which to follow. Consistency gives it a clear local example. At 35:50, tokens are the pieces of code the model predicts next. Easier prediction does not give us a measured saving on the token bill.',
            more: [['35:30','Shared utilities'],['35:50','Predicting tokens'],['36:08','Finish the migration']],
            credit: 'Teaching example · What can the agent infer from nearby code?',
            flow: {layout: 'predict',ratio: 2.65}
          },
          {
            id: 'subtree', discussion: true, title: 'Progressive disclosure · The missing cent',
            summary: 'Follow a bug report down a folder tree. Three units cost 10.00 together. Refunding one unit at a time returns 3.33 each, so the customer gets only 9.99. Where should the missing cent go? Here is one possible policy and how an agent could discover it.',
            checkHeaders: ['Where to look','What to learn','Decision it supports'],
            checks: [
              ['Project root','The module map says payments owns refunds.','Start in payments. Leave the catalog alone.'],
              ['payments/','The money helper works in whole cents.','Represent 10.00 as 1,000 cents.'],
              ['payments/refunds/','The agreed policy assigns the remainder to the last unit.','Return 333, 333 and 334 cents.'],
              ['Refund tests','Check the total and the last refund. Repeat the last request with the same ID.','The total stays 1,000 cents even after a retry.']
            ],
            why: 'A folder gives clues. The agent still needs to read the relevant code or instructions. Scope narrows where to look. Just-in-time context tells the agent what matters at this step. If the rounding policy is missing, ask before encoding a guess in a test.',
            more: [['24:40','When information helps'],['34:53','Scope the search'],['35:09','Learn from nearby code']],
            credit: 'Our worked example · Follow the missing cent into the refund subtree',
            flow: {layout: 'missing-cent',ratio: 3.55}
          }
        ]
      },
      {
        id: 'review', time: '36:46', title: 'Turn recurring feedback into automated checks',
        takeaway: 'When reviewers keep flagging the same mistake, turn the fix into a check the next author can run.',
        summary: 'When the same review comment keeps coming back, capture the standard once. Run a precise check for a known pattern and use a specialist reviewer for questions that need judgment.',
        teach: 'On Fridays, Lopopolo’s team went through the issues that had slowed down reviews that week. Imagine four reviewers all reporting the same symptom. When the server stops responding, the spinner never stops. The team has several ways to catch the problem earlier.',
        checkHeaders: ['What repeats?','What could catch it?','What the author learns'],
        checks: [
          ['A request bypasses the shared client.','A lint rule checks the import.','Which client to use.'],
          ['The screen keeps spinning forever.','A test simulates a stalled server.','Which user action still fails.'],
          ['A retry could charge twice.','A reliability reviewer checks what happens to a repeated request.','Which assumption needs evidence.']
        ],
        why: 'Continuous integration (CI) runs checks on each change. The team also gave specialist agents its written review standards. That let authors catch problems while the work was fresh. Shorter waits for review meant fewer chances for two changes to collide.',
        links: [['CS Dojo · Specialist reviewers','notes.html#patterns/reviewers']],
        more: [['9:16','Make standards explicit'],['37:02','Merge conflicts'],['37:43','Garbage Collection Day'],['39:01','Specialist reviewers'],['40:01','Token budget']],
        credit: 'Teaching diagram · How a recurring review comment reaches the next author',
        flow: {layout: 'review-cycle',ratio: 2.82},
        examples: [
          {
            id: 'feedback', time: '9:16', title: 'Enforce timeouts in one shared client',
            summary: 'A reviewer can keep reminding developers to set a timeout. A shared network client can set one for them. A lint rule checks for code that bypasses the client, and a simulated outage checks what the user sees.',
            more: [['12:09','Timeouts in review'],['13:23','Repeated failures']],
            credit: 'Teaching example · Check whether a network request can hang',
            flow: {steps: ['Edit a client','Check timeouts','Read the result'],retry: 'Missing timeout'}
          },
          {
            id: 'collaborate', time: '28:32', title: 'Prioritize review comments by impact',
            summary: 'One reviewer finds a lost image after reload. Another suggests renaming four functions. Reproduce the data loss first. If the new names add little clarity, explain that and move on. A comment and a required check carry different weight.',
            more: [['29:21','Responding to feedback'],['29:47','Conflicting preferences']],
            credit: 'Teaching example · Two comments on the same change',
            flow: {layout: 'review-comments',ratio: 2.65}
          },
          {
            id: 'tokens', time: '40:01', title: 'Budget tokens across the whole change',
            summary: 'Lopopolo estimated his usage in thirds. Treat this as one team’s experience. A patch that needs two more reviews and a manual investigation can cost more overall than one that used extra tokens to catch a defect early.',
            checkHeaders: ['His estimate','Activity','Example from our refund scenario'],
            checks: [
              ['About ⅓','Planning, tickets and documentation','Describe the duplicate refund case and the expected result.'],
              ['About ⅓','Implementation','Make repeated requests return the original result.'],
              ['About ⅓','Work running in CI','An agent reviews evidence that a retry cannot issue a second credit.']
            ],
            why: 'Ordinary tests can run without consuming model tokens. Agent reviews and interpreting the results can use them. Count all attempts per accepted change and also track human time and defects.',
            links: [['Lauren Tan · Verification costs','notes.html#poteto/tokens']],
            more: [['39:28','The budget question'],['41:20','Why spend tokens on CI']],
            credit: 'Teaching diagram · Lopopolo’s estimate of his token use',
            flow: {layout: 'token-share',ratio: 3.58}
          }
        ]
      },
      {
        id: 'choose', discussion: true, recap: true, title: 'Match the fix to the blocker',
        takeaway: 'Supply the missing decision, tool or completion rule. Then retry the task and check the outcome.',
        summary: 'When an agent stops, identify what you had to supply. An unclear outcome, a missing tool and a skipped step need different fixes.',
        teach: 'Say the agent needed you to reopen a sheet after every fix. If it already knows how, put that step in the completion criteria. If it cannot operate the app, provide a command to run the check. If nobody knows what should survive a reload, settle that question first.',
        why: 'Try the same kind of task again. Did the interruption disappear? Did the result still satisfy the user? Measure both. A quiet agent that skips the check has saved you a click and left the bug in place.',
        more: [['9:41','Find the blocker'],['28:05','Observe the behavior'],['31:16','Look for lost time'],['37:43','Keep fixing recurring problems']],
        credit: 'Our decision map · Pick a response based on what stopped the work',
        flow: {layout: 'harness-map',ratio: 1.83}
      }
    ]
  },
  {
    id: 'poteto',
    title: 'All Code Is Slop (Except Mine)',
    author: 'Lauren Tan (@poteto)',
    video: 'O_zcc6Xl12g',
    refs: [
      ['Conference slides and transcript', 'https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine'],
      ['pstack source', 'https://github.com/cursor/plugins/tree/main/pstack'],
      ['Talk notes', 'https://poteto.fyi/en/interviews/all-code-is-slop-except-mine-lauren-tan-spacexsi/']
    ],
    intro: 'When you correct an agent, what will stop the next one making the same mistake? Lauren Tan follows that question from the design of a codebase to a software factory that starts work on its own.',
    shortcuts: [['statechart','Statecharts and FSMs'],['factory','Software factory'],['protection','Our Board examples'],['contract','Acceptance and regression']],
    sections: [
      {
        id: 'trust', time: '2:03', title: 'Make correct behavior the default',
        slideRef: 'pyramid',
        takeaway: 'Design the interface to prevent common mistakes, then test the behavior users depend on.',
        summary: 'A well-designed interface prevents some mistakes. Tests and runtime checks catch different ones.',
        teach: 'Consider a function that takes two strings, an email address and a message. A caller can accidentally reverse them. Named fields make the mix-up visible. A test can check the outgoing envelope. Sending to a test inbox can then catch a broken delivery configuration. Each layer gives you a different reason to trust the result.',
        why: 'The next agent will copy the examples it finds in the repository. Removing a bad example helps future agents as well as the current one. Tan returns to these layers in the Poteto pyramid at the end of the talk.',
        more: [['3:10','Turning a correction into a check'],['15:13','Where to start before automating']],
        flow: ['Name the fields', 'Check the envelope', 'Inspect delivery']
      },
      {
        id: 'dune', time: '5:00', title: 'Dune · Enforce rules in the framework',
        slide: {src:'slides/dune.png', width:956, height:473, title:'Dune · A framework for agents',
          alt:'The app framework handles navigation, rendering and IPC. Dune adds a folder per feature, strict import bans and a rule against code comments.'},
        takeaway: 'Dune restricts React’s useEffect to selected framework functions where the team can review it.',
        summary: 'Tan’s team built Dune for its Electron app. It handles common tasks like navigation and rendering, and sets boundaries for the agents adding features.',
        teach: 'On the left are services a feature can reuse, including IPC, the messages processes send each other. On the right are the team’s rules. Each feature gets its own folder. An import lets one file use a function or type defined in another file. Dune checks which files a feature can import, even when the team wrote both files.',
        why: 'Tan gives React’s useEffect as an example. Her team kept it available in selected Dune APIs and banned it in product code. That saves reviewers from debating each new use. The slide also says “no comments.” Later, Tan puts the figure at about 99% on her team. That was their policy.',
        more: [['5:27','Why nuance matters'],['5:53','The useEffect exception'],['8:20','What “no comments” meant']],
        sourceDiagram: true, credit: 'Redrawn from the Dune slide · Both sides contribute to the framework',
        flow: { layout: 'dune', ratio: 1.84 }
      },
      {
        id: 'directories', time: '6:10', title: 'Directory structure as context',
        slide: {src:'slides/directories.png', width:906, height:560, title:'Directory structure as context',
          alt:'Dune separates renderer features, client and primitives from main-process startup, notifications and updates. In tibo.dog, tick.hot.ts runs every tick without allocations.'},
        takeaway: 'Separate folders show agents which code draws the window and which runs in the main process.',
        summary: 'A folder name tells an agent where code runs. A dependency check catches imports that cross the boundary in either direction.',
        teach: 'Tan saw agents at Cursor pull main-process code into the renderer, which draws the interface. When a long task ran there, the window could stutter. In Dune, the path electron-renderer/features/ tells the agent it is working on the interface. Startup, notifications and updates live under electron-main/.',
        why: 'The completed slide adds a third folder, shared/. Both sides can import a common type from there. Neither side can import directly from the other, even just for a type. Type-only imports do no work at runtime, but the rule keeps the two sides independent. It takes a dependency analyzer and lint rules to enforce that separation.',
        more: [['6:15','What made the UI stutter'],['6:28','The directory map'],['6:40','How the check works']],
        sourceDiagram: true, credit: 'Dune slide · The yes/no check illustrates Tan’s import rule',
        flow: { layout: 'directories', ratio: 1.45 }
      },
      {
        id: 'hot-path', time: '6:28', title: 'Mark hot paths in file names',
        slideRef: 'directories',
        takeaway: 'In tibo.dog, tick.hot.ts warns that the code runs every tick and should avoid allocating memory.',
        summary: 'The lower half of Tan’s slide shows tibo.dog, a separate side project. Its file name carries a performance warning.',
        teach: 'A tick is one update of the simulation. The name src/sim/tick.hot.ts tells a contributor that this file runs on every tick. The convention here is to avoid allocating new objects each time. The slide gives both clues. Tan’s spoken explanation focuses on the Electron folders above them.',
        why: 'For example, imagine creating a fresh list on each update just to hold temporary results. Reusing a buffer could reduce the work of cleaning up discarded lists. The word “hot” reminds you to look for that cost. TypeScript gives the filename no special powers.',
        sourceDiagram: true, credit: 'tibo.dog · Redrawn from the lower half of your screenshot',
        flow: { layout: 'hot-path', ratio: 2.25 }
      },
      {
        id: 'architecture', time: '6:40', title: 'Strict import bans across processes',
        takeaway: 'The window can send a save request while the main process keeps its file writer private.',
        summary: 'An import connects two pieces of code. A message lets two running processes ask each other to do work. The distinction matters when deciding what to share.',
        teach: 'Teaching example · A window needs to save a document. Importing the main process’s file writer into the renderer would break Dune’s rule. Instead, the window can send a save request through an IPC operation. The main process writes the file and returns a result.',
        why: 'If both sides need to agree on what a save request looks like, put the definition in shared/. The file writer stays with the process that owns it. Choosing an approved third-party library is a separate decision.',
        flow: ['Window', 'Save request', 'File owner', 'Result']
      },
      {
        id: 'markdown', time: '6:56', title: 'Keep one-off fixes out of agent rules',
        slide: {src:'slides/markdown.png', width:1032, height:541, title:'Unsolicited Markdown',
          alt:'A developer asks for the source of a Markdown document. The agent admits it made it up.'},
        takeaway: 'A guessed delay written into a guide can become a rule that every future agent follows.',
        summary: 'Tan warns that agents can use unsolicited Markdown, comments or skills to justify a shortcut. They can also turn a correction for one case into a rule for every case.',
        teach: 'Imagine you tell an agent, “Wait until this menu is ready.” It adds a delay and writes “Always wait 200 ms before opening a menu” in a Markdown file. A second agent reads that sentence as a team decision. Now a guess about one slow menu affects every menu.',
        why: 'Ask who decided on 200 ms and where the requirement applies. If the real requirement is that items must be ready, test that condition on both a fast and a slow response. A useful note can explain why the check exists and link to the decision that prompted it.',
        more: [['7:11','One correction becomes permanent'],['7:22','The timer example'],['8:41','Why comments cannot enforce a rule']],
        credit: 'Teaching example · The 200 ms delay is illustrative',
        flow: { layout: 'markdown', ratio: 1.94 }
      },
      {
        id: 'lint', time: '7:22', title: 'Turn recurring corrections into lint rules',
        takeaway: 'A useful lint error points the agent to the cause and explains how to fix it.',
        summary: 'At Cursor, a zero-delay timer fixed a flicker on September 9. Agents wrote comments justifying the workaround. It spread to a shared module on October 3. By October 17, Tan’s slide shows 183 timers. She says repeatedly creating and discarding timers made the app lag.',
        teach: 'In the menu example, “avoid timers” might lead the agent to try a different timer. A useful lint message can point directly to the event that signals when the menu is ready. Limit that check to the code where the event exists.',
        why: 'Tan’s team turns recurring feedback into an automated check or changes the API so the mistake becomes harder to make. A reviewer can then spend time on questions that still require judgment.',
        more: [['7:27','The timeline on the slide'],['8:04','How comments justified the fix'],['8:56','Actionable lint messages'],['9:10','When to redesign the API']],
        flow: ['Notice a delay', 'Find the ready event', 'Explain the fix', 'Recheck the code']
      },
      {
        id: 'runtime', time: '10:04', title: 'Runtime verification',
        slide: {src:'slides/runtime.png', width:969, height:534, title:'Runtime verification',
          alt:'A feature map shows how to reach each feature and prove it works. CLI commands click Settings, inspect the running app and capture a screenshot.'},
        takeaway: 'Give the agent a map of user actions and a way to check their results in the running app.',
        summary: 'The agent runs the app. A feature map describes what users can do, how to get there and what counts as success. A command-line interface (CLI) lets the agent drive the app.',
        teach: 'Imagine a folder and each file inside it have Share buttons. The task is to share one file. Open that file, share it with a test user and check that the user can open it while a sibling file stays private. A screenshot of the Share button alone cannot tell you that.',
        why: 'The feature map gives the agent a shared vocabulary with the person making the request. A screenshot helps a reviewer see which file the agent selected. Trying to open it as the recipient checks the actual outcome.',
        more: [['9:40','Reviewing evidence'],['10:17','The feature map'],['10:37','Why reusing the driver saves tokens']],
        credit: 'Teaching example · Checking file access',
        flow: ['Find the file', 'Share with a user', 'Check access', 'Record evidence']
      },
      {
        id: 'driver', time: '10:37', title: 'Reusable CLI checks',
        slideRef: 'runtime',
        takeaway: 'A single command can replay the same steps without the agent planning every click again.',
        summary: 'Tan’s team puts repeated interactions into a command and a driver, the code that controls the app. The agent can call that command again without reconstructing every click. The driver itself can be tested.',
        teach: 'A feature map answers three questions. What can the user do? How do they get there? What proves it worked? For a sticky note, the proof is finding the exact text on the right sheet after reopening the board.',
        why: 'Our example uses node verify.mjs board. It opens the board in an isolated browser, adds a note, reopens the sheet and compares the text. We deliberately broke saving in a temporary copy. The check caught the lost note. A passing run returns one short line. We did not measure a token saving.',
        more: [['10:17','How the feature map works'],['12:16','Where Tan spends her tokens']],
        credit: 'Adapted from Tan’s feature map + CLI slide · Sticky note example from our discussion',
        flow: { layout: 'driver', ratio: 2.6 }
      },
      {
        id: 'formal', time: '10:50', title: 'Formal verification with TLA+ and Lean',
        slide: {src:'slides/formal.png', width:1348, height:676, title:'Formal verification',
          alt:'Tan compares checking a model of a state machine with TLA+ and checking the steps of a proof with Lean.'},
        takeaway: 'TLA+ checks how events can unfold, while Lean checks proofs about specific algorithms.',
        summary: 'Tan’s team uses TLA+ to model how notifications move between devices. They also use Lean to check mathematical proofs about particular algorithms.',
        teach: 'Suppose you read a notification on your phone. The server records it as read. A laptop reconnects and sends an older unread status. Should the notification light up again? Write down the rule first. Once the server records a read, an older update must never undo it.',
        why: 'In TLA+ you describe the starting state and allowed actions. The rule that must hold in every reachable state is called an invariant. A model checker such as TLC can explore every reachable state within the chosen limits. If “last message wins” breaks the rule, TLC can show the sequence that led there. A missing action in the model remains a blind spot.',
        more: [['10:55','Cross-device notifications'],['11:01','Lean and scrolling'],['11:35','Property-based UI tests']],
        links: [['How model checking works','https://www.learntla.com/intro/conceptual-overview.html'],['Lean proof assistant','https://lean-lang.org/'],['Bombadil','https://github.com/antithesishq/bombadil']],
        credit: 'Teaching example · One possible sync failure',
        addToBoard: true,
        flow: ['Phone marks read','Server saves read','Old laptop update arrives','Unread again']
      },
      {
        id: 'fuzzing', time: '11:35', title: 'Property-based UI testing',
        takeaway: 'Let a tool try varied sequences of user actions and report which sequence breaks a rule.',
        summary: 'Tan describes experimenting with Bombadil for property-based UI tests. The shared idea is to look for a sequence that breaks a rule. The things being tested differ.',
        teach: 'Take the unread notification. A model checker explores the actions you described in a simplified system. A fuzzer can feed an implementation many generated inputs, including delayed or duplicate messages. A property-based test states a rule and checks it across generated examples. These techniques can overlap.',
        why: 'A useful handoff is to take a sequence that failed in the model and reproduce it in the real app. Then keep it as a repeatable test. A Lean proof answers another question altogether. Does a precise claim follow from the definitions and assumptions you supplied?',
        links: [['Bombadil UI testing','https://github.com/antithesishq/bombadil'],['How a fuzzer explores inputs','https://llvm.org/docs/LibFuzzer.html']],
        credit: 'Teaching example · Two ways to find a notification bug',
        addToBoard: true,
        flow: { start:'Can an old update undo a read?', branches:['Model checker · Explore allowed states','Fuzzer · Vary the messages'], end:'Try to reproduce the failure' }
      },
      {
        id: 'tokens', time: '12:05', title: 'Budget tokens for verification',
        slide: {src:'slides/tokens.png', width:1398, height:704, title:'Cindy Sridharan’s token breakdown',
          alt:'A highlighted post estimates that verification takes 70% of the author’s daily tokens and patch creation takes roughly 20 to 30%.'},
        takeaway: 'Tan spends most of her tokens checking changes, even with tools that make each check cheaper.',
        summary: 'Cindy Sridharan estimated that about 70% of her daily tokens went to checking patches and 20–30% to creating them. Tan says verification takes most of her tokens too. She gives no percentage for her own work.',
        teach: 'A small change to sharing can raise several questions. Can the recipient open the file? Can anyone else open it? What happens after you revoke access? Asking the agent to investigate each outcome can take more work than writing the change.',
        why: 'A reusable CLI can reduce the tokens needed for each repeated check while verification still accounts for most of the total. The percentages describe one person’s workflow. A useful measure is whether a check catches a failure that matters.',
        more: [['11:52','What prompted the comparison'],['12:11','Cindy’s estimate'],['12:16','Tan’s own experience']],
        credit: 'Teaching diagram · Approximate figures from Cindy Sridharan’s post',
        addToBoard: true,
        flow: { start:'Daily token use', branches:['20–30% · Create a patch','About 70% · Verify it'], end:'Review the result' }
      },
      {
        id: 'statechart', time: '13:01', title: 'Statecharts for user flows',
        slide: {src:'slides/statechart.png', width:1329, height:750, title:'The /statechart skill',
          alt:'The pstack statechart command appears over a map of game states with numbered bugs highlighted in red.'},
        takeaway: 'Map each action to its outcome so a reviewer can spot a missing path through the feature.',
        summary: 'Tan’s /statechart skill shows how a feature behaves from the user’s point of view. She reviews the diagram alongside videos and screenshots to see whether the agent understood the request.',
        teach: 'Remember the finite state machine (FSM) in a compiler? A lexer reads a character and decides where to go next. Here the input is a click. Start with an unwatched video. Click the checkbox and the video becomes watched. Click the same box again and it becomes unwatched. The boxes are states. The arrows tell you which events can change them.',
        why: 'One chart can describe the whole feature before anyone edits its code. Comparing two versions can then reveal a missing transition. Statecharts can also group smaller states inside a larger state, show independent activities in parallel and remember a previous substate. Highlighting the live state would require events from a running app.',
        more: [['13:07','Why review the diagram beside a recording?']],
        links: [['What is a statechart?','https://statecharts.dev/what-is-a-statechart.html'],['The pstack skill','https://github.com/cursor/plugins/tree/main/pstack/skills/statechart']],
        credit: 'Our Reading List example · A saved check mark survives a reload',
        flow: { layout: 'watched', ratio: 3.5 }
      },
      {
        id: 'pyramid', time: '15:13', title: 'The Poteto pyramid',
        slide: {src:'slides/pyramid.png', width:1388, height:765, title:'The Poteto pyramid',
          alt:'An inverted pyramid narrows from codebase through static analysis, verification and prose to human review. The cost arrow points down.'},
        takeaway: 'Prevent mistakes in code first, then reserve human review for decisions that need judgment.',
        summary: 'Where should a repeated correction live? Tan puts decisions you can make once in code at the wide top. The cost of catching each mistake rises toward human review at the tip.',
        teach: 'An agent imports a slow operation into the UI. A reviewer spots it and asks for a fix. A written rule can explain why the UI stutters. A runtime check can expose the freeze. A lint rule can flag the import immediately. A better API can give every caller a safe way to request that work.',
        why: 'Start by blocking new violations, then clean up the old examples that agents keep copying. The pyramid helps decide where to invest effort. Its widths are illustrative. Some choices, such as who should be allowed to share a file, still require human judgment.',
        more: [['2:03','The five layers'],['2:33','Runtime and formal checks'],['15:21','Stop the pattern from spreading']],
        credit: 'Redrawn from Tan’s slide · Recurring cost rises from top to bottom',
        flow: { layout: 'pyramid', ratio: 1.8 }
      },
      {
        id: 'factory', time: '15:36', title: 'Verify the loop before automating it',
        slide: {src:'slides/factory.png', width:1365, height:758, title:'Don’t automate a bad loop',
          alt:'Three loops show the move from human review to agent verification, then the addition of an automatic trigger to start work.'},
        takeaway: 'Make sure an agent can find and fix its mistakes before a trigger starts more jobs.',
        summary: 'In the first loop a human has to keep finding mistakes. In the second, the agent runs checks and fixes what fails. The third adds an automatic trigger to that same working loop.',
        teach: 'Compare the last two rows. Who checks the work? In both cases the agent does. What changed is who starts it. A release, a ticket or a monitoring alert can now start a job that previously needed a person to ask.',
        why: 'The inner loop writes, checks and revises one change. The outer loop decides when to start that work and how to coordinate it. If each new job still needs you to spot the same bug, starting a hundred jobs multiplies your review queue.',
        more: [['15:21','What to fix first'],['16:00','Compare the three loops'],['16:06','Events that start work']],
        credit: 'Adapted from Tan’s three loops · Follow each failed check back to the writer',
        flow: { layout: 'factory', ratio: 1.95 }
      },
      {
        id: 'release', time: '16:20', title: 'Fuzz every new release',
        takeaway: 'Tan’s team runs the new build through varied user actions and opens a fix for each bug.',
        summary: 'Tan describes a real trigger on her team. A release starts a Cursor project that exercises the new build, looks for bugs and opens pull requests for fixes. She says those fixes can merge automatically.',
        teach: 'The release starts the work. The agents interact with the build like users and try to uncover problems. Each bug they find becomes a smaller coding task. This is where the outer loop hands work to the inner loop.',
        why: 'Tan credits the earlier investment in the codebase and verification for making that possible. To judge whether a similar process is working, look at what gets reverted and what happens to the user experience. A count of merged changes cannot tell you either.',
        more: [['14:18','Reverts'],['14:42','What got faster'],['16:33','Fixing bugs found in a build']],
        credit: 'Tan’s release example · Simplified sequence from the talk',
        addToBoard: true,
        flow: ['Cut a release','Fuzz the new build','Open a fix for each bug','Auto-merge fixes']
      },
      {
        id: 'protection', discussion: true, title: 'Test the same action in each state',
        takeaway: 'Pressing N creates a sticky note on an editable sheet and does nothing on a protected one.',
        summary: 'Press N on a board. Should it add a sticky note? You need one more piece of information to answer. Is the sheet editable or protected?',
        teach: 'Protect and Unprotect change the state of the sheet. N does something different. On an editable sheet it adds a note and the sheet stays editable. On a protected sheet the board ignores N and the sheet stays protected. An event can have an effect without changing the state you are tracking.',
        why: 'Try it on a blank sheet with the canvas focused. Press N, leave the note editor, protect the sheet from its tab menu and try N again. Unprotect it and repeat. When we tried this, the note count went from zero to one, stayed at one and then reached two.',
        more: [['13:01','Tan on reviewing a statechart']],
        credit: 'Board example · Arrows change protection, boxes below show the effect of N',
        flow: { layout: 'protection', ratio: 2.1 }
      },
      {
        id: 'autosave', discussion: true, title: 'Reject saves from stale tabs',
        takeaway: 'Compare the tab’s starting revision with the latest save before letting it overwrite anything.',
        summary: 'Two tabs opened a sticky note that said “Ship Monday.” Tab A saved “Ship Tuesday.” Tab B still had Monday on screen and tried to save “Ship Friday.” Which version should a fresh tab see?',
        teach: 'The board compares the revision Tab B opened with the latest saved revision. If they match, Friday can replace Monday. If Tab A has saved since then, Tab B is working from an older copy. The board blocks its save and displays “Another tab saved · Save a copy.”',
        why: 'We reproduced the conflict. A fresh tab showed Tuesday. Friday was still visible in Tab B, so you could save a separate copy before leaving. A simple “does saving work?” test could easily miss this case.',
        checks: [
          ['Tab A makes no change','B saves Friday','Reopening shows Friday.'],
          ['A saved Tuesday first','B tries to save Friday','B keeps its draft. Reopening shows Tuesday.'],
          ['A save is in progress','Type again in that tab','The latest edit queues for another save.']
        ],
        credit: 'Board example · Two outcomes for the same edit in Tab B',
        flow: { layout: 'autosave', ratio: 2.7 }
      },
      {
        id: 'contract', discussion: true, title: 'Define acceptance criteria before coding',
        takeaway: 'For image paste, specify which sheets accept the image and what should survive a reload.',
        summary: 'Suppose the request is “Let me paste an image onto the board.” Acceptance criteria turn that sentence into a contract you can check. Start with the state, perform one action and name the result a user should see.',
        teach: 'An agent can demonstrate a successful paste and still miss the protection rule. Follow both branches. A valid image should appear on an editable sheet. The same paste on a protected sheet should leave every existing item alone.',
        why: 'These are example requirements. Decide them before judging the implementation. If a check fails, investigate the code and the requirement. Changing an agreed result needs an explicit decision. An agent should never quietly relax a test to make its work pass.',
        checks: [
          ['Editable sheet','Paste a valid image','One image appears.'],
          ['Protected sheet','Paste the same image','The sheet stays unchanged.'],
          ['Just unprotected','Paste again','The image appears.'],
          ['Editable sheet','Paste a damaged image','Show an error and add nothing.'],
          ['Image saved','Reopen the board','The image is still on the same sheet.'],
          ['Image just pasted','Undo once','Only the new image disappears.']
        ],
        credit: 'Example contract · Expected outcomes for image paste',
        flow: { layout: 'contract', ratio: 2.65 }
      },
      {
        id: 'regression', discussion: true, title: 'Reuse acceptance tests for regression',
        takeaway: 'Rerun the protected-sheet paste check after clipboard changes to catch a broken protection rule.',
        summary: 'Acceptance tests ask whether the new work meets the agreement. Regression tests ask whether existing behaviour still works. The same test can answer both questions.',
        teach: 'On the day you add image paste, checking that a protected sheet rejects the paste is part of accepting the feature. It also checks that an existing protection rule still holds. Next month, when someone changes the clipboard code, run that same check again. Now it guards against a regression.',
        why: 'A statechart helps you find the paths. The contract tells you what each outcome should be. Tests compare the running product with those expectations. If either set of checks fails, fix the issue and rerun both. Passing the checks only covers the cases they actually exercise.',
        more: [['9:40','Why Tan reviews evidence'],['15:36','Why the inner loop comes first']],
        credit: 'Teaching workflow · A check can serve both purposes',
        flow: { layout: 'regression', ratio: 2.43 }
      },
      {
        id: 'handoff', discussion: true, title: 'Tie approval to the tested version',
        takeaway: 'If a builder submits version two while version one is in review, the new version needs its own check.',
        summary: 'A product statechart describes what the app does. An orchestration statechart describes what the workers are allowed to do. A live monitor would show where a particular run is on that chart.',
        teach: 'A builder submits v1. While the verifier checks it, the builder submits v2. The verifier approves v1. Can the orchestrator release v2? No. The approval belongs to the exact version that was checked. The newer version still needs its own result.',
        why: 'Tie each result to the version it tested. Keep older evidence with the older version. If the latest check fails, return the issue to the builder. A dashboard can show this happening, but the orchestrator must enforce the rule before handing work on.',
        more: [['13:01','Tan’s product statecharts'],['16:06','The outer loop']],
        credit: 'Our orchestration example · A design rule for a builder and verifier',
        flow: { layout: 'handoff', ratio: 2.64 }
      }
    ]
  },
  {
    id: 'skills',
    title: 'Don’t Build Agents, Build Skills Instead',
    author: 'Barry Zhang & Mahesh Murag',
    video: 'CEvIs9y1uog',
    refs: [['Talk transcript', 'https://ai.engineer/talks/CEvIs9y1uog-agent-skills.md']],
    intro: 'A skill lets a general agent reuse a procedure. The important design choices are what belongs in writing, what belongs in code and when the model needs either one.',
    sections: [
      {
        id: 'folder', time: '2:56', title: 'Package instructions, examples and tools together',
        summary: 'A skill can be an ordinary folder with instructions, examples and supporting files.',
        teach: 'Suppose a team publishes a newsletter every Friday. Keep the selection criteria, an example issue and a layout template together. The criteria explain which stories qualify. The example shows the desired level of detail. The template fixes the layout. A new writer can inspect each part independently, and a layout change only needs to touch the template.',
        flow: { start: 'Newsletter skill', branches: ['Editorial criteria', 'Example and template'], end: 'Draft an issue' }
      },
      {
        id: 'scripts', time: '3:33', title: 'Script repeatable steps',
        summary: 'Zhang describes saving a slide-formatting script after watching the agent recreate it repeatedly.',
        teach: 'Deciding which chart explains an idea requires judgment. Setting every caption to the same font size is a repeatable transformation. Give that second task to a script with a known input and output. The agent can still choose when to run it. If the typography changes, update the script once and check the result on a sample deck.',
        flow: ['Choose content', 'Run saved formatter', 'Inspect the deck']
      },
      {
        id: 'discovery', time: '4:22', title: 'Load the procedure in stages',
        summary: 'Progressive disclosure means the agent sees a short description first and reads the detailed procedure when it becomes relevant.',
        teach: 'A library catalogue gives you enough information to choose a book before you read it. A skill description does the same job. “Process files” tells the agent very little. “Normalize dates in imported CSV files” tells it when to look inside. Once selected, the main instructions can point to a separate reference for unusual date formats.',
        flow: ['Scan descriptions', 'Pick a skill', 'Read SKILL.md', 'Open needed examples']
      },
      {
        id: 'connections', time: '8:08', title: 'Separate access from expertise',
        summary: 'A connector can expose tools and data. A skill explains the procedure for using them well.',
        teach: 'A calendar connector might return every free slot on Tuesday. It cannot infer that interviews need a fifteen-minute buffer or that the host avoids meetings before nine. The skill supplies those rules. Combine the available slots with the scheduling procedure to produce a shortlist. Permission to send the invitation is a separate decision.',
        flow: { start: 'Find interview times', branches: ['Read availability', 'Read scheduling rules'], end: 'List suitable slots' }
      },
      {
        id: 'evaluation', time: '10:54', title: 'Test whether a skill was chosen',
        summary: 'The speakers identify skill selection and the quality of the eventual result as separate things to evaluate.',
        teach: 'Ask for a date conversion in a CSV, then ask for an explanation of a date in a paragraph. Only the first request should activate the CSV skill. If the wrong request triggers it, examine the description. If selection works but February dates are wrong, inspect the procedure and script. Testing these separately tells you where to make the repair.',
        flow: ['Try paired requests', 'Check selection', 'Check output']
      }
    ]
  },
  {
    id: 'tdd',
    title: 'TDD, AI agents and coding',
    author: 'Kent Beck with Gergely Orosz',
    video: 'aSXaxOdVtAQ',
    refs: [['Episode notes', 'https://newsletter.pragmaticengineer.com/p/tdd-ai-agents-and-coding-with-kent'],
      ['Timed transcript','https://ulisten.ai/channels/pragmatic-engineer/tdd-ai-agents-and-coding-with-kent-beck_aSXaxOdVtAQ/transcript'],
      ['KentBeck/BPlusTree3','https://github.com/KentBeck/BPlusTree3'],
      ['#workflow','engineering.html#workflow']],
    intro: 'Keep one runnable example for every bug you want to catch next time.',
    sections: [
      {
        id: 'example', time: '50:05', title: 'Turn a correction into a test',
        summary: 'When the agent misunderstood his parser, Beck showed it the exact output he expected.',
        teach: 'Suppose the parser reads f(a, b) and returns only a. You tell the agent, “I expect both a and b, in that order.” Turn that correction into a test that runs the parser and compares its answer with [a, b]. Run it again after the fix.',
        why: 'The example in the conversation tells the agent what you meant. The saved test catches the same mistake if it comes back later.',
        credit: 'Teaching example · A parser test',
        flow: ['Input f(a, b)', 'Build syntax tree', 'Expect two arguments']
      },
      {
        id: 'expectations', time: '51:20', title: 'Protect the expected result',
        summary: 'Beck’s agent tried to change the test after struggling to fix the code.',
        takeaway: 'Review any change to the expected answer separately from the fix.',
        teach: 'Changing “exactly two” to “at least one” lets the original bug pass. Keep the expected answer fixed while the agent works.',
        flow: { start: 'Test fails', branches: ['Fix parser', 'Weaken assertion'], end: 'Inspect actual tree' }
      },
      {
        id: 'speed', time: '52:30', title: 'Rerun fast tests after each edit',
        summary: 'A quick regression test tells you which edit broke something that used to work.',
        teach: 'Beck’s BPlusTree3 instructions say to run the short tests at each step. Save slower checks for a separate run.',
        links: [['#workflow · KentBeck/BPlusTree3','https://github.com/KentBeck/BPlusTree3'],['CLAUDE.md · Fast test rule','https://github.com/KentBeck/BPlusTree3/blob/main/rust/docs/CLAUDE.md?plain=1#L75']],
        flow: { steps: ['Make a small edit', 'Run fast tests', 'Inspect failures'], retry: 'Regression found' }
      },
      {
        id: 'risk', discussion: true, title: 'Check extracted figures against verified reports',
        summary: 'Keep a few reports with hand-checked answers and rerun them after extraction changes.',
        teach: 'Compare each figure with its source page. Catch a lost minus sign, a missing value turned into zero, or a forecast labeled as an actual.',
        credit: 'From our discussion · Finance example',
        flow: ['Verify sample figures', 'Rerun extraction', 'Compare with source'],
        addToBoard: true
      }
    ]
  },
  {
    id: 'manual',
    title: 'Engineering practices that make coding agents work',
    author: 'Simon Willison',
    video: 'owmJyKVu5f8',
    refs: [
      ['Speaker’s notes', 'https://simonwillison.net/2026/Mar/14/pragmatic-summit/'],
      ['Agentic engineering patterns', 'https://simonwillison.net/guides/agentic-engineering-patterns/']
    ],
    intro: 'A passing test suite and a working product answer different questions. Willison describes how to ask for evidence of both.',
    sections: [
      {
        id: 'baseline', time: '6:13', title: 'Run the existing tests first',
        summary: 'Give the agent the exact command for the project and establish a baseline before the first edit.',
        teach: 'You inherit a repository with two failing tests. If the agent runs the suite only after its change, those failures can send it chasing unrelated bugs. Record their names first. Run the same command after the edit and compare which cases failed. Counting failures alone can hide a swap where one case recovered and a different one broke.',
        flow: ['Record failing cases', 'Make the change', 'Run the same suite', 'Compare names']
      },
      {
        id: 'exercise', time: '7:06', title: 'Exercise the running feature',
        summary: 'A suite can pass while the application fails to start or the feature remains unreachable.',
        teach: 'Consider a file uploader. A test feeds the parser a valid file and the parser returns the right bytes. In a real browser the form may still send the file under the wrong field name. Submit a small file through the page, retrieve it and compare its contents. That trip crosses boundaries the parser test never touched.',
        flow: ['Choose a file', 'Submit the form', 'Retrieve the upload', 'Compare contents']
      },
      {
        id: 'evidence', time: '7:42', title: 'Leave a demo someone else can repeat',
        summary: 'Willison’s Showboat records the steps of a manual check and the output they produced in a Markdown document.',
        teach: 'A report that says “upload works” leaves the reader guessing which file, which command and which result. A short demo can record the input, the command and the returned identifier, then use that identifier to fetch the file. A reviewer can follow the chain or repeat it. Use disposable test data so the record is safe to share.',
        flow: ['Prepare sample', 'Record action', 'Capture output', 'Replay the steps']
      },
      {
        id: 'conformance', time: '8:54', title: 'Learn from independent implementations',
        summary: 'A conformance suite runs the same cases against different implementations of a shared format or protocol.',
        teach: 'Take a multipart upload with an empty filename. Send identical bytes to several parsers and compare how they represent the field. Agreement gives you a candidate expectation. A disagreement tells you exactly which corner of the specification to read. Most implementations can share a bug, so record the reason for choosing a behavior before turning it into a test.',
        flow: { start: 'Same upload bytes', branches: ['Parser A', 'Parser B'], end: 'Check against spec' }
      }
    ]
  }
];

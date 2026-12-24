window.vibeLesson = {
  id: 'vibe',
  title: '10 Commandments for Vibe Coding',
  author: 'CS Dojo · YK',
  video: '-Xmf8WEpW8Y',
  refs: [['YK’s written version', 'https://agenticcoding.substack.com/p/the-10-commandments-for-vibe-coding']],
  intro: 'YK’s ten rules and bonus idea, grouped into six decisions. The examples follow a calendar app so you can see how one early assumption affects the rest of the design.',
  sections: [
    {
      id: 'expertise', time: '1:16', title: 'Recognize when you’re the beginner',
      summary: 'Experience in one field can leave you unprepared to judge a convincing answer in another.',
      teach: 'You might have years of frontend experience and still be new to calendar arithmetic. Before delegating a recurring meeting feature, ask what happens to a weekly 9 a.m. meeting when the clocks change. If you can’t predict the answer, ask for two dated examples and check them yourself. Now you have a way to judge the proposed implementation, even if both versions look equally tidy.',
      flow: ['Find a blind spot', 'Ask for examples', 'Check the answer']
    },
    {
      id: 'slice', time: '2:22', title: 'Build one piece you can test',
      more: [['3:22', 'Tests']],
      summary: 'A small, observable behavior gives you a useful place to start testing.',
      teach: 'Start with a calendar that renders two events from a tiny file. Give one event the same start time as the other and check that both titles appear. You can inspect the result without a network connection or an account. Once that works, connect the live feed. If an event disappears, replay the original file to narrow the search to rendering or data retrieval.',
      flow: ['Two sample events', 'Render the calendar', 'Check both titles', 'Connect the feed']
    },
    {
      id: 'structure', time: '5:15', title: 'Split files by responsibility',
      more: [['5:38', 'Code organization']],
      summary: 'YK’s 400-line suggestion came from experience with earlier models. Treat it as a prompt to inspect the design.',
      teach: 'Imagine a file that loads appointments, calculates recurring dates and draws calendar cells. Splitting it at line 400 might put half the date logic in each file. Instead, give one module responsibility for expanding a meeting into occurrences. Anyone investigating the next daylight-saving bug can find the rule and its tests together. The practical test is how many places they must understand to make that change.',
      flow: ['Meeting rule', 'Calculate dates', 'Render occurrences']
    },
    {
      id: 'architecture', time: '6:08', title: 'Spend time on decisions that spread',
      more: [['6:47', 'Architecture']],
      summary: 'When implementation gets faster, a mistaken design choice can reach many callers before anyone notices.',
      teach: 'Compare a fixed interval of 168 hours with a recurring Monday meeting at 9 a.m. in London. Across a daylight-saving transition those schedules can differ by an hour. Which promise did the organizer make? Settle that before generating the editor, notifications and sync logic. An example spanning the clock change costs little to discuss now and can save a later migration of every stored meeting.',
      flow: {start: 'Weekly meeting', branches: ['Every 168 hours', 'Monday at 9 local'], end: 'Compare clock change'}
    },
    {
      id: 'context', time: '7:32', title: 'Give the agent enough evidence to decide',
      more: [['8:20', 'Keeping context focused']],
      summary: 'Choose the smallest set of facts that distinguishes the correct behavior from a plausible mistake.',
      teach: 'Suppose the calendar shows a 9 a.m. meeting at 10 a.m. after the clocks change. Give the agent the expected time, the two dates and a way to reproduce the problem. Ask it to inspect the time the calendar calculated before the screen displayed it.',
      why: 'If the calculation returns 9 a.m. and the screen shows 10 a.m., investigate the display. If the calculation already returns 10 a.m., check the scheduling rule first. That single observation narrows the search. The calendar is our teaching example.',
      flow: ['Show the mismatch', 'Trace one value', 'Test a hypothesis', 'Follow the evidence']
    },
    {
      id: 'tools', time: '9:13', title: 'Let the agent run the experiment',
      more: [['10:05', 'Isolated development environments']],
      summary: 'An agent can inspect code, make a change and rerun a check once it has the tools and a suitable place to work.',
      teach: 'A recurrence rule says when an event repeats. “Every Monday at 9 a.m. in London” is one. In our example, give the agent a test calendar, schedule the meeting across a clock change and record the reminder times locally. Check whether both meetings still start at 9 a.m.',
      why: 'Try the same method on our tracker. Import Monday’s $90M and Friday’s $100M into a disposable copy. Ask for Wednesday. Seeing the actual answer helps the agent choose what to inspect next. Ryan’s just-in-time context concerns when to give guidance. This principle concerns how the agent gets evidence.',
      links: [['Just-in-time context','notes.html#harness/timing'],['On-demand research','notes.html#context/on-demand']],
      flow: {steps: ['Change the rule', 'Run in isolation', 'Inspect reminders'], retry: 'Wrong time'}
    }
  ]
};

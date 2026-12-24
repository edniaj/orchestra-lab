// Each section links directly to the relevant passage. The examples and
// diagram labels are original teaching material.
window.articleLessons = [
  {
    id: 'adoption',
    title: 'My AI Adoption Journey',
    author: 'Mitchell Hashimoto',
    url: 'https://mitchellh.com/writing/my-ai-adoption-journey',
    intro: 'Hashimoto learned where agents were useful by repeating work he already understood. His experiments reveal two practical decisions. What should you delegate, and which corrections are worth keeping?',
    sections: [
      {
        id: 'reproduce', title: 'Repeat a task with a known answer',
        url: 'https://mitchellh.com/writing/my-ai-adoption-journey#step-2-reproduce-your-own-work',
        summary: 'A problem you already solved gives you a reference point for judging an agent’s choices.',
        teach: 'Take a small bug you fixed last week. Start from the earlier revision and give the agent the original report. You know which input triggered the bug, so you can check the result even if the agent chose a different fix. Pay attention to where you had to intervene. A missing test command and an ambiguous requirement call for different improvements.',
        flow: { start: 'Same bug report', branches: ['Your earlier fix', 'Fresh agent attempt'], end: 'Replay the bug' }
      },
      {
        id: 'corrections', title: 'Decide where a correction belongs',
        url: 'https://mitchellh.com/writing/my-ai-adoption-journey#step-5-engineer-the-harness',
        summary: 'Short instructions can point to the right tool. A script can perform a repeated operation consistently.',
        teach: 'Suppose an agent keeps running every test to check a single package. If a fast command already exists, show the agent where to find it. If a developer has to select files, start dependencies and clear temporary state every time, consider putting those steps in one command. Try the task again from a clean checkout. Did the same interruption come back?',
        flow: { start: 'Repeated correction', branches: ['Point to a command', 'Automate the steps'], end: 'Repeat from scratch' }
      }
    ]
  },
  {
    id: 'evals',
    title: 'AI Evals FAQ',
    author: 'Hamel Husain & Shreya Shankar',
    url: 'https://hamel.dev/blog/posts/evals-faq/',
    intro: 'A disappointing answer tells you something failed. To choose a useful check, find where the response went wrong and whether the same mistake keeps happening.',
    sections: [
      {
        id: 'trace', title: 'Follow one request through the system',
        url: 'https://hamel.dev/blog/posts/evals-faq/#q-what-is-a-trace',
        summary: 'A trace connects the input, observable actions, tool results and final answer from one run.',
        teach: 'A travel assistant suggests a train that stopped running last year. Inspect the timetable query and the returned rows. If the tool sent back last year’s schedule, the first place to investigate is the data lookup. If the tool returned today’s schedule and the reply invented a departure, inspect the answer step. The same visible mistake can have two different causes.',
        flow: ['Travel request', 'Timetable query', 'Returned departures', 'Compare with reply']
      },
      {
        id: 'patterns', title: 'Find a repeated mistake before choosing a metric',
        url: 'https://hamel.dev/blog/posts/evals-faq/#q-whats-a-minimum-viable-evaluation-setup',
        summary: 'Start with a small sample of real outputs and have someone who understands the task describe what went wrong.',
        teach: 'Imagine reading twenty itinerary suggestions. Some include impossible connections, others are missing prices and one recommends an expensive detour. A single score would blur these together. Group the failures and choose one that matters. For connections, compare the arrival and departure times against the station’s minimum transfer time. That check now has a precise reason to exist.',
        flow: ['Inspect real outputs', 'Describe errors', 'Group similar cases', 'Test one failure']
      }
    ]
  },
  {
    id: 'history',
    title: 'Bitemporal History',
    author: 'Martin Fowler',
    url: 'https://martinfowler.com/articles/bitemporal-history.html',
    intro: 'A correction can change what we believe about the past. Bitemporal history lets us ask what happened and what someone could have known when they made a decision.',
    sections: [
      {
        id: 'two-clocks', title: 'Ask two questions about time',
        url: 'https://martinfowler.com/articles/bitemporal-history.html#TheTwoDimensions',
        summary: 'Effective time says when a fact applies. Record time says when it entered the system.',
        teach: 'A gym raises its monthly fee from $40 to $45 starting May 1. The billing system receives the update on May 10. Ask about the May 5 fee using records available on May 6 and you get $40. Ask about that same day using records available on May 11 and you get $45. The date of service stayed fixed. Only the knowledge available to the query changed.',
        flow: { start: 'Fee for May 5', branches: ['May 6 records · $40', 'May 11 records · $45'], end: 'Explain the change' }
      },
      {
        id: 'revision', title: 'Keep the history of corrections',
        url: 'https://martinfowler.com/articles/bitemporal-history.html#Append-onlyHistory',
        summary: 'Append a new account of the past while preserving the earlier record that informed a decision.',
        teach: 'On May 14 the gym learns the increase really took effect on May 8. The current answer for May 5 returns to $40. If the system overwrites the previous update, nobody can explain why a statement printed on May 11 charged $45. Keeping the sequence of updates lets you reconstruct that statement and calculate the adjustment separately.',
        flow: ['Original fee · $40', 'May 10 update · $45', 'May 14 revision · $40']
      }
    ]
  },
  {
    id: 'pipelines',
    title: 'Data Processing Pipelines',
    author: 'Google SRE Workbook',
    url: 'https://sre.google/workbook/data-processing/',
    intro: 'A pipeline can finish every scheduled job while delivering stale or incorrect data. Start by defining what a person at the receiving end should be able to trust.',
    sections: [
      {
        id: 'freshness', title: 'Measure freshness and correctness separately',
        url: 'https://sre.google/workbook/data-processing/#data-freshness',
        summary: 'Freshness measures how current the data is. Correctness asks whether the values mean what they should.',
        teach: 'A weather display updates every minute. At noon it shows a temperature measured at 9 a.m. The page refresh works, but the reading is stale. A second display shows a current reading of 68°F labeled as 68°C. For the first problem, compare the observation time to the clock. For the second, pass a known temperature through the conversion and inspect its units.',
        flow: { start: 'Displayed reading', branches: ['Check sample age', 'Check value and unit'], end: 'Report both results' }
      },
      {
        id: 'end-to-end', title: 'Measure the whole journey',
        url: 'https://sre.google/workbook/data-processing/#end-to-end-measurement',
        summary: 'Local timings can miss the wait between stages or a problem that appears only when their outputs meet.',
        teach: 'A sensor records a sample at noon. Collection takes two seconds and rendering takes one. Between them the sample waits nine minutes in a queue. The two processing timers add up to three seconds, yet the viewer waited over nine minutes. Track one sample from observation to display, then inspect the stage timings to locate the delay.',
        flow: ['Observe at noon', 'Collect · 2 s', 'Wait · 9 min', 'Render · 1 s']
      }
    ]
  },
  {
    id: 'batches',
    title: 'Working in small batches',
    author: 'DORA',
    url: 'https://dora.dev/capabilities/working-in-small-batches/',
    intro: 'The useful size of a change depends on how soon someone can test it and give feedback that affects the next decision.',
    sections: [
      {
        id: 'slice', title: 'Find a small piece someone can use',
        url: 'https://dora.dev/capabilities/working-in-small-batches/#how-to-work-in-small-batches',
        summary: 'Choose a small behavior with a clear result that can be tested on its own.',
        teach: 'Suppose a calendar needs export support for several formats. You could build a common formatting framework first. Another starting point is to export one event as a calendar file and import it into a second app. That immediately exposes questions about time zones, missing titles and recurrence. The answers can change the design before you invest in more formats.',
        flow: ['Choose one event', 'Export one format', 'Import elsewhere', 'Check the event']
      },
      {
        id: 'feedback', title: 'Keep the feedback cycle small too',
        url: 'https://dora.dev/capabilities/working-in-small-batches/#common-pitfalls-with-working-in-small-batches',
        summary: 'Small changes lose much of their advantage when they wait in a large queue for review or testing.',
        teach: 'Imagine a team delivers five export formats in five small patches. Review begins only after the fifth patch. A reviewer spots a time zone mistake in the first one, and the team has already copied it four times. Check the first format while the next is still a sketch. That lets feedback change an upcoming decision instead of creating four repairs.',
        flow: { steps: ['Build one slice', 'Get feedback', 'Revise the plan'], retry: 'Next slice' }
      }
    ]
  }
];

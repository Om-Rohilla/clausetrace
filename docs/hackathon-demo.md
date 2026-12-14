# ClauseTrace · What breaks if we delete one clause?

Open the [live demo](https://sen-finally-over-lyric.trycloudflare.com/overview.html). Use Northstar × Finch, a fictional NDA. The public link is temporary. Keep the host awake. A local copy starts at `http://127.0.0.1:8030/overview.html` after [setup](../README.md#run-locally).

## Technical walkthrough · 3 minutes 40 seconds

### 0:00–0:13 · Open sample review

> I’m Om Rohilla. A customer wants me to promise we’ll delete every copy of their data when the deal ends. I’m going to try making that promise in ClauseTrace.

### 0:13–0:31 · Select Sections 2, 6 and 7

> Section two sounds like a yes, until you get to “subject to section six.” Finch can keep one encrypted archive for statutory recordkeeping. Section seven says confidentiality continues for that copy. So I wouldn’t send that promise yet.

### 0:31–0:48 · Compare passages

> These lists start with the same search. On the left, similarity missed the exception. On the right, following links in HydraDB brought section six into the three passages Qwen read. Section seven dropped out. I show it separately for the reviewer.

### 0:48–1:08 · What changes without Section 6?

> The customer asks us to strike section six. Look what breaks. Section two still points to it. So does section seven. But why is section three here? I never touched it. Section seven connects the archive to the confidentiality rule in section three. That’s the part I’d want someone to check.

### 1:08–1:28 · How HydraDB traced this edit

> SelfGraph runs my extractor on each version. I query HydraDB and follow the links in either direction in Python. Five links before, one after. A text scan finds the broken references. The stored path brings section three back for review.

### 1:28–1:41 · Preview reference edits, then select Section 7

> Now the references are gone. Read the new section seven. We’ve taken out the words limiting confidentiality to the archived copy. Did we mean to do that?

### 1:41–1:56 · Run check on copy

> I’ll run the same claim on the revised copy. The original contradicts the promise. The revision supports it. Each version has its own fingerprint. That change in the answer still leaves a question about scope.

### 1:56–2:18 · Prepare counsel note and open the download

> I’m flagging this for counsel. Can we drop the archive exception? Which duties should survive? Here’s the file I just downloaded. It includes my question, the source wording and both document fingerprints. The reviewer can trace each link back to the words that triggered it.

### 2:18–2:29 · Citation checks in engine.py

> The model once gave me a whole passage instead of a citation ID. I now verify IDs and source text. Interpretation can still fail.

### 2:29–2:51 · Evaluation, graph win and loss, evidence

> I tested seventeen claims on each of 123 agreements. Same Qwen 2.5 3B model, same passage budget. The graph got sixteen more answers right. It helped 37 times and hurt 21. Here it missed a notice requirement. Evidence retrieval improved a little. Citation recall slipped.

### 2:51–3:00 · Replay the saved predictions

> Make verify checks the counts. We gained about three quarters of a percentage point. The interval reaches zero.

### 3:00–3:12 · Separate development check

> Our 9B demo reader scored 106 against 105 on eight development agreements. Most of that improvement came from changing the reader.

### 3:12–3:31 · Proposed buying test

> I’d pilot twenty NDAs privately with legal operations. I’d measure missed exceptions, citation quality and time to an accepted note. At ninety-nine dollars a month and sixty dollars an hour, break-even takes about five minutes saved per agreement.

### 3:31–3:40 · Return to the sample

> That’s a hypothesis. Try deleting section six yourself, follow the links, and check the predictions in the public repo.

## Separate launch take · 42 seconds

| Time | Screen | Suggested words |
| --- | --- | --- |
| 0:00–0:08 | Open Northstar, click Section 2 | A customer asks if every copy of their data will be deleted. This line sounds like a yes. |
| 0:08–0:16 | Section 6 | But look at “subject to section six.” One encrypted archive can stay for statutory recordkeeping. |
| 0:16–0:21 | Section 7 | And that copy still has to stay confidential. |
| 0:21–0:32 | Counsel note, flag and download | ClauseTrace follows those links with HydraDB. Here’s what I’d ask counsel. Which law requires the archive, and how long can we keep it? |
| 0:32–0:37 | Downloaded note | The question and the exact wording travel together. |
| 0:37–0:42 | Overview | Try the sample. See what breaks when you remove that exception. |

## Evidence and fallbacks

- [Actual revision export](revision.md) · [Graph trace and control](impact.md) · [Extractor and query](../graph.py) · [Persistence check](proof.md) · [Citation verifier](../engine.py)
- [Official results](../benchmark/REPORT.md) · [Separate reader study](reader-study.md) · [Proposed pilot](pilot.md)
- For a live retake, describe the actual labels. If the service fails, identify the [saved example](https://sen-finally-over-lyric.trycloudflare.com/example.html) as a recorded response. It covers the original finding only.
- Use your own face and voice for the technical presentation. Check the current organizer requirements before sharing either video.

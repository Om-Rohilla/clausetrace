# ClauseTrace demo

Start at the [overview](https://sen-finally-over-lyric.trycloudflare.com/overview.html) in a clean tab. Use a desktop window and keep the lower left of the paper clear for your camera. Record your own screen, face and voice. Use fictional text throughout. The public URL is temporary. Keep the host awake and confirm the link before sharing.

## Opening · 15 seconds

Select **Open sample review**. Point to Section 2, then select Section 6.

> A customer wants us to promise that every copy will be deleted. I’d like to say yes. But there’s a line in the records section I’d want our lawyer to see first.

## Walkthrough · 60 to 90 seconds

**First 20 seconds** — Select the deletion rule, the records exception and then the continuing duty. Return to the finding on a phone.

> Section 2 says to delete the copies, subject to Section 6. Finch can keep one encrypted archive for statutory recordkeeping. That last row is a follow-up for me. The model cited the first two sections. I can also check the original wording.

**Next 20 seconds** — Open **Compare passages**. Point to both lists, then the direction of the stored link. Close the comparison.

> The similarity search missed the exception. SelfGraph extracted the reference. HydraDB let me follow it back to the records clause before Qwen read the passages. With only three slots, the continuing duty dropped out. I bring that back separately for a human to check.

**Next 15 seconds** — Choose **What changes without Section 6?** Show the proposed removals, then **Run check**. Read the two actual results. Return to Northstar using the agreement selector.

> I can test an edit without changing the original. I’ve also removed the references that would point to a missing section. Here are the two versions and the evidence for each.

**Final 15 seconds** — Open **Counsel note**, flag the finding and type the question. Download Markdown and open the file.

> Which law requires this copy, and when can we destroy it? That’s the question I’d take to counsel. The note includes the quotes and the document fingerprint. Nothing gets emailed automatically.

If a verdict differs from rehearsal, describe the actual result. Never claim a change if the two reads agree. If a conflict needs review, show that warning.

## Research caveat

Open [Evaluation](https://sen-finally-over-lyric.trycloudflare.com/evaluation.html). For a longer technical recording show the [extractor and query](../graph.py), [reconnection proof](proof.md), and run `make verify`.

> On 2,091 claims, the graph got 16 more answers right. It helped 37 times and hurt 21 times. The interval reaches zero. The official run used Qwen 2.5 3B. The 77.94% number comes from a separate 9B development check on only eight agreements. A person still has to verify the contract.

## Backup

Open the [recorded fictional example](https://sen-finally-over-lyric.trycloudflare.com/example.html) before recording and keep it in a separate tab. If inference fails, show the failure and say “I’m switching to a saved Northstar response.” Show the recorded citations and [sample export](example.md). If the tunnel expires, use the local server at `http://127.0.0.1:8030/overview.html` and identify it as local. Do not claim the backup is live.

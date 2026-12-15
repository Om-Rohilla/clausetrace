# A deletion promise, from first check to counsel

[Download the captioned tour · 65 seconds](https://github.com/Om-Rohilla/clausetrace/releases/download/v1.0.0/ClauseTrace-demo.mp4) · [Try the fictional case](https://disciplines-immigration-cassette-isaac.trycloudflare.com/overview.html) · [Read the exported note](revision.md)

The tour uses an edited screen capture of Northstar × Finch. The captions carry the explanation without audio. The screenshots and export below are available even when the temporary demo host is offline.

## 0:00 · Can we promise to delete every copy?

Section 2 says the recipient must delete every copy when the deal ends, subject to Section 6. That exception allows one encrypted archive for statutory recordkeeping. Compare the two retrieval lists. Following a link brought Section 6 into the three passages read by Qwen. Section 7 is shown separately for the reviewer.

![Section 6 and its exception in the agreement reader](workspace.png)

## 0:20 · Delete the exception

Sections 2 and 7 both refer to the missing section. A search for the missing number finds those warnings.

![The deletion preview flags the references in Sections 2 and 7](missing.png)

Why check Section 3 as well? In the original agreement, Section 7 tied the duty in Section 3 to the copy allowed by Section 6. The trace follows both links. Open **How HydraDB traced this edit** to inspect five original links and one remaining draft link. [Repeat the experiment with one link removed](impact.md#test-the-dependency).

![The original Section 7 points to both Section 6 and Section 3](indirect.png)

## 0:40 · Read the proposed fix

The proposed edit removes “for any copy kept under Section 6” from Section 7. That might broaden the duty. A new check on this copy changes the deletion finding from **Contradicted** to **Supported**. The question about confidentiality remains open.

## 0:50 · Send a precise question to counsel

> Can we drop the archive exception? Which duties should survive?

The [downloaded Markdown](revision.md) includes the wording, both fingerprints and the links behind the review. The original agreement remains available.

## 1:00 · Check the evidence behind the product

The last screen shows a separate [ContractNLI evaluation](../benchmark/REPORT.md). Graph expansion improved 37 answers and worsened 21 across 2,091 paired claims. The interval for the net accuracy difference includes zero. The evaluation does not score contract edits.

[Reader controls and additional checks](guide.md) · [Architecture](architecture.md) · [Local setup](../README.md#run-locally)

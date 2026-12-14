"""Record the actual demo in Chromium. Only the caption and pointer are overlays."""

from pathlib import Path
import subprocess, time
from playwright.sync_api import sync_playwright

out = Path("output/playwright")
out.mkdir(parents=True, exist_ok=True)
size = {"width": 1440, "height": 1000}
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport=size, record_video_dir=out, record_video_size=size
    )
    page = ctx.new_page()
    start = time.monotonic()
    page.goto("http://127.0.0.1:8030")
    page.locator(".limit").wait_for()
    page.evaluate("""()=>{
      document.querySelector('main').style.height='calc(100dvh - 218px)';
      document.querySelector('#toast').style.bottom='114px';
      const line=document.body.appendChild(document.createElement('div'));
      line.id='subtitle';
      Object.assign(line.style,{background:'#10293c',color:'white',height:'92px',fontSize:'32px',fontWeight:'500',display:'grid',placeItems:'center',letterSpacing:'-.5px'});
      const pointer=document.body.appendChild(document.createElement('div'));
      pointer.id='pointer';
      Object.assign(pointer.style,{zIndex:'100',position:'fixed',pointerEvents:'none',left:'-40px',top:'400px',background:'#344ed5',border:'4px solid white',width:'24px',height:'24px',borderRadius:'50%',boxShadow:'0 0 0 7px #334ed230',transition:'all 500ms ease-in-out'})
    }""")

    def caption(s):
        page.locator("#subtitle").evaluate("(n,t)=>n.textContent=t", s)

    def hold(seconds):
        time.sleep(seconds)

    def point(selector, click=True):
        target = page.locator(selector).first
        target.scroll_into_view_if_needed()
        b = target.bounding_box()
        page.locator("#pointer").evaluate(
            """(n,b)=>{
           n.style.left=b.x+b.width*.88-12+'px';
           n.style.top=b.y+b.height*.48-12+'px'
        }""",
            b,
        )
        hold(0.62)
        if click:
            target.click()

    trim = time.monotonic() - start
    caption("Can we promise the customer that every copy will be deleted?")
    hold(4.3)
    caption("Section 2 says delete every copy. Then it points to section 6.")
    point(".quote")
    hold(5.2)
    caption("One encrypted archive can stay, solely for statutory records.")
    point(".limit")
    hold(5.4)
    caption("The confidentiality duty still applies to that copy.")
    point(".quote:nth-of-type(3)")
    hold(4.6)
    caption("Flag the exception and ask counsel how to qualify the promise.")
    page.locator("#note").evaluate(
        "n=>n.scrollIntoView({block:'center',behavior:'smooth'})"
    )
    hold(0.9)
    point("#flag")
    hold(4.5)
    caption("Send the exact words, source ranges and document fingerprint.")
    point("#export", False)
    with page.expect_download() as dl:
        page.locator("#export").click()
    dl.value.save_as(out / "launch-handoff.md")
    assert "EXCEPTION_TO" in (out / "launch-handoff.md").read_text()
    hold(4.1)
    caption("ClauseTrace   /   Review the exception before you reply.")
    hold(3.3)
    video = page.video
    ctx.close()
    video.save_as(out / "launch-raw.webm")
    browser.close()
subprocess.run(
    [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        str(trim + 0.15),
        "-i",
        str(out / "launch-raw.webm"),
        "-an",
        "-codec:v",
        "libx264",
        "-crf",
        "17",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out / "ClauseTrace.mp4"),
    ],
    check=True,
)

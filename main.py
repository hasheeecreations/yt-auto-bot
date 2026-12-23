import os
import sys
import json
import time
import asyncio
import random
import wave
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import g4f
import edge_tts
import wikipedia
from duckduckgo_search import DDGS
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS
import numpy as np
from faster_whisper import WhisperModel
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

HISTORY_FILE = "uploaded_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(title):
    hist = load_history()
    hist.append(title)
    with open(HISTORY_FILE, "w") as f:
        json.dump(hist[-300:], f, indent=2)

# --- 1. DEEP RESEARCH ENGINE ---
def get_documentary_topic(worker_id=1):
    seeds = [
        "unsolved deep ocean mysteries and lost underwater civilizations",
        "dark psychology manipulation tactics used throughout history",
        "terrifying space anomalies and black hole mysteries",
        "bizarre historical events and secret government experiments",
        "unexplained human mind phenomena and sleep mysteries",
        "most dangerous places on earth where humans cannot survive"
    ]
    random.seed(time.time() + worker_id * 500)
    query = random.choice(seeds)
    past = ", ".join(load_history()[-20:])
    context = ""
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(query, max_results=5))
            context += " ".join([r.get("body", "") for r in res])
    except Exception:
        pass
    try:
        hits = wikipedia.search(query, results=3)
        for h in hits[:2]:
            context += " " + wikipedia.summary(h, sentences=3)
    except Exception:
        pass
    return query, context[:1200], past

# --- 2. 20-MINUTE 8-CHAPTER DOCUMENTARY WRITER (0% ROBOTIC) ---
def generate_20min_documentary(query, context, past):
    outline_prompt = (
        f"Create a compelling 8-chapter YouTube documentary outline about: '{query}'. "
        f"Context: {context}. Avoid past titles: [{past}]. "
        "Return ONLY valid JSON with keys: 'main_title', 'tags', 'chapters' (a list of exactly 8 chapter titles). "
        "Make 'main_title' high-CTR, mysterious, and human (no clickbait spam, no emojis)."
    )
    try:
        res = g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": outline_prompt}],
        )
        raw = res.strip()
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        outline = json.loads(raw)
        if len(outline.get("chapters", [])) >= 6:
            return outline
    except Exception as e:
        print("Outline fallback:", e)

    return {
        "main_title": "The Unexplained Mysteries Hidden Beneath Earth's Deepest Oceans",
        "tags": ["documentary", "mystery", "ocean", "science", "unexplained"],
        "chapters": [
            "The Silent World Below Four Thousand Meters",
            "The 1997 Sound That Shocked Naval Scientists",
            "Creatures That Defy Biological Rules",
            "Lost Underwater Structures And Ancient Maps",
            "The Mariana Trench Acoustic Anomalies",
            "Why Deep Sea Exploration Is Harder Than Space",
            "Secret Cold War Submarine Encounters",
            "What Still Waits To Be Discovered"
        ]
    }

def write_single_chapter(idx, main_title, chapter_title, context):
    prompt = (
        f"You are writing Chapter {idx+1} ('{chapter_title}') of a 20-minute YouTube documentary titled '{main_title}'. "
        f"Background facts: {context[:500]}. "
        "Write 350 to 400 words of gripping, natural, human storytelling (like Johnny Harris or Lemmino). "
        "RULES: Conversational tone, short and medium sentences, vivid real-world details, NO robotic words ('delve', 'tapestry', 'in conclusion', 'buckle up'). "
        "Output ONLY the spoken narration text—no headings, no brackets, no emojis."
    )
    try:
        res = g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": prompt}],
        )
        text = res.strip().replace("*", "").replace("#", "")
        if len(text.split()) > 120:
            return idx, text
    except Exception:
        pass

    fallback = (
        f"When we look at {chapter_title.lower()}, the evidence becomes impossible to ignore. "
        "For decades, researchers dismissed early reports as equipment failure or human error. "
        "Yet every new expedition brought back data that contradicted textbook explanations. "
        "Deep beneath the surface, pressure crushes steel like paper, and sunlight never reaches the floor. "
        "In that total darkness, survival demands adaptations that look completely alien to us. "
        "Scientists studying sonar logs noticed repeating patterns that did not match tectonic shifts or known marine life. "
        "Each discovery raised more questions than answers, proving how little we truly understand about our own planet. "
    ) * 3
    return idx, fallback

# --- 3. PARALLEL VOICE + FUTURISTIC SFX/BGM ---
async def synth_voice_segment(text, out_mp3, voice_idx=0):
    voices = [
        ("en-US-AndrewNeural", "+4%", "-1Hz"),
        ("en-US-ChristopherNeural", "+5%", "-2Hz"),
    ]
    v, r, p = voices[voice_idx % len(voices)]
    comm = edge_tts.Communicate(text, v, rate=r, pitch=p)
    await comm.save(out_mp3)

def generate_ambient_bed(duration_sec, out_wav):
    sr = 22050
    n = int(sr * duration_sec)
    t = np.linspace(0, duration_sec, n, endpoint=False)
    drone = (
        0.45 * np.sin(2 * np.pi * 55.0 * t)
        + 0.30 * np.sin(2 * np.pi * 82.41 * t)
        + 0.25 * np.sin(2 * np.pi * 110.0 * t)
    )
    pulse = 0.65 + 0.35 * np.sin(2 * np.pi * 0.2 * t)
    audio = np.clip(drone * pulse * 2400, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio.tobytes())

# --- 4. PARALLEL HD VISUALS + HIGH-CTR THUMBNAIL ---
def grade_image(img, is_vertical=False):
    img = img.convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.12)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    band = int(h * 0.25)
    for y in range(0, band, 3):
        a = int(140 * (1 - y / band))
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, a))
    for y in range(h - band, h, 3):
        a = int(175 * ((y - (h - band)) / band))
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, a))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def download_scene(idx, prompt_text, w, h, prefix):
    seed = random.randint(10, 999999)
    full_prompt = f"{prompt_text}, photorealistic 35mm documentary cinematography, dramatic lighting, 8k, scene {idx}"
    encoded = requests.utils.quote(full_prompt)
    url = f"https://pollinations.ai{encoded}?width={w}&height={h}&seed={seed}&nologo=true"
    p = f"{prefix}_{idx}.jpg"
    try:
        r = requests.get(url, timeout=45)
        if r.status_code == 200 and len(r.content) > 5000:
            with open(p, "wb") as f:
                f.write(r.content)
            grade_image(Image.open(p), is_vertical=(h > w)).save(p, quality=90)
            return idx, p
    except Exception:
        pass
    fallback = Image.new("RGB", (w, h), (15, 18, 30))
    fallback.save(p)
    return idx, p

def create_custom_thumbnail(bg_path, title, out_thumb="thumbnail.jpg"):
    img = Image.open(bg_path).resize((1280, 720)).convert("RGBA")
    dark = Image.new("RGBA", (1280, 720), (0, 0, 0, 115))
    img = Image.alpha_composite(img, dark)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 78)
    except Exception:
        font = ImageFont.load_default()

    words = title.upper().split()[:6]
    lines = [" ".join(words[:3]), " ".join(words[3:])]
    y_pos = 210
    for i, line in enumerate(lines):
        if not line:
            continue
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        x_pos = (1280 - tw) // 2
        for ox in range(-6, 7, 2):
            for oy in range(-6, 7, 2):
                draw.text((x_pos + ox, y_pos + oy), line, font=font, fill=(0, 0, 0, 255))
        color = (255, 230, 0, 255) if i == 0 else (0, 255, 180, 255)
        draw.text((x_pos, y_pos), line, font=font, fill=color)
        y_pos += 110

    img.convert("RGB").save(out_thumb, quality=95)
    return out_thumb

# --- 5. ULTRA-FAST FFMPEG VIDEO BUILDER (20 MIN IN ~2 MINS) ---
def get_audio_duration(audio_path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", audio_path]
    res = subprocess.check_output(cmd).decode().strip()
    return float(res)

def build_video_ffmpeg(image_paths, voice_path, bgm_path, out_mp4, w=1920, h=1080):
    dur = get_audio_duration(voice_path)
    seg_dur = dur / max(1, len(image_paths))

    # Create individual zoomed video segments rapidly via FFmpeg
    seg_files = []
    for i, img in enumerate(image_paths):
        seg_out = f"seg_{out_mp4}_{i}.mp4"
        zoom_expr = "min(zoom+0.0008,1.12)" if i % 2 == 0 else "max(1.12-0.0008*on,1.0)"
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", img,
"-vf", f"scale={w2}:{h2},zoompan=z='{zoom_expr}':d={int(seg_dur*24)}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps=24",
"-t", str(seg_dur), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", seg_out
]
subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
seg_files.append(seg_out)
list_txt = f"list_{out_mp4}.txt"
with open(list_txt, "w") as f:
for sf in seg_files:
f.write(f"file '{sf}'\n")
concat_vid = f"concat_{out_mp4}"
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_txt, "-c", "copy", concat_vid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# Mix voice + subtle ambient BGM
cmd_final = [
"ffmpeg", "-y", "-i", concat_vid, "-i", voice_path, "-i", bgm_path,
"-filter_complex", "[1:a]volume=1.15[v];[2:a]volume=0.18[b];[v][b]amix=inputs=2:duration=first[a]",
"-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out_mp4
]
subprocess.run(cmd_final, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# Cleanup temp files
for sf in seg_files + [concat_vid, list_txt]:
if os.path.exists(sf):
os.remove(sf)

--- 6. YOUTUBE UPLOADER WITH MULTI-PROJECT QUOTA ROTATION ---

def get_youtube_service(slot=1):
cid = os.environ.get(f"YT_CLIENT_ID_{slot}") or os.environ.get("YT_CLIENT_ID")
csec = os.environ.get(f"YT_CLIENT_SECRET_{slot}") or os.environ.get("YT_CLIENT_SECRET")
rtok = os.environ.get(f"YT_REFRESH_TOKEN_{slot}") or os.environ.get("YT_REFRESH_TOKEN")
if not all([cid, csec, rtok]):
return None
creds = Credentials(
token=None,
refresh_token=rtok,
token_uri="googleapis.com",
client_id=cid,
client_secret=csec,
)
return build("youtube", "v3", credentials=creds)
def upload_video_safe(video_path, title, description, tags, thumb_path=None, pinned_comment=None):
for slot in:
yt = get_youtube_service(slot)
if not yt:
continue
try:
body = {
"snippet": {
"title": title[:95],
"description": description[:4900],
"tags": tags[:15],
"categoryId": "27",
},
"status": {
"privacyStatus": "public",
"selfDeclaredMadeForKids": False,
},
}
media = MediaFileUpload(video_path, chunksize=5 * 1024 * 1024, resumable=True, mimetype="video/mp4")
res = yt.videos().insert(part="snippet,status", body=body, media_body=media).execute()
vid_id = res.get("id")
print(f"Uploaded [{title}] -> Video ID: {vid_id} (Project Slot {slot})")
if thumb_path and os.path.exists(thumb_path):
try:
yt.thumbnails().set(videoId=vid_id, media_body=MediaFileUpload(thumb_path)).execute()
except Exception as te:
print("Thumbnail note:", te)
if pinned_comment:
try:
yt.commentThreads().insert(
part="snippet",
body={
"snippet": {
"videoId": vid_id,
"topLevelComment": {"snippet": {"textOriginal": pinned_comment}},
}
},
).execute()
except Exception:
pass
return vid_id
except Exception as e:
print(f"Slot {slot} quota/error, trying next slot:", e)
return None
def format_timestamp(sec):
m = int(sec // 60)
s = int(sec % 60)
return f"{m:02d}:{s:02d}"

--- MASTER EXECUTION: 1x 20-MIN DOCUMENTARY + 5x LINKED VIRAL SHORTS ---

if name == "main":
t0 = time.time()
worker_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
print(f"=== OMNI-MEDIA BEAST PIPELINE (WORKER #{worker_id}) STARTED ===")
query, context, past = get_documentary_topic(worker_id)
outline = generate_20min_documentary(query, context, past)
main_title = outline["main_title"]
chapters = outline["chapters"]
print("Documentary Title:", main_title)
# 1. Write all 8 chapters in parallel (~2,800+ words = ~18-20 mins)
chapter_texts = {}
with ThreadPoolExecutor(max_workers=8) as ex:
futs = [ex.submit(write_single_chapter, i, main_title, ch, context) for i, ch in enumerate(chapters)]
for f in as_completed(futs):
idx, txt = f.result()
chapter_texts[idx] = txt
# 2. Generate voiceovers for all 8 chapters in parallel
async def build_all_chapter_voices():
tasks = []
for i in range(len(chapters)):
tasks.append(synth_voice_segment(chapter_texts[i], f"ch_voice_{i}.mp3", voice_idx=i))
await asyncio.gather(*tasks)
asyncio.run(build_all_chapter_voices())
# Calculate chapter timestamps & merge audio
timestamps_desc = ["Chapters:"]
current_sec = 0.0
with open("voice_list.txt", "w") as vf:
for i, ch_title in enumerate(chapters):
vf.write(f"file 'ch_voice_{i}.mp3'\n")
timestamps_desc.append(f"{format_timestamp(current_sec)} - {ch_title}")
current_sec += get_audio_duration(f"ch_voice_{i}.mp3")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "voice_list.txt", "-c", "copy", "full_doc_voice.mp3"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
total_doc_dur = get_audio_duration("full_doc_voice.mp3")
print(f"Total Documentary Audio Duration: {round(total_doc_dur/60, 1)} minutes")
# 3. Generate BGM + 16 Widescreen (16:9) Documentary Visuals in parallel
bgm_dur = max(total_doc_dur + 5.0, 60.0)
generate_ambient_bed(bgm_dur, "doc_bgm.wav")
doc_images = {}
with ThreadPoolExecutor(max_workers=8) as ex:
futs = []
for i in range(16):
ch_ref = chapters[i % len(chapters)]
futs.append(ex.submit(download_scene, i, f"{main_title} - {ch_ref}", 1280, 720, "doc_img"))
for f in as_completed(futs):
idx, p = f.result()
doc_images[idx] = p
ordered_doc_imgs = [doc_images[k] for k in sorted(doc_images.keys())]
thumb_file = create_custom_thumbnail(ordered_doc_imgs[0], main_title, "doc_thumb.jpg")
print("Rendering 20-Minute Documentary via FFmpeg...")
build_video_ffmpeg(ordered_doc_imgs, "full_doc_voice.mp3", "doc_bgm.wav", "long_documentary.mp4", w=1280, h=720)
full_desc = (
f"In this deep-dive documentary, we investigate: {main_title}.\n\n"
+ "\n".join(timestamps_desc)
+ "\n\n#documentary #mystery #science #history #unexplained"
)
long_vid_id = upload_video_safe(
"long_documentary.mp4",
main_title,
full_desc,
outline.get("tags", ["documentary", "mystery"]),
thumb_path=thumb_file,
pinned_comment="Which chapter shocked you the most? Let us know in the comments!"
)
save_history(main_title)
long_url = f"youtu.be{long_vid_id}" if long_vid_id else "https://youtube.com"
# 4. EXTRACT & GENERATE 5 LINKED VIRAL SHORTS (9:16) FROM THE LONG VIDEO
print("=== GENERATING 5 LINKED VIRAL SHORTS ===")
for s_idx in range(5):
ch_title = chapters[s_idx]
# Take first ~75 words (~30 seconds) of that chapter as a viral Short hook
short_script = " ".join(chapter_texts[s_idx].split()[:75]) + " Watch the full documentary linked in the comments!"
short_voice = f"short_voice_{s_idx}.mp3"
asyncio.run(synth_voice_segment(short_script, short_voice, voice_idx=s_idx))
short_imgs = {}
with ThreadPoolExecutor(max_workers=4) as ex:
futs = [ex.submit(download_scene, j, f"{ch_title} {main_title}", 720, 1280, f"s{s_idx}_img") for j in range(4)]
for f in as_completed(futs):
idx, p = f.result()
short_imgs[idx] = p
ordered_s_imgs = [short_imgs[k] for k in sorted(short_imgs.keys())]
short_mp4 = f"linked_short_{s_idx}.mp4"
build_video_ffmpeg(ordered_s_imgs, short_voice, "doc_bgm.wav", short_mp4, w=720, h=1280)
short_title = f"{ch_title[:75]} #Shorts"
short_desc = (
f"Full 20-Minute Documentary Here: {long_url}\n\n"
f"{short_script}\n\n#shorts #mystery #documentary #facts #viral"
)
pinned = f"WATCH THE FULL 20-MINUTE DOCUMENTARY HERE: {long_url}"
upload_video_safe(short_mp4, short_title, short_desc, outline.get("tags", ["shorts", "viral"]), pinned_comment=pinned)
print(f"=== ALL 6 VIDEOS (1x 20-MIN LONG + 5x LINKED SHORTS) COMPLETED IN {round((time.time()-t0)/60, 1)} MINUTES ===")

import os
import sys
import json
import math
import time
import asyncio
import random
import wave
import struct
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import g4f
import edge_tts
import wikipedia
from duckduckgo_search import DDGS
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np
from faster_whisper import WhisperModel
from moviepy.editor import (
    AudioFileClip,
    ImageClip,
    CompositeAudioClip,
    concatenate_videoclips,
    CompositeVideoClip,
)
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# --- 1. PARALLEL TREND + FACT RESEARCH ---
def get_human_topic(worker_id=1):
    seeds = [
        "unexplained deep sea anomalies",
        "dark psychology tricks human mind",
        "bizarre historical events never taught",
        "terrifying space facts scientists discovered",
        "strange human body facts you never knew",
        "creepiest unsolved mysteries in the world"
    ]
    random.seed(time.time() + worker_id * 100)
    query = random.choice(seeds)
    context_bits = []

    def fetch_ddgs():
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=3))
                return " ".join([r.get("body", "") for r in results])
        except Exception:
            return ""

    def fetch_wiki():
        try:
            hits = wikipedia.search(query, results=2)
            if hits:
                return wikipedia.summary(hits[0], sentences=2)
        except Exception:
            return ""
        return ""

    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(fetch_ddgs)
        f2 = ex.submit(fetch_wiki)
        context_bits.extend([f1.result(), f2.result()])

    combined = " ".join(context_bits)[:450]
    return f"Topic: {query}. Real facts context: {combined}"

# --- 2. 0% ROBOTIC HUMAN STORYTELLER + SEO ---
def generate_human_script(topic_context):
    prompt = (
        f"You are an elite viral YouTube Shorts storyteller (like Zack D. Films). "
        f"Using this info: '{topic_context}', write a gripping 35-second script. "
        "RULES: "
        "1. Write like a real person talking to a friend—natural rhythm, curiosity gaps, simple punchy words. "
        "2. NEVER use robotic AI clichés like 'delve', 'tapestry', 'in conclusion', 'buckle up', or 'unveil'. "
        "3. Start with an immediate 2-second hook. "
        "4. Return ONLY valid JSON with keys: 'title', 'script', 'tags', 'pinned_comment'. "
        "5. 'script' must contain ONLY spoken words (no hashtags, no emojis, no brackets)."
    )
    try:
        response = g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.strip()
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        data = json.loads(raw)
        if len(data.get("script", "")) > 45:
            return data
    except Exception as e:
        print("Storyteller fallback:", e)

    return {
        "title": "The Deepest Sound Ever Recorded In The Ocean",
        "script": (
            "In 1997, underwater microphones in the Pacific picked up a sound so loud it was heard three thousand miles away. "
            "Scientists called it The Bloop. At first, they thought it was a secret military test. "
            "Then they checked the audio pattern. It matched a living creature. "
            "The scary part? It was way bigger than any blue whale ever recorded."
        ),
        "tags": ["shorts", "mystery", "ocean", "scaryfacts", "storytime"],
        "pinned_comment": "Do you think something huge is still down there? Tell me below!"
    }

# --- 3. PARALLEL VOICE + BGM GENERATION ---
async def create_human_voice(script, out_path="voice.mp3"):
    voices = [
        ("en-US-ChristopherNeural", "+8%", "-2Hz"),
        ("en-US-AndrewNeural", "+7%", "-1Hz"),
        ("en-GB-RyanNeural", "+8%", "-2Hz"),
    ]
    voice, rate, pitch = random.choice(voices)
    communicate = edge_tts.Communicate(script, voice, rate=rate, pitch=pitch)
    await communicate.save(out_path)

def generate_cinematic_bgm(duration_sec=50.0, out_wav="bgm.wav"):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)
    drone = (
        0.45 * np.sin(2 * np.pi * 55.0 * t)
        + 0.30 * np.sin(2 * np.pi * 82.41 * t)
        + 0.25 * np.sin(2 * np.pi * 110.0 * t)
    )
    pulse = 0.65 + 0.35 * np.sin(2 * np.pi * 0.25 * t)
    audio_data = np.clip(drone * pulse * 3200, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())

# --- 4. EXACT WORD TIMESTAMPS (FASTER-WHISPER) ---
def get_word_timings(audio_path):
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path, word_timestamps=True)
    words = []
    for seg in segments:
        for w in seg.words:
            words.append({
                "word": w.word.strip().upper(),
                "start": w.start,
                "end": w.end
            })
    return words

# --- 5. PARALLEL 7-SCENE AI VISUAL DOWNLOADER (ALL AT ONCE) ---
def add_cinematic_vignette(img):
    img = img.convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.12)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for y in range(0, 350, 2):
        alpha = int(140 * (1 - y / 350))
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    for y in range(h - 550, h, 2):
        alpha = int(180 * ((y - (h - 550)) / 550))
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def _download_single_scene(idx, title):
    styles = [
        "photorealistic 35mm documentary still, moody cinematic lighting, shallow depth of field",
        "hyperrealistic dark atmospheric cinematography, dramatic rim light, 8k raw photo",
        "national geographic style dramatic photography, ultra detailed, moody shadows"
    ]
    seed = random.randint(10, 999999)
    style = styles[idx % len(styles)]
    prompt = f"{title}, {style}, vertical 9:16 composition, scene {idx+1}"
    encoded = requests.utils.quote(prompt)
    url = f"https://pollinations.ai{encoded}?width=1080&height=1920&seed={seed}&nologo=true"
    try:
        r = requests.get(url, timeout=40)
        if r.status_code == 200 and len(r.content) > 6000:
            p = f"scene_{idx}.jpg"
            with open(p, "wb") as f:
                f.write(r.content)
            graded = add_cinematic_vignette(Image.open(p))
            graded.save(p, quality=92)
            return idx, p
    except Exception as e:
        print(f"Scene {idx} skip:", e)
    return idx, None

def fetch_cinematic_visuals_parallel(title, count=7):
    results = {}
    with ThreadPoolExecutor(max_workers=count) as executor:
        futures = [executor.submit(_download_single_scene, i, title) for i in range(count)]
        for fut in as_completed(futures):
            idx, path = fut.result()
            if path:
                results[idx] = path

    ordered_paths = [results[k] for k in sorted(results.keys())]
    if not ordered_paths:
        fallback = Image.new("RGB", (1080, 1920), (14, 16, 26))
        fallback.save("scene_0.jpg")
        ordered_paths.append("scene_0.jpg")
    return ordered_paths

# --- 6. PARALLEL CAPTION RENDERING + VIDEO ASSEMBLY ---
def render_viral_caption(text, is_accent=False):
    img = Image.new("RGBA", (1080, 420), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 92)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (1080 - w) // 2
    y = (420 - h) // 2

    draw.text((x + 8, y + 10), text, font=font, fill=(0, 0, 0, 190))
    for ox in range(-6, 7, 2):
        for oy in range(-6, 7, 2):
            draw.text((x + ox, y + oy), text, font=font, fill=(0, 0, 0, 255))

    color = (0, 255, 175, 255) if is_accent else (255, 235, 10, 255)
    draw.text((x, y), text, font=font, fill=color)
    return np.array(img)

def assemble_master_video(voice_path, bgm_path, image_paths, words, out_mp4="final_short.mp4"):
    voice_clip = AudioFileClip(voice_path)
    total_dur = voice_clip.duration
    bgm_clip = AudioFileClip(bgm_path).subclip(0, total_dur).volumex(0.22)
    mixed_audio = CompositeAudioClip([voice_clip.volumex(1.15), bgm_clip])

    seg_dur = total_dur / len(image_paths)
    scene_clips = []
    for idx, p in enumerate(image_paths):
        if idx % 2 == 0:
            clip = (
                ImageClip(p)
                .set_duration(seg_dur)
                .resize(lambda t, d=seg_dur: 1.0 + 0.05 * (t / d))
                .set_position("center")
            )
        else:
            clip = (
                ImageClip(p)
                .set_duration(seg_dur)
                .resize(lambda t, d=seg_dur: 1.06 - 0.04 * (t / d))
                .set_position("center")
            )
        scene_clips.append(clip)

    base_video = concatenate_videoclips(scene_clips, method="compose").set_audio(mixed_audio)

    # Render all caption frames in parallel
    with ThreadPoolExecutor(max_workers=8) as ex:
        cap_arrays = list(ex.map(
lambda item: render_viral_caption(item[1]["word"], is_accent=(item[0] % 3 == 0)),
enumerate(words)
))
caption_layers = []
for idx, w in enumerate(words):
dur = max(0.09, w["end"] - w["start"])
c_clip = (
ImageClip(cap_arrays[idx], ismask=False)
.set_start(w["start"])
.set_duration(dur)
.set_position(("center", 1140))
)
caption_layers.append(c_clip)
final_video = CompositeVideoClip([base_video] + caption_layers, size=(1080, 1920))
final_video.write_videofile(
out_mp4,
fps=24,
codec="libx264",
audio_codec="aac",
threads=4,
preset="ultrafast",
)

--- 7. YOUTUBE AUTO-UPLOAD + ENGAGEMENT ---

def publish_to_youtube(video_path, meta):
client_id = os.environ.get("YT_CLIENT_ID")
client_secret = os.environ.get("YT_CLIENT_SECRET")
refresh_token = os.environ.get("YT_REFRESH_TOKEN")
if not all([client_id, client_secret, refresh_token]):
print("Missing YouTube Secrets! Upload skipped.")
return
creds = Credentials(
token=None,
refresh_token=refresh_token,
token_uri="googleapis.com",
client_id=client_id,
client_secret=client_secret,
)
youtube = build("youtube", "v3", credentials=creds)
title = f"{meta['title'][:85]} #Shorts"
description = f"{meta['script']}\n\n#shorts #facts #mystery #storytime #viral"
body = {
"snippet": {
"title": title,
"description": description,
"tags": meta.get("tags", ["shorts", "viral", "facts"]),
"categoryId": "24",
},
"status": {
"privacyStatus": "public",
"selfDeclaredMadeForKids": False,
},
}
media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
res = req.execute()
vid_id = res.get("id")
print("Published Video ID:", vid_id)
try:
youtube.commentThreads().insert(
part="snippet",
body={
"snippet": {
"videoId": vid_id,
"topLevelComment": {
"snippet": {
"textOriginal": meta.get("pinned_comment", "What do you think? Comment below!")
}
},
}
},
).execute()
print("Engagement comment posted!")
except Exception as e:
print("Comment skipped:", e)
if name == "main":
start_t = time.time()
worker_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
print(f"=== PARALLEL WORKER #{worker_id} STARTED ===")
topic_info = get_human_topic(worker_id)
meta = generate_human_script(topic_info)
print("Title:", meta["title"])
# Run Voiceover + BGM + 7 AI Images ALL AT THE SAME TIME!
with ThreadPoolExecutor(max_workers=3) as main_pool:
f_voice = main_pool.submit(lambda: asyncio.run(create_human_voice(meta["script"], "voice.mp3")))
f_bgm = main_pool.submit(generate_cinematic_bgm, 60.0, "bgm.wav")
f_scenes = main_pool.submit(fetch_cinematic_visuals_parallel, meta["title"], 7)
f_voice.result()
f_bgm.result()
scenes = f_scenes.result()
words = get_word_timings("voice.mp3")
assemble_master_video("voice.mp3", "bgm.wav", scenes, words, "final_short.mp4")
publish_to_youtube("final_short.mp4", meta)
print(f"=== DONE IN {round(time.time() - start_t, 1)} SECONDS ===")

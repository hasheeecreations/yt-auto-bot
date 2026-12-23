import os
import json
import asyncio
import random
import requests
import g4f
import edge_tts
from duckduckgo_search import DDGS
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np
from faster_whisper import WhisperModel
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips, CompositeVideoClip
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# --- BOT 1: LIVE TREND HUNTER (DUCKDUCKGO) ---
def fetch_trending_topic():
    niches = [
        "unsolved deep ocean mysteries 2026",
        "dark psychology facts human behavior",
        "mind blowing space discoveries NASA",
        "creepy historical facts rarely told"
    ]
    base_query = random.choice(niches)
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(base_query, max_results=3))
            if results:
                snippet = results[0].get("body", base_query)
                return f"{base_query} - context: {snippet[:200]}"
    except Exception as e:
        print("Trend Bot fallback:", e)
    return base_query

# --- BOT 2 & 10: VIRAL SCRIPT + SEO METADATA ENGINE (G4F) ---
def generate_script_and_seo(topic_context):
    prompt = (
        f"Based on this topic: '{topic_context}', create a viral 40-second YouTube Shorts script and SEO metadata. "
        "Return ONLY valid JSON with keys: 'title', 'script', 'tags', 'pinned_comment'. "
        "Rules for 'script': Start with an insane 3-second hook, short punchy sentences, NO emojis, NO hashtags, NO scene labels. "
        "Rules for 'title': Clickbaity under 70 chars. "
        "Rules for 'pinned_comment': A curiosity question to boost comments."
    )
    try:
        response = g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": prompt}],
        )
        clean_json = response.strip()
        if "```json" in clean_json:
            clean_json = clean_json.split("```json")[1].split("```")[0].strip()
        elif "```" in clean_json:
            clean_json = clean_json.split("```")[1].split("```")[0].strip()
        data = json.loads(clean_json)
        if len(data.get("script", "")) > 40:
            return data
    except Exception as e:
        print("Script/SEO Bot fallback triggered:", e)

    return {
        "title": "The Deepest Sound Ever Recorded In The Ocean",
        "script": (
            "Over eighty percent of our ocean is still completely unexplored. "
            "In 1997, underwater microphones picked up a sound called The Bloop. "
            "It was louder than a blue whale and heard three thousand miles away. "
            "Scientists still cannot fully explain what made it."
        ),
        "tags": ["shorts", "ocean", "mystery", "scaryfacts", "viral"],
        "pinned_comment": "What do you think is hiding at the bottom of the ocean? Comment below!"
    }

# --- BOT 3: NEURAL VOICEOVER (EDGE-TTS) ---
async def generate_voice(text, output_audio="voice.mp3"):
    voices = ["en-US-ChristopherNeural", "en-US-EricNeural", "en-GB-RyanNeural"]
    chosen_voice = random.choice(voices)
    communicate = edge_tts.Communicate(text, chosen_voice, rate="+8%", pitch="-2Hz")
    await communicate.save(output_audio)

# --- BOT 4: EXACT WORD TIMESTAMPS (FASTER-WHISPER) ---
def get_word_timestamps(audio_path):
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path, word_timestamps=True)
    words = []
    for segment in segments:
        for word in segment.words:
            words.append({
                "word": word.word.strip().upper(),
                "start": word.start,
                "end": word.end
            })
    return words

# --- BOT 5 & 6: MULTI-SCENE AI VISUALS + COLOR GRADING ---
def download_visuals(title, count=6):
    image_paths = []
    for i in range(count):
        seed = random.randint(1, 999999)
        prompt = f"cinematic dark moody hyperrealistic scene about {title}, vertical 9:16, 8k resolution, dramatic shadows, scene {i}"
        url = f"https://pollinations.ai{requests.utils.quote(prompt)}?width=1080&height=1920&seed={seed}&nologo=true"
        try:
            r = requests.get(url, timeout=35)
            if r.status_code == 200 and len(r.content) > 5000:
                path = f"bg_{i}.jpg"
                with open(path, "wb") as f:
                    f.write(r.content)
                # Contrast boost via Pillow
                img = Image.open(path).convert("RGB")
                img = ImageEnhance.Contrast(img).enhance(1.15)
                img.save(path)
                image_paths.append(path)
        except Exception as e:
            print(f"Visual {i} retry/skip:", e)

    if not image_paths:
        img = Image.new("RGB", (1080, 1920), color=(12, 14, 24))
        img.save("bg_0.jpg")
        image_paths.append("bg_0.jpg")
    return image_paths

# --- BOT 8 & 9: VIRAL CAPTION & THUMBNAIL ENGINE ---
def create_caption_image(text, highlight=False):
    img = Image.new("RGBA", (1080, 400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 88)
    except:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (1080 - w) // 2
    y = (400 - h) // 2

    for adj_x in range(-7, 8):
        for adj_y in range(-7, 8):
            draw.text((x + adj_x, y + adj_y), text, font=font, fill=(0, 0, 0, 255))

    fill_color = (0, 255, 170, 255) if highlight else (255, 230, 0, 255)
    draw.text((x, y), text, font=font, fill=fill_color)
    return np.array(img)

def build_video(audio_path, image_paths, words, output_video="final_short.mp4"):
    audio = AudioFileClip(audio_path)
    total_duration = audio.duration
    clip_duration = total_duration / len(image_paths)

    bg_clips = []
    for idx, img_path in enumerate(image_paths):
        zoom_speed = 0.045 if idx % 2 == 0 else 0.035
        clip = (
            ImageClip(img_path)
            .set_duration(clip_duration)
            .resize(lambda t, zs=zoom_speed: 1.0 + zs * t)
            .set_position("center")
        )
        bg_clips.append(clip)

    base_video = concatenate_videoclips(bg_clips, method="compose").set_audio(audio)

    caption_clips = []
    for idx, w in enumerate(words):
        dur = max(0.1, w["end"] - w["start"])
        cap_arr = create_caption_image(w["word"], highlight=(idx % 4 == 0))
        cap_clip = (
            ImageClip(cap_arr, ismask=False)
            .set_start(w["start"])
            .set_duration(dur)
            .set_position(("center", 1120))
        )
        caption_clips.append(cap_clip)

    final = CompositeVideoClip([base_video] + caption_clips, size=(1080, 1920))
    final.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac", threads=4, preset="ultrafast")

# --- BOT 11 & 12: YOUTUBE AUTO-UPLOAD + AUTO-COMMENT ENGAGEMENT ---
def upload_and_engage(video_path, meta):
    client_id = os.environ.get("YT_CLIENT_ID")
    client_secret = os.environ.get("YT_CLIENT_SECRET")
    refresh_token = os.environ.get("YT_REFRESH_TOKEN")

    if not all([client_id, client_secret, refresh_token]):
        print("YouTube Secrets missing! Skipping upload.")
        return

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://googleapis.com",
        client_id=client_id,
        client_secret=client_secret,
    )

    youtube = build("youtube", "v3", credentials=creds)
    title = f"{meta['title'][:85]} #Shorts"
    description = f"{meta['script']}\n\n#shorts #facts #viral #psychology #mystery"

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": meta.get("tags", ["shorts", "viral", "facts"]),
            "categoryId": "24"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response.get("id")
    print("Successfully Uploaded Video ID:", video_id)

    # Auto-post first engagement comment
    try:
        youtube.commentThreads().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "topLevelComment": {
                        "snippet": {
                            "textOriginal": meta.get("pinned_comment", "What do you think? Comment below!")
                        }
                    }
                }
            }
        ).execute()
        print("Engagement comment posted!")
    except Exception as e:
        print("Comment skipped (normal if channel needs comment scope):", e)

if __name__ == "__main__":
    print("[1/6] Trend Hunter Bot searching viral topics...")
    topic_data = fetch_trending_topic()

    print("[2/6] Script & SEO Bot writing high-retention script...")
    meta = generate_script_and_seo(topic_data)
    print("Title:", meta["title"])

    print("[3/6] Neural Voice Bot generating audio...")
    asyncio.run(generate_voice(meta["script"]))

    print("[4/6] Whisper Bot syncing exact word timestamps...")
    words = get_word_timestamps("voice.mp3")

    print("[5/6] Visual & Editor Bots rendering 1080x1920 Short...")
    images = download_visuals(meta["title"], count=6)
    build_video("voice.mp3", images, words)

    print("[6/6] Upload & Engagement Bots publishing to YouTube...")
    upload_and_engage("final_short.mp4", meta)

import os
import asyncio
import random
import requests
import g4f
import edge_tts
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from faster_whisper import WhisperModel
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips, CompositeVideoClip
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# --- 1. VIRAL SCRIPT GENERATION (100% FREE VIA G4F) ---
def generate_script():
    topics = [
        "scary deep ocean facts that will give you chills",
        "dark psychology tricks people use without you noticing",
        "mind-blowing space facts that sound fake",
        "creepy historical mysteries never solved"
    ]
    chosen_topic = random.choice(topics)
    prompt = (
        f"Write a viral 40-second YouTube Shorts script about: {chosen_topic}. "
        "Start with an insane 3-second hook. Use short, punchy sentences. "
        "Do NOT include hashtags, emojis, scene directions, or intro/outro labels. "
        "Output ONLY the spoken words."
    )
    try:
        response = g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": prompt}],
        )
        script = response.strip().replace("*", "").replace("#", "")
        if len(script) > 50:
            return script, chosen_topic
    except Exception as e:
        print("G4F fallback triggered:", e)

    fallback = (
        "Did you know that over eighty percent of our ocean is still completely unexplored? "
        "In 1997, scientists recorded a sound in the deep Pacific called The Bloop. "
        "It was louder than a blue whale and heard three thousand miles away. "
        "What if something massive is still sleeping down there?"
    )
    return fallback, "Scary Deep Ocean Facts"

# --- 2. HUMAN-LIKE VOICEOVER (EDGE-TTS FREE) ---
async def generate_voice(text, output_audio="voice.mp3"):
    communicate = edge_tts.Communicate(text, "en-US-ChristopherNeural", rate="+8%", pitch="-2Hz")
    await communicate.save(output_audio)

# --- 3. WORD-LEVEL TIMESTAMPS (FASTER-WHISPER) ---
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

# --- 4. FREE AI VISUALS (POLLINATIONS.AI - NO KEY NEEDED) ---
def download_visuals(topic, count=5):
    image_paths = []
    for i in range(count):
        seed = random.randint(1, 999999)
        prompt = f"cinematic dark moody hyperrealistic scene of {topic}, vertical 9:16, 8k, dramatic lighting, variation {i}"
        url = f"https://pollinations.ai{requests.utils.quote(prompt)}?width=1080&height=1920&seed={seed}&nologo=true"
        try:
            r = requests.get(url, timeout=30)
            if r.status_code == 200:
                path = f"bg_{i}.jpg"
                with open(path, "wb") as f:
                    f.write(r.content)
                image_paths.append(path)
        except Exception as e:
            print(f"Image {i} error:", e)
    
    # Fallback dark image if network fails
    if not image_paths:
        img = Image.new("RGB", (1080, 1920), color=(15, 15, 25))
        img.save("bg_0.jpg")
        image_paths.append("bg_0.jpg")
    return image_paths

# --- 5. VIRAL CAPTION FRAME GENERATOR ---
def create_caption_image(text):
    img = Image.new("RGBA", (1080, 400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 85)
    except:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (1080 - w) // 2
    y = (400 - h) // 2

    # Thick black outline
    for adj_x in range(-6, 7):
        for adj_y in range(-6, 7):
            draw.text((x + adj_x, y + adj_y), text, font=font, fill=(0, 0, 0, 255))
    # Bright viral yellow text
    draw.text((x, y), text, font=font, fill=(255, 230, 0, 255))
    return np.array(img)

# --- 6. ASSEMBLE VIDEO WITH ZOOM & CAPTIONS ---
def build_video(audio_path, image_paths, words, output_video="final_short.mp4"):
    audio = AudioFileClip(audio_path)
    total_duration = audio.duration
    clip_duration = total_duration / len(image_paths)

    bg_clips = []
    for img_path in image_paths:
        clip = (
            ImageClip(img_path)
            .set_duration(clip_duration)
            .resize(lambda t: 1.0 + 0.04 * t)  # Smooth viral zoom-in
            .set_position("center")
        )
        bg_clips.append(clip)

    base_video = concatenate_videoclips(bg_clips, method="compose").set_audio(audio)

    caption_clips = []
    for w in words:
        dur = max(0.1, w["end"] - w["start"])
        cap_arr = create_caption_image(w["word"])
        cap_clip = (
            ImageClip(cap_arr, ismask=False)
            .set_start(w["start"])
            .set_duration(dur)
            .set_position(("center", 1150))
        )
        caption_clips.append(cap_clip)

    final = CompositeVideoClip([base_video] + caption_clips, size=(1080, 1920))
    final.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac", threads=4, preset="ultrafast")

# --- 7. AUTO-UPLOAD TO YOUTUBE ---
def upload_to_youtube(video_path, title, description):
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
    body = {
        "snippet": {
            "title": f"{title[:85]} #Shorts",
            "description": f"{description}\n\n#shorts #facts #viral #mystery",
            "tags": ["shorts", "facts", "viral", "scary", "psychology"],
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
    print("Uploaded Video ID:", response.get("id"))

if __name__ == "__main__":
    print("1. Generating viral script...")
    script, topic = generate_script()
    print("Script:", script)

    print("2. Creating voiceover...")
    asyncio.run(generate_voice(script))

    print("3. Extracting exact word timestamps...")
    words = get_word_timestamps("voice.mp3")

    print("4. Downloading AI visuals...")
    images = download_visuals(topic, count=5)

    print("5. Rendering viral Short...")
    build_video("voice.mp3", images, words)

    print("6. Uploading to YouTube...")
    upload_to_youtube("final_short.mp4", topic.title(), script)
    url = f"https://pollinations.ai{requests.utils.quote(prompt)}?width=1080&height=1920&seed={seed}&nologo=true"
token_uri="https://googleapis.com",


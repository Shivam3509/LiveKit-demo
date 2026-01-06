import asyncio
import numpy as np
import whisper
import pyttsx3
import soundfile as sf
from dotenv import load_dotenv

from livekit.agents import JobContext, WorkerOptions, cli, AudioStream
from livekit import rtc

load_dotenv()

stt_model = whisper.load_model("base")

tts = pyttsx3.init()
tts.setProperty("rate", 165)

SAMPLE_RATE = 16000

async def entrypoint(ctx: JobContext):
    print("🤖 Agent starting")
    await ctx.connect()
    print("🤖 Agent connected")

    audio_source = rtc.AudioSource(
        sample_rate=SAMPLE_RATE,
        num_channels=1,
    )

    audio_track = rtc.LocalAudioTrack.create_audio_track(
        "ai-voice",
        audio_source,
    )
    await ctx.room.local_participant.publish_track(audio_track)
    print("🔊 Bot audio published")

    @ctx.room.on("track_subscribed")
    async def on_track(track, publication, participant):
        if track.kind != rtc.TrackKind.KIND_AUDIO:
            return

        print(f"🎧 Listening to {participant.identity}")
        stream = AudioStream(track)
        buffer = []

        async for frame in stream:
            buffer.append(frame.data)

            if len(buffer) < 80:
                continue

            raw = b"".join(buffer)
            buffer.clear()

            audio = (
                np.frombuffer(raw, dtype=np.int16)
                .astype(np.float32) / 32768.0
            )

            text = stt_model.transcribe(audio, fp16=False)["text"].strip()
            if not text:
                continue

            print("👤 User:", text)

            reply = f"You said {text}"
            tts.save_to_file(reply, "reply.wav")
            tts.runAndWait()

            data, sr = sf.read("reply.wav", dtype="int16")

            frame = rtc.AudioFrame(
                data=data.tobytes(),
                sample_rate=sr,
                num_channels=1,
                samples_per_channel=len(data),
            )

            await audio_source.capture_frame(frame)

    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(entrypoint_fnc=entrypoint)
    )

import time
import json
from flask import Flask, request, jsonify
from queue import Queue
from threading import Thread
import gi
import atexit
from tts_stream import TTSPipe

gi.require_version('Gst', '1.0')
from gi.repository import Gst

app = Flask(__name__)

# Initialize GStreamer
Gst.init(None)

# TTS pipe instance
tts_pipe = TTSPipe()

# Queue to hold audio data for playback
audio_queue = Queue()

# Worker thread pool for TTS processing
NUM_WORKERS = 5
tts_queue = Queue()

# Set up GStreamer pipeline for audio playback
def start_gstreamer():
    # Create a GStreamer pipeline with an appsrc to accept queued audio

    #  #TODO pactl list short sinks
    pipeline = Gst.parse_launch(
        "appsrc name=appsrc ! audioconvert ! audioresample ! queue ! pulsesink"
    )
    appsrc = pipeline.get_by_name("appsrc")
    
    # Configure appsrc for live streaming
    appsrc.set_property("format", Gst.Format.TIME)
    appsrc.set_property("is-live", True)
    appsrc.set_property("block", True)
    appsrc.set_property("caps", Gst.Caps.from_string("audio/x-raw, format=S16LE, channels=1, rate=44100, layout=interleaved"))


    pipeline.set_state(Gst.State.PLAYING)
    
    while True:
        # Get audio data from the queue
        audio_data = audio_queue.get()
        if audio_data is None:  # Shutdown signal
            break
        
        # Create a GStreamer buffer for the audio data
        buffer = Gst.Buffer.new_allocate(None, len(audio_data), None)
        buffer.fill(0, audio_data)
        buffer.duration = Gst.SECOND * (len(audio_data) / (44100 * 2))  # Adjust duration based on sample rate and sample size
        
        # Push the buffer into the appsrc element
        appsrc.emit("push-buffer", buffer)
    
    # Stop playback when the loop exits
    appsrc.emit("end-of-stream")
    pipeline.set_state(Gst.State.NULL)

# Worker function to process TTS requests
def tts_worker():
    while True:
        text = tts_queue.get()
        if text is None:  # Shutdown signal
            break
        print('handlin tts')
        # Process TTS and enqueue audio data for playback
        tts_pipe.fill_buffer(text)
        for resp in tts_pipe.get_speech():
            print(f"Enqueuing audio data of size: {len(resp)}")
            audio_queue.put(resp)  # Queue audio chunks for GStreamer

        tts_queue.task_done()

# Start the GStreamer playback thread
gstreamer_thread = Thread(target=start_gstreamer, daemon=True)
gstreamer_thread.start()

# Initialize and start worker threads for TTS processing
workers = []
for _ in range(NUM_WORKERS):
    worker = Thread(target=tts_worker, daemon=True)
    worker.start()
    workers.append(worker)

@app.route('/synthesize', methods=['POST'])
def synthesize():
    data = request.json
    text = data.get('text')
    voice = data.get('voice', 'English-US.Female-1')
    language_code = data.get('language_code', 'en-US')

    if not text:
        return jsonify({"success": False, "message": "Text input is required."}), 400

    # Add the TTS request to the queue for processing
    tts_queue.put(text)
    return jsonify({"success": True, "message": "TTS request received and audio will play."})

@app.route('/status', methods=['GET'])
def status():
    return jsonify({"success": True, "message": "Service is running."})

# Cleanup function to stop all threads gracefully
def cleanup():
    # Signal all worker threads to stop
    for _ in range(NUM_WORKERS):
        tts_queue.put(None)
    for worker in workers:
        worker.join()

    # Stop GStreamer playback by sending None to the audio queue
    audio_queue.put(None)
    gstreamer_thread.join()

atexit.register(cleanup)

if __name__ == '__main__':
    app.run(debug=False)
